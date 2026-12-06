"""정답이 있는 분리 시험대 (연구소 2026-12-06, 분리 단계 깎임 연구).

    cd engine && .venv/Scripts/python scripts/separation_bench.py --only s07 --wav
    cd engine && .venv/Scripts/python scripts/separation_bench.py --only s07 --vgain 6          # 보컬 +6dB(더 어려운 조건)
    cd engine && .venv/Scripts/python scripts/separation_bench.py --only s02 --min-s 4 --novoc-db -18 --wav  # 무보컬 구간이 짧은 곡

실제 곡에는 정답 MR이 없어 '보컬이 빠진 것'과 '악기가 같이 깎인 것'을 못 가른다. 그래서 같은 곡에서
  X = 보컬이 없는 구간의 원곡(진짜 반주, 최대 --sec 초)
  V = 보컬이 가장 많은 구간의 Mel-Band 분리 보컬(같은 가수·같은 음역, 박자는 안 맞음)
을 더한 가짜 믹스 M = X + V 를 만들어 두 모델로 분리한다. 그러면 정답(X, V)이 있으므로
  - 반주 유지(ret)  : V가 있는 창에서 대역별 MR 에너지 / X 에너지(0dB가 정상, 음수 = 악기 깎임)
  - 반주 출렁임(std): 그 값의 시간 표준편차와 0.4초 사이 3dB 급변 수
  - 보컬 누출(leak) : V가 X보다 10dB 이상 큰 칸에서 MR 에너지 / V 에너지(낮을수록 좋음, A2)
  - 오차(SDR)       : X / (MR - X) 대역별 dB
  - A1 초과        : |MR| > |M| * 1.12(1dB) 인 칸 비율
를 잰다. 후보 결합 방식(아래 CANDIDATES)은 두 모델 출력만으로 만들 수 있어 분리는 곡마다 한 번이다.
분리 결과는 out/research/sepcut/<sid>/ 에 캐시한다(GPU, 30초 클립 모델당 수 초).
"""
from __future__ import annotations

import argparse
import gc
import json
import sys
from pathlib import Path

import numpy as np

