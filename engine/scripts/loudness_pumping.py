"""보컬을 지우는 구간의 음량 출렁임 — 단계별 분해 지표 (연구소 2026-12-06).

    cd engine && .venv/Scripts/python scripts/loudness_pumping.py [--only s02] [--zoom s02:38:54]

listening_batch.py가 남긴 중간 결과(out/listening/<sNN>/{baseline,vocals,a_restore,a_final}.npy, sections.json)를
재사용한다. GPU 없음.

단계:
  sep   = baseline   (분리 앙상블 그대로)
  rest  = a_restore  (restore_choir 뒤)
  loud  = restore_section_loudness(a_restore) (엔진과 같은 함수로 다시 계산 — 결정적이라 엔진 값과 같다)
  final = a_final    (잔여 보컬 scan_and_reduce 뒤, 피크 처리 전. finalize는 곡 전체 한 배율이라 출렁임과 무관)

지표 '반주 유지율'(retention): 분리 보컬이 원곡보다 20dB 이상 작은 칸(=거의 반주만 있는 칸)에서
MR 에너지 / 원곡 에너지, 0.4초 창(0.1초 간격), dB. 이상적인 MR은 이 칸에서 원곡과 같으므로 0dB 근처에서
평평해야 한다. 보컬이 들어오고 나갈 때 이 값이 뛰면 '반주가 갑자기 작아지거나 커지는' 출렁임이다.
  - 아래로 꺼짐: 분리가 반주까지 지움(먹먹)  / 위로 솟음: 음량 보정이 반주를 원곡보다 키움(A1 초과)
  - 출렁임 J(t) = |R(t+0.2s) - R(t-0.2s)| (붙은 두 0.4초 창의 차). 대표 귀는 1.5dB 안팎을 못 느끼므로 3dB 이상만 센다.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.signal import stft as _stft

ENGINE = Path(__file__).resolve().parents[1]
ROOT = ENGINE.parent
sys.path.insert(0, str(ENGINE / "src"))

from mrengine.audio_io import SR, load_audio  # noqa: E402
from mrengine.loudness import restore_section_loudness  # noqa: E402
from mrengine.sections import Section  # noqa: E402

OUT = ENGINE / "out" / "listening"
N_FFT, HOP = 2048, 512
WIN_S, STEP_S = 0.4, 0.1
VOC_DB = -20.0          # 분리 보컬이 원곡보다 이만큼 작으면 '반주 칸'
JUMP_DB = 3.0
STAGES = ["sep", "rest", "loud", "final"]
# 대표 단서(12-06): 출렁임은 '먹먹함(고음이 확 빠짐)'을 동반한다 → 대역별로 잰다.
BANDS = {"all": (0, 22050), "lo": (0, 500), "mid": (500, 4000), "hi": (4000, 16000)}


def mono(x: np.ndarray) -> np.ndarray:
    return np.asarray(x, dtype=np.float32).mean(axis=0)


def spec(x: np.ndarray) -> np.ndarray:
    _, _, z = _stft(x, fs=SR, window="hann", nperseg=N_FFT, noverlap=N_FFT - HOP)
    return np.abs(z).astype(np.float32) ** 2


def load_song(sid: str, mix: np.ndarray | None = None):
    d = OUT / sid
    idx = json.loads((OUT / "index.json").read_text(encoding="utf-8"))
    if mix is None:
        mix = load_audio(ROOT / idx[sid])
    keys = ["baseline", "vocals", "a_restore", "a_final"]
    if (d / "baseline.npy").exists():
        st = {k: np.load(d / f"{k}.npy") for k in keys}
    else:  # 앞선 실행분은 state.npz
        z = np.load(d / "state.npz")
        st = {k: z[k] for k in keys}
    secs = [Section(**s) for s in json.loads((d / "sections.json").read_text(encoding="utf-8"))]
    loud, gains = restore_section_loudness(st["a_restore"], mix, secs, 6.0)
    stages = {"sep": st["baseline"], "rest": st["a_restore"], "loud": loud, "final": st["a_final"]}
    return mix, st["vocals"], stages, secs, gains, idx[sid]


def retention_curves(mix, vocals, stages: dict[str, np.ndarray], extra: dict[str, np.ndarray] | None = None):
    """-> times(s), {stage: R dB}, frac(반주 칸 비율 per window)"""
    Pm = spec(mono(mix))
    Pv = spec(mono(vocals))
    floor = Pm.max() * 10 ** (-80 / 10)
    mask = (Pv < Pm * 10 ** (VOC_DB / 10)) & (Pm > floor)
    del Pv
    n_frames = Pm.shape[1]
    w = int(round(WIN_S * SR / HOP))
    step = int(round(STEP_S * SR / HOP))
    starts = np.arange(0, n_frames - w, step)
    t = (starts + w / 2) * HOP / SR

    freqs = np.arange(Pm.shape[0]) * SR / N_FFT
    bsel = {b: (freqs >= lo) & (freqs < hi) for b, (lo, hi) in BANDS.items()}

    def win_sums(P):
        res = {}
        for b, sel in bsel.items():
            col = np.where(mask[sel], P[sel], 0.0).sum(axis=0, dtype=np.float64)
            c = np.concatenate([[0.0], np.cumsum(col)])
            res[b] = c[starts + w] - c[starts]
        return res

    def win_sums_u(P):  # 마스크 없이(모든 칸) 대역 에너지
        res = {}
        for b, sel in bsel.items():
            c = np.concatenate([[0.0], np.cumsum(P[sel].sum(axis=0, dtype=np.float64))])
            res[b] = c[starts + w] - c[starts]
        return res

    em = win_sums(Pm)
    emu = win_sums_u(Pm)
    allm = np.concatenate([[0.0], np.cumsum(Pm.sum(axis=0, dtype=np.float64))])
    frac = em["all"] / np.maximum(allm[starts + w] - allm[starts], 1e-20)
    db = lambda x, y: 10 * np.log10(np.maximum(x, 1e-20) / np.maximum(y, 1e-20))  # noqa: E731
    out = {"mix|tilt": db(emu["hi"], emu["lo"] + emu["mid"]), "mix|L": db(emu["all"], emu["all"].max())}
    for k, x in {**stages, **(extra or {})}.items():
        P = spec(mono(x))
        ex, exu = win_sums(P), win_sums_u(P)
        for b in BANDS:
            key = k if b == "all" else f"{k}|{b}"
            out[key] = db(ex[b], em[b])          # 반주 칸 유지율(마스크)
        out[f"{k}|U"] = db(exu["all"], emu["all"])   # 전체 칸: MR/원곡 (보컬 빠지면 당연히 내려감)
        out[f"{k}|Uhi"] = db(exu["hi"], emu["hi"])   # 전체 칸 고음 4~16k: MR/원곡
        out[f"{k}|tilt"] = db(exu["hi"], exu["lo"] + exu["mid"])  # MR 자체의 밝기(고음/나머지)
    return t, out, frac


def jumps(R: np.ndarray, frac: np.ndarray) -> np.ndarray:
    """J(t) = |R(t+0.2) - R(t-0.2)|, 0.4초 창 두 개(겹치지 않음). 반주 칸이 너무 적은 창(<2%)은 0."""
    k = int(round(WIN_S / STEP_S / 2))  # 0.2초 = 2 step
    J = np.zeros_like(R)
    J[k:-k] = np.abs(R[2 * k:] - R[:-2 * k])
    ok = frac > 0.02
    okp = np.zeros_like(ok)
    okp[k:-k] = ok[2 * k:] & ok[:-2 * k]
    return np.where(okp, J, 0.0)


def jump(x: np.ndarray, ok: np.ndarray) -> np.ndarray:
    """붙은 두 0.4초 창의 차 |x(t+0.2) - x(t-0.2)|. ok가 아닌 창(원곡이 거의 무음)이 끼면 0."""
    k = int(round(WIN_S / STEP_S / 2))
    J = np.zeros_like(x)
    J[k:-k] = np.abs(x[2 * k:] - x[:-2 * k])
    okp = np.zeros_like(ok)
    okp[k:-k] = ok[2 * k:] & ok[:-2 * k]
    return np.where(okp, J, 0.0)


def events(J: np.ndarray, thr: float, t: np.ndarray) -> list[float]:
    hit = J >= thr
    on = np.flatnonzero(hit & ~np.concatenate([[False], hit[:-1]]))
    return [round(float(t[i]), 1) for i in on]


def stage_events(t, R, thr_db: float = JUMP_DB) -> dict[str, dict]:
    """단계가 '더한' 출렁임만 센다(앞 단계와의 차의 급변). 분리 단계는 원곡 대비.
    U = 전체 음량(MR/원곡), Uhi = 고음 4~16k(MR/원곡) — '먹먹함'."""
    ok = R["mix|L"] > -45.0
    pairs = {
        "sep": ("sep", None),       # 분리: MR/원곡 비율 자체의 급변(보컬 들고 날 때 당연히 일부 움직임)
        "rest": ("rest", "sep"),
        "loud": ("loud", "rest"),
        "res": ("final", "loud"),
    }
    out = {}
    for name, (cur, prev) in pairs.items():
        row = {}
        for m in ["U", "Uhi"]:
            x = R[f"{cur}|{m}"] - (R[f"{prev}|{m}"] if prev else 0.0)
            thr = thr_db if prev else 2 * thr_db  # 분리 단계는 6dB(보컬 빠짐 자체가 3dB 넘게 움직임)
            ev = events(jump(x, ok), thr, t)
            row[m] = {"n": len(ev), "at": ev[:12]}
        out[name] = row
    return out


def summarize(t, R, frac, secs) -> dict:
    vocal = np.zeros_like(t, dtype=bool)
    for s in secs:
        vocal |= (t >= s.start_s) & (t < s.end_s)
    ok = R["mix|L"] > -45.0
    med = lambda x, m: round(float(np.median(x[m])), 1) if np.any(m) else None  # noqa: E731
    rep = {"events": stage_events(t, R)}
    # 보컬 구간에서 MR이 원곡보다 얼마나 어두운가(고음/나머지 비, MR - 원곡)
    dark = R["final|tilt"] - R["mix|tilt"]
    rep["dark_vocal_med"] = med(dark, vocal & ok)
    rep["dark_novocal_med"] = med(dark, ~vocal & ok)
    rep["acc_hi_keep_vocal"] = med(R["final|hi"], vocal & ok & (frac > 0.02))  # 반주 칸 고음 유지(0이 이상)
    rep["over_mix_s"] = round(float(np.sum((R["final|hi"] > 1.0) & ok) * STEP_S), 1)
    return rep


def zoom(t, R, frac, a: float, b: float, keys: list[str] | None = None) -> str:
    if keys:
        R = {k: R[k] for k in keys}
    lines = ["  t(s)  " + " ".join(f"{k[-9:]:>9}" for k in R) + "   frac"]
    for i in np.flatnonzero((t >= a) & (t <= b))[::2]:
        lines.append(f"  {t[i]:6.1f} " + " ".join(f"{R[k][i]:9.1f}" for k in R) + f"   {frac[i]:.2f}")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--zoom", default="", help="sNN:시작초:끝초")
    ap.add_argument("--keys", default="", help="zoom에 보일 열(쉼표)")
    args = ap.parse_args(argv)
    idx = json.loads((OUT / "index.json").read_text(encoding="utf-8"))
    only = {x for x in args.only.split(",") if x}
    allrep = {}
    for sid in idx:
        if only and sid not in only:
            continue
        mix, voc, stages, secs, gains, name = load_song(sid)
        t, R, frac = retention_curves(mix, voc, stages)
        rep = summarize(t, R, frac, secs)
        rep["gains_max"] = round(max(gains), 2)
        rep["gains_n6"] = int(sum(g >= 5.99 for g in gains))
        allrep[sid] = rep
        print(sid, name, json.dumps(rep, ensure_ascii=False), flush=True)
        if args.zoom and args.zoom.split(":")[0] == sid:
            _, a, b = args.zoom.split(":")
            print(zoom(t, R, frac, float(a), float(b), [k for k in args.keys.split(",") if k] or None))
    if not only:
        (OUT / "loudness_pumping_stages.json").write_text(json.dumps(allrep, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
