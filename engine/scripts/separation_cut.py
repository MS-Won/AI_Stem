"""분리 단계가 리드·베이스를 깎는 위치 진단 (연구소 2026-12-06, 기한 12-13).

    cd engine && .venv/Scripts/python scripts/separation_cut.py --only s02 s07
    cd engine && .venv/Scripts/python scripts/separation_cut.py --only s02 --zoom 38:56

listening_batch.py가 남긴 중간 결과를 재사용한다(GPU 없음):
  stems_cache/<모델>/{vocals,instrumental}.npy  모델별 분리 결과
  baseline.npy(avg 앙상블), a_restore.npy(합창 복구 뒤), a_final.npy(잔여 감쇄 뒤), fix_*.npy
음량 보정 뒤(loud)는 엔진 함수로 다시 계산한다.

지표: 대역별 MR/원곡 에너지 비(dB), 0.4초 창 0.1초 간격. 대역
  sub  30-120Hz   (베이스 기본음. 사람 목소리 기본음은 거의 이보다 위 → 여기서 깎이면 악기 손실)
  bass 120-250Hz
  mid  250-2000Hz (리드 악기 대부분)
  up   2000-6000Hz
  hi   6000-16000Hz
보컬 있음 창 = 앙상블 보컬이 원곡보다 10dB 안쪽, 없음 창 = 25dB 이상 작음.
'앙상블 상쇄' = |avg|^2 / mean(|A|^2,|B|^2): 두 모델 위상이 달라 평균에서 서로 지워지는 양(0dB = 상쇄 없음).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ENGINE = Path(__file__).resolve().parents[1]
ROOT = ENGINE.parent
sys.path.insert(0, str(ENGINE / "src"))

from mrengine.audio_io import SR, load_audio  # noqa: E402
from mrengine.loudness import restore_section_loudness  # noqa: E402
from mrengine.sections import Section  # noqa: E402
from mrengine.spectral import HOP, N_FFT, stft  # noqa: E402

OUT = ENGINE / "out" / "listening"
MODELS = ["vocals_mel_band_roformer.ckpt", "UVR-MDX-NET-Inst_HQ_4.onnx"]
BANDS = {"sub": (30, 120), "bass": (120, 250), "mid": (250, 2000), "up": (2000, 6000), "hi": (6000, 16000)}
WIN_S, STEP_S = 0.4, 0.1
FREQS = np.fft.rfftfreq(N_FFT, 1 / SR)


def band_power(S: np.ndarray) -> dict[str, np.ndarray]:
    """S: complex (ch, f, t) -> {band: (t,) 채널 합 파워}"""
    P = (np.abs(S) ** 2).sum(axis=0)
    return {b: P[(FREQS >= lo) & (FREQS < hi)].sum(axis=0) for b, (lo, hi) in BANDS.items()}


def windowed(x: np.ndarray) -> np.ndarray:
    """프레임별 값 -> 0.4초 창 이동합(0.1초 간격)."""
    fr = SR / HOP
    w = max(1, int(round(WIN_S * fr)))
    st = max(1, int(round(STEP_S * fr)))
    c = np.concatenate([[0.0], np.cumsum(x, dtype=np.float64)])
    idx = np.arange(0, len(x) - w + 1, st)
    return c[idx + w] - c[idx]


def db(a, b):
    return 10 * np.log10(np.maximum(a, 1e-20) / np.maximum(b, 1e-20))


def load_signals(sid: str, mix: np.ndarray) -> dict[str, np.ndarray]:
    d = OUT / sid
    sig = {}
    for m, short in zip(MODELS, ["melI", "hq4I"]):
        sig[short] = np.load(d / "stems_cache" / m / "instrumental.npy")
    sig["melV"] = np.load(d / "stems_cache" / MODELS[0] / "vocals.npy")
    sig["hq4V"] = np.load(d / "stems_cache" / MODELS[1] / "vocals.npy")
    sig["avg"] = np.load(d / "baseline.npy")
    sig["vocE"] = np.load(d / "vocals.npy")
    sig["rest"] = np.load(d / "a_restore.npy")
    secs = [Section(**s) for s in json.loads((d / "sections.json").read_text(encoding="utf-8"))]
    sig["loud"], _ = restore_section_loudness(sig["rest"], mix, secs, 6.0)
    sig["final"] = np.load(d / "a_final.npy")
    for k in ["fix_LR"]:
        if (d / f"{k}.npy").exists():
            sig[k] = np.load(d / f"{k}.npy")
    return sig


def analyse(sid: str, extra: dict[str, np.ndarray] | None = None):
    idx = json.loads((OUT / "index.json").read_text(encoding="utf-8"))
    mix = load_audio(ROOT / idx[sid])
    n = mix.shape[1]
    sig = load_signals(sid, mix)
    if extra:
        sig.update(extra)
    bp = {}
    Smix = stft(mix)
    bp["mix"] = band_power(Smix)
    Sa = stft(sig["melI"][:, :n])
    Sb = stft(sig["hq4I"][:, :n])
    bp["melI"] = band_power(Sa)
    bp["hq4I"] = band_power(Sb)
    bp["max"] = band_power(np.where(np.abs(Sa) >= np.abs(Sb), Sa, Sb))
    bp["min"] = band_power(np.where(np.abs(Sa) <= np.abs(Sb), Sa, Sb))
    # 모델 합 확인: melI + melV == mix ?
    bp["melsum_err"] = band_power(stft(sig["melI"][:, :n] + sig["melV"][:, :n]) - Smix)
    del Sa, Sb
    for k, x in sig.items():
        if k in ("melI", "hq4I"):
            continue
        bp[k] = band_power(stft(x[:, :n]))
    del Smix
    W = {k: {b: windowed(v) for b, v in d.items()} for k, d in bp.items()}
    allmix = sum(W["mix"].values())
    allv = sum(W["vocE"].values())
    vr = db(allv, allmix)
    loud_enough = db(allmix, allmix.max()) > -45
    has_v = (vr > -10) & loud_enough
    no_v = (vr < -25) & loud_enough
    t = np.arange(len(allmix)) * STEP_S + WIN_S / 2
    return dict(sid=sid, name=idx[sid], W=W, t=t, has_v=has_v, no_v=no_v, vr=vr)


def ret(R, k, b):
    return db(R["W"][k][b], R["W"]["mix"][b])


def summary(R, keys):
    rows = []
    for k in keys:
        if k not in R["W"]:
            continue
        row = {"k": k}
        for b in BANDS:
            r = ret(R, k, b)
            row[b] = (float(np.median(r[R["has_v"]])) if R["has_v"].any() else np.nan,
                      float(np.median(r[R["no_v"]])) if R["no_v"].any() else np.nan)
            # 출렁임: 보컬 있음 창에서 붙은 창(0.4초 떨어진) 차가 3dB 넘는 횟수
            j = np.abs(r[4:] - r[:-4])
            m = R["has_v"][4:] & R["has_v"][:-4]
            row[b + "_jumps"] = int((j[m] > 3).sum())
            row[b + "_std"] = float(np.std(r[R["has_v"]])) if R["has_v"].any() else np.nan
        rows.append(row)
    return rows


def print_summary(R, keys):
    print(f"\n== {R['sid']} {R['name']}  보컬 있음 {R['has_v'].mean()*100:.0f}% / 없음 {R['no_v'].mean()*100:.0f}% 창")
    print("대역별 MR/원곡 중앙값 dB (보컬 있음 | 없음), 보컬 있음 창 표준편차, 3dB 급변 수")
    hdr = "단계     " + "".join(f"{b:>22}" for b in BANDS)
    print(hdr)
    for row in summary(R, keys):
        s = f"{row['k']:<9}"
        for b in BANDS:
            a, c = row[b]
            s += f"  {a:6.1f}|{c:5.1f} s{row[b+'_std']:4.1f} j{row[b+'_jumps']:3d}"
        print(s)
    # 앙상블 상쇄
    W = R["W"]
    for b in BANDS:
        canc = db(W["avg"][b], (W["melI"][b] + W["hq4I"][b]) / 2)
        print(f"  상쇄 {b}: 보컬 있음 중앙 {np.median(canc[R['has_v']]):.2f}dB, 하위5% {np.percentile(canc[R['has_v']],5):.2f}dB")
    for b in BANDS:
        e = db(W["melsum_err"][b], W["mix"][b])
        print(f"  melI+melV-mix {b}: {np.median(e):.1f}dB")


def zoom_table(R, t0, t1, keys, bands=("sub", "bass", "mid", "up")):
    sel = (R["t"] >= t0) & (R["t"] <= t1)
    print(f"\n-- {R['sid']} {t0}~{t1}s, 0.5초마다, 대역 MR/원곡 dB. vr=앙상블 보컬/원곡")
    print("시각    vr   " + "  ".join(f"{k}:{'/'.join(bands)}" for k in keys))
    for i in np.where(sel)[0][::5]:
        s = f"{int(R['t'][i]//60)}:{R['t'][i]%60:04.1f} {R['vr'][i]:5.1f} "
        for k in keys:
            if k in R["W"]:
                s += " " + "/".join(f"{ret(R, k, b)[i]:5.1f}" for b in bands)
        print(s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="+", default=["s02", "s07"])
    ap.add_argument("--zoom", default=None)
    a = ap.parse_args()
    keys = ["melI", "hq4I", "avg", "max", "min", "rest", "loud", "final", "fix_LR"]
    for sid in a.only:
        R = analyse(sid)
        print_summary(R, keys)
        if a.zoom:
            t0, t1 = map(float, a.zoom.split(":"))
            zoom_table(R, t0, t1, ["melI", "hq4I", "avg", "max", "final"])


if __name__ == "__main__":
    main()