ENGINE = Path(__file__).resolve().parents[1]
ROOT = ENGINE.parent
sys.path.insert(0, str(ENGINE / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mrengine.audio_io import SR, load_audio  # noqa: E402
from mrengine.spectral import HOP, N_FFT, istft, stft  # noqa: E402
from separation_cut import BANDS, FREQS, MODELS, OUT, db, windowed  # noqa: E402

BENCH = ENGINE / "out" / "research" / "sepcut"


# ---------------- 가짜 믹스 만들기 ----------------
def runs(mask: np.ndarray, step: float):
    """True 연속 구간 [(start_idx, end_idx)]"""
    out, s = [], None
    for i, v in enumerate(np.append(mask, False)):
        if v and s is None:
            s = i
        elif not v and s is not None:
            out.append((s, i))
            s = None
    return out


def make_bench(sid: str, sec: float, vgain_db: float = 0.0, min_s: float = 8.0, novoc_db: float = -25.0):
    idx = json.loads((OUT / "index.json").read_text(encoding="utf-8"))
    mix = load_audio(ROOT / idx[sid])
    vocE = np.load(OUT / sid / "vocals.npy")
    melV = np.load(OUT / sid / "stems_cache" / MODELS[0] / "vocals.npy")
    step = int(0.1 * SR)
    nwin = mix.shape[1] // step
    pm = np.array([np.mean(mix[:, i * step:(i + 1) * step] ** 2) for i in range(nwin)])
    pv = np.array([np.mean(vocE[:, i * step:(i + 1) * step] ** 2) for i in range(nwin)])
    loud = pm > pm.max() * 10 ** (-40 / 10)
    novoc = (pv < pm * 10 ** (novoc_db / 10)) & loud
    # 0.5초 이하 끊김은 이어 붙임
    from scipy.ndimage import binary_closing
    novoc = binary_closing(novoc, structure=np.ones(5)) & loud
    rr = sorted(runs(novoc, 0.1), key=lambda r: r[1] - r[0], reverse=True)
    if not rr or (rr[0][1] - rr[0][0]) * 0.1 < min_s:
        return None
    s, e = rr[0]
    e = min(e, s + int(sec * 10))
    L = (e - s) * step
    X = mix[:, s * step: s * step + L].copy()
    # 보컬이 가장 많은 L 길이 구간
    k = e - s
    c = np.concatenate([[0], np.cumsum(pv)])
    j = int(np.argmax(c[k:] - c[:-k]))
    V = melV[:, j * step: j * step + L].copy() * np.float32(10 ** (vgain_db / 20))
    M = X + V
    peak = float(np.max(np.abs(M)))
    if peak > 0.95:
        g = 0.95 / peak
        X, V, M = X * g, V * g, M * g
    info = dict(sid=sid, name=idx[sid], X_start_s=s * 0.1, V_start_s=j * 0.1, len_s=L / SR,
                v_to_x_db=float(db(np.sum(V ** 2), np.sum(X ** 2))), vgain_db=vgain_db)
    return X.astype(np.float32), V.astype(np.float32), M.astype(np.float32), info


def separate_cached(sid: str, M: np.ndarray):
    d = BENCH / sid
    out = {}
    for m in MODELS:
        fi, fv = d / m / "instrumental.npy", d / m / "vocals.npy"
        if fi.exists() and np.load(fi, mmap_mode="r").shape == M.shape:
            out[m] = (np.load(fi), np.load(fv))
            continue
        from mrengine.separate import MODEL_DIR, AudioSeparatorBackend
        sep = AudioSeparatorBackend(m, MODEL_DIR, d / "_work")
        st = sep.separate(M)
        del sep
        gc.collect()
        try:
            import torch
            torch.cuda.empty_cache()
        except Exception:
            pass
        fi.parent.mkdir(parents=True, exist_ok=True)
        np.save(fi, st.instrumental)
        np.save(fv, st.vocals)
        out[m] = (st.instrumental, st.vocals)
    return out


# ---------------- 후보 결합 방식 (모두 STFT 칸 단위) ----------------
def xfade(lo_hz: float, hi_hz: float) -> np.ndarray:
    """주파수별 저역 가중치: lo 아래 1, hi 위 0, 사이 코사인."""
    w = np.clip((hi_hz - FREQS) / max(hi_hz - lo_hz, 1e-9), 0, 1)
    w = 0.5 - 0.5 * np.cos(np.pi * w)
    return w[None, :, None].astype(np.float32)


def clamp_mix(S, Smix):
    """A1: 칸마다 |MR| <= |원곡|. 위상은 그대로."""
    a = np.abs(S)
    lim = np.abs(Smix)
    g = np.where(a > lim, lim / np.maximum(a, 1e-12), 1.0)
    return S * g


def candidates(Sa, Sb, Smix):
    """Sa = Mel-Band 반주, Sb = HQ_4 반주. -> {이름: STFT}"""
    avg = (Sa + Sb) / 2
    mx = np.where(np.abs(Sa) >= np.abs(Sb), Sa, Sb)
    # 크기는 두 모델 크기 평균, 위상은 avg(상쇄 없는 평균)
    magavg = (np.abs(Sa) + np.abs(Sb)) / 2 * np.exp(1j * np.angle(avg))
    w150 = xfade(100, 200)
    w250 = xfade(180, 320)
    c = {
        "avg(지금)": avg,
        "mel": Sa,
        "hq4": Sb,
        "max": mx,
        "magavg": magavg,
        "lo150=mix": w150 * Smix + (1 - w150) * avg,          # 150Hz 아래는 원곡 그대로
        "lo250=max": w250 * mx + (1 - w250) * avg,              # 250Hz 아래만 max
        "lo250=mel": w250 * Sa + (1 - w250) * avg,              # 250Hz 아래만 Mel-Band
    }
    return {k: clamp_mix(v, Smix) if k != "avg(지금)" else v for k, v in c.items()} | {"avg+A1": clamp_mix(avg, Smix)}


# ---------------- 지표 ----------------
def metrics(S, SX, SV, SM, act):
    """act: 프레임별 V 있음(bool). 대역별 dict."""
    PX = (np.abs(SX) ** 2)
    PV = (np.abs(SV) ** 2)
    PR = (np.abs(S) ** 2)
    PE = (np.abs(S - SX) ** 2)
    vdom = PV > PX * 10.0
    over = (np.abs(S) > np.abs(SM) * 1.122)
    res = {}
    for b, (lo, hi) in BANDS.items():
        f = (FREQS >= lo) & (FREQS < hi)
        px = PX[:, f].sum(axis=(0, 1))
        pr = PR[:, f].sum(axis=(0, 1))
        wx, wr = windowed(px), windowed(pr)
        wact = windowed(act.astype(float)) > 0.5 * max(1, int(round(0.4 * SR / HOP)))
        wok = wact & (wx > wx.max() * 1e-4)
        r = db(wr, wx)[wok]
        jumps = int((np.abs(r[4:] - r[:-4]) > 3).sum()) if r.size > 4 else 0
        ff = f[None, :, None] & act[None, None, :]
        leak = db((PR * vdom)[:, f][..., act].sum(), (PV * vdom)[:, f][..., act].sum())
        sdr = db(PX[:, f][..., act].sum(), PE[:, f][..., act].sum())
        res[b] = dict(ret=float(db(pr[act].sum(), px[act].sum())), std=float(np.std(r)) if r.size else np.nan,
                      jumps=jumps, leak=float(leak), sdr=float(sdr),
                      a1=float(over[:, f][..., act].mean() * 100))
        del ff
    return res


def run_song(sid: str, sec: float, save_wav: bool, vgain_db=0.0, min_s=8.0, novoc_db=-25.0, tag=""):
    b = make_bench(sid, sec, vgain_db, min_s, novoc_db)
    if b is None:
        print(f"{sid}: 보컬 없는 구간이 8초 미만이라 건너뜀")
        return None
    X, V, M, info = b
    seps = separate_cached(sid + tag, M)
    n = M.shape[1]
    SX, SV, SM = stft(X), stft(V), stft(M)
    Sa, Sb = stft(seps[MODELS[0]][0][:, :n]), stft(seps[MODELS[1]][0][:, :n])
    pv = (np.abs(SV) ** 2).sum(axis=(0, 1))
    act = pv > pv.max() * 10 ** (-30 / 10)
    out = {"info": info, "cands": {}}
    for k, S in candidates(Sa, Sb, SM).items():
        out["cands"][k] = metrics(S, SX, SV, SM, act)
        if save_wav and k in ("avg(지금)", "max", "lo150=mix", "lo250=max"):
            from mrengine.audio_io import write_wav
            safe = k.replace("(지금)", "_now").replace("=", "_")
            write_wav(BENCH / (sid + tag) / f"cand_{safe}.wav", np.clip(istft(S, n), -1, 1))
    if save_wav:
        from mrengine.audio_io import write_wav
        write_wav(BENCH / (sid + tag) / "truth_X.wav", X)
        write_wav(BENCH / (sid + tag) / "bench_mix.wav", M)
    return out


def show(out):
    i = out["info"]
    print(f"\n== {i['sid']} {i['name']}  X {i['X_start_s']:.1f}s~, V {i['V_start_s']:.1f}s~, {i['len_s']:.0f}초, V/X {i['v_to_x_db']:.1f}dB")
    print("후보          | " + " | ".join(f"{b}: ret std j leak sdr a1%" for b in ["sub", "bass", "mid", "up"]))
    for k, r in out["cands"].items():
        s = f"{k:<13}"
        for b in ["sub", "bass", "mid", "up"]:
            x = r[b]
            s += f" | {x['ret']:5.1f} {x['std']:4.1f} {x['jumps']:3d} {x['leak']:6.1f} {x['sdr']:5.1f} {x['a1']:4.1f}"
        print(s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="+", default=["s02", "s07"])
    ap.add_argument("--sec", type=float, default=30.0)
    ap.add_argument("--wav", action="store_true")
    ap.add_argument("--vgain", type=float, default=0.0)
    ap.add_argument("--min-s", type=float, default=8.0)
    ap.add_argument("--novoc-db", type=float, default=-25.0)
    a = ap.parse_args()
    BENCH.mkdir(parents=True, exist_ok=True)
    allres = {}
    logp = BENCH / "bench_log.json"
    if logp.exists():
        allres = json.loads(logp.read_text(encoding="utf-8"))
    for sid in a.only:
        tag = (f"_v{a.vgain:+.0f}" if a.vgain else "") + (f"_n{a.novoc_db:.0f}" if a.novoc_db != -25 else "")
        out = run_song(sid, a.sec, a.wav, a.vgain, a.min_s, a.novoc_db, tag)
        if out is None:
            continue
        show(out)
        allres[sid + tag] = out
        logp.write_text(json.dumps(allres, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
