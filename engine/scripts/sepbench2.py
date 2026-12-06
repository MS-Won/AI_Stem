"""2차 분리 벤치마크: 넓은 모델 비교 + 우리만의 조합 (연구소 2026-12-06~13).

    cd engine
    .venv/Scripts/python scripts/sepbench2.py clips                      # 시험 클립 만들기(GPU 없음)
    .venv/Scripts/python scripts/sepbench2.py sep --models a.ckpt b.onnx # 모델별 분리(GPU, 모델당 1회 로드)
    .venv/Scripts/python scripts/sepbench2.py sep --models a.ckpt --on-stem htdemucs.yaml:other  # 다른 모델 스템 위에 분리
    .venv/Scripts/python scripts/sepbench2.py score                      # 지표(재분리 누출은 GPU)

시험 클립(out/research/sepbench2/clips/<cid>/)
  b**  정답 시험대(1차 separation_bench.make_bench 그대로): M = X(보컬 없는 구간 원곡) + V(Kim 분리 보컬)
       b02(+19dB, Circle of Life), b15(+19, Do You Hear), b16(+18, Nella fantasia), b07(-1, 에스메랄다), b07v12, b07v19
  r**  실제 곡 짧은 클립(정답 없음): r02 = s02 0:33~0:58, r07 = s07 1:46~2:10
분리 결과는 stems/<모델>/<cid>/<스템>.npy. 반주 = 'instrumental' 스템, 없으면 보컬 외 스템 합.
지표는 1차와 같다(separation_bench.metrics). 실제 클립은 Kim(엔진 잔여 스캔 모델)으로 다시 분리해 남은 보컬을 잰다.
engine/src는 바꾸지 않는다(실험 전용).
"""
from __future__ import annotations

import argparse
import gc
import json
import sys
import time
from pathlib import Path

import numpy as np

ENGINE = Path(__file__).resolve().parents[1]
ROOT = ENGINE.parent
sys.path.insert(0, str(ENGINE / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

NEW_MODELS = [
    "mel_band_roformer_instrumental_becruily.ckpt",
    "melband_roformer_inst_v1e_plus.ckpt",
    "mel_band_roformer_instrumental_fullness_v3_gabox.ckpt",
    "mel_band_roformer_instrumental_fv7z_gabox.ckpt",
    "mel_band_roformer_instrumental_bleedless_v3_gabox.ckpt",
    "bs_roformer_instrumental_resurrection_unwa.ckpt",
    "mel_band_roformer_instrumental_instv8_gabox.ckpt",
    "UVR-MDX-NET-Inst_HQ_5.onnx",
    "bs_roformer_vocals_resurrection_unwa.ckpt",
    "melband_roformer_big_beta6x.ckpt",
    "mel_band_roformer_vocals_becruily.ckpt",
    "htdemucs_6s.yaml",
    "BS-Roformer-SW.ckpt",
    "model_bs_roformer_ep_368_sdr_12.9628.ckpt",
    "MDX23C-8KFFT-InstVoc_HQ_2.ckpt",
    "MelBandRoformerBigSYHFTV1.ckpt",
]
HAVE_MODELS = [
    "vocals_mel_band_roformer.ckpt",
    "UVR-MDX-NET-Inst_HQ_4.onnx",
    "model_bs_roformer_ep_317_sdr_12.9755.ckpt",
    "melband_roformer_inst_v2.ckpt",
    "melband_roformer_instvox_duality_v2.ckpt",
    "MDX23C-8KFFT-InstVoc_HQ.ckpt",
    "htdemucs_ft.yaml",
    "htdemucs.yaml",
]

B2 = ENGINE / "out" / "research" / "sepbench2"
CLIPS = B2 / "clips"
STEMS = B2 / "stems"
LISTEN = ENGINE / "out" / "listening"
REAL_CLIPS = {"r02": ("s02", 33.0, 58.0), "r07": ("s07", 106.0, 130.0)}
# 실제 클립 평가 창(클립 안 초): r02 = 0:43.5~0:45, 0:48.5~0:52 / r07 = 1:51~2:06(저역 급변), 1:53~2:00
REAL_EVAL = {"r02": [(10.5, 12.0), (15.5, 19.0)], "r07": [(5.0, 20.0)]}
BENCH_SPECS = {  # cid: (sid, vgain, min_s, novoc_db)
    "b02": ("s02", 0.0, 4.0, -18.0),
    "b15": ("s15", 0.0, 6.0, -18.0),
    "b16": ("s16", 0.0, 8.0, -25.0),
    "b07": ("s07", 0.0, 8.0, -25.0),
    "b07v12": ("s07", 13.0, 8.0, -25.0),
    "b07v19": ("s07", 20.0, 8.0, -25.0),
}
HARD = ["b02", "b15", "b16", "b07v19", "b07v12"]


# ---------------- 클립 ----------------
def make_clips():
    from mrengine.audio_io import SR, load_audio
    from separation_bench import make_bench
    idx = json.loads((LISTEN / "index.json").read_text(encoding="utf-8"))
    for cid, (sid, vg, ms, nd) in BENCH_SPECS.items():
        d = CLIPS / cid
        if (d / "M.npy").exists():
            continue
        X, V, M, info = make_bench(sid, 30.0, vg, ms, nd)
        d.mkdir(parents=True, exist_ok=True)
        for k, v in dict(X=X, V=V, M=M).items():
            np.save(d / f"{k}.npy", v)
        (d / "meta.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
        print(cid, {k: v for k, v in info.items() if k != "name"})
    for cid, (sid, t0, t1) in REAL_CLIPS.items():
        d = CLIPS / cid
        if (d / "M.npy").exists():
            continue
        mix = load_audio(ROOT / idx[sid])
        a, b = int(t0 * SR), int(t1 * SR)
        d.mkdir(parents=True, exist_ok=True)
        np.save(d / "M.npy", mix[:, a:b].copy())
        np.save(d / "vocE.npy", np.load(LISTEN / sid / "vocals.npy")[:, a:b].copy())
        (d / "meta.json").write_text(json.dumps(dict(sid=sid, name=idx[sid], t0=t0, t1=t1), ensure_ascii=False), encoding="utf-8")
        print(cid, sid, t0, t1)


def clip_ids():
    return sorted(p.name for p in CLIPS.iterdir() if (p / "M.npy").exists())


# ---------------- 분리 ----------------
def safe(name: str) -> str:
    return name.replace(":", "__")


def no_checksum(sep):
    """audio-separator 0.48은 모델을 열 때마다 SHA-256을 확인하고, 틀리면 engine/models/의 파일을 지운 뒤 다시 받는다.
    12-06 실험 중 이 확인이 (이 PC의 1비트 오류로) 틀려 운영 워커와 같이 쓰는 Kim 모델이 지워졌다.
    연구 스크립트는 확인을 끈다(운영 파일을 절대 건드리지 않기 위해)."""
    sep._model_checksums = {}
    return sep


def run_sep(model: str, inputs: dict[str, np.ndarray], out_key: str, log: dict):
    """inputs: {cid: mix}. 모델을 한 번 로드해 모든 클립을 분리하고 모든 스템을 저장한다."""
    import re
    import soundfile as sf
    from audio_separator.separator import Separator
    from mrengine.audio_io import SR, fit_length
    todo = {c: m for c, m in inputs.items() if not (STEMS / safe(out_key) / c / "_done").exists()}
    if not todo:
        return
    try:
        import torch
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
    except Exception:
        torch = None
    work = B2 / "_work"
    work.mkdir(parents=True, exist_ok=True)
    t = time.time()
    sep = Separator(model_file_dir=str(ENGINE / "models"), output_dir=str(work), output_format="WAV",
                    normalization_threshold=1.0, sample_rate=SR, log_level=30)
    no_checksum(sep)
    sep.load_model(model)
    t_load = time.time() - t
    tot_s, tot_t = 0.0, 0.0
    rx = re.compile(r"_\(([^)]+)\)_")
    for cid, mix in todo.items():
        inp = work / "input.wav"
        p = max(1.0, float(np.max(np.abs(mix))) / 0.9)
        sf.write(str(inp), (mix / p).T, SR, subtype="FLOAT")
        t0 = time.time()
        outs = sep.separate(str(inp))
        tot_t += time.time() - t0
        tot_s += mix.shape[1] / SR
        d = STEMS / safe(out_key) / cid
        d.mkdir(parents=True, exist_ok=True)
        for o in outs:
            pth = Path(o) if Path(o).is_absolute() else work / o
            m = rx.search(pth.name)
            if m:
                x, _ = sf.read(str(pth), dtype="float32", always_2d=True)
                x = x.T * p
                if x.shape[0] != mix.shape[0]:
                    x = np.repeat(x[:1], mix.shape[0], 0) if x.shape[0] == 1 else x[: mix.shape[0]]
                np.save(d / f"{m.group(1).lower()}.npy", fit_length(x, mix.shape[1]).astype(np.float32))
            pth.unlink(missing_ok=True)
        inp.unlink(missing_ok=True)
        (d / "_done").write_text("ok")
    peak = torch.cuda.max_memory_allocated() / 2**30 if torch is not None and torch.cuda.is_available() else float("nan")
    log[out_key] = dict(load_s=round(t_load, 1), sec_audio=round(tot_s, 1), sec_proc=round(tot_t, 1),
                        rtf=round(tot_t / max(tot_s, 1e-9), 3), torch_peak_gb=round(peak, 2))
    print(f"{out_key}: load {t_load:.0f}s, {tot_t:.0f}s for {tot_s:.0f}s audio (x{tot_t/max(tot_s,1e-9):.2f}), peak {peak:.2f}GB", flush=True)
    del sep
    gc.collect()
    if torch is not None:
        torch.cuda.empty_cache()


def sep_cmd(models: list[str], on_stem: str | None):
    logp = B2 / "sep_log.json"
    log = json.loads(logp.read_text(encoding="utf-8")) if logp.exists() else {}
    cids = clip_ids()
    for m in models:
        if on_stem:  # 예: htdemucs.yaml:other 스템 위에서 m 분리
            src, stem = on_stem.split(":")
            inputs = {c: np.load(STEMS / safe(src) / c / f"{stem}.npy") for c in cids}
            key = f"{m}@{src}:{stem}"
        else:
            inputs = {c: np.load(CLIPS / c / "M.npy") for c in cids}
            key = m
        try:
            run_sep(m, inputs, key, log)
        except Exception as e:  # 모델 하나 실패해도 계속
            print(f"FAIL {key}: {e!r}", flush=True)
            log[key] = dict(error=repr(e))
        logp.write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")


def load_stems(key: str, cid: str) -> dict[str, np.ndarray]:
    d = STEMS / safe(key) / cid
    return {p.stem: np.load(p) for p in d.glob("*.npy")}


def inst_of(st: dict[str, np.ndarray]) -> np.ndarray:
    if "instrumental" in st:
        return st["instrumental"]
    if "no drum-bass" in st:
        raise ValueError("drum-bass 모델")
    return sum(v for k, v in st.items() if k != "vocals")


def vocal_of(st: dict[str, np.ndarray]) -> np.ndarray:
    return st["vocals"]


# ---------------- 지표 ----------------
def lowband_jumps(x: np.ndarray, t0: float, t1: float) -> int:
    """30~250Hz 0.4초 창 음량(0.1초 간격)이 0.4초 사이 3dB 넘게 바뀐 횟수(1차 정의)."""
    from mrengine.spectral import stft
    from separation_cut import FREQS, STEP_S, WIN_S, windowed
    P = (np.abs(stft(x)) ** 2).sum(axis=0)
    lb = windowed(P[(FREQS >= 30) & (FREQS < 250)].sum(axis=0))
    t = np.arange(len(lb)) * STEP_S + WIN_S / 2
    L = 10 * np.log10(np.maximum(lb, 1e-20))
    sel = (t >= t0) & (t <= t1)
    j = np.abs(L[4:] - L[:-4])
    return int((j[sel[4:] & sel[:-4]] > 3).sum())


def score_bench(MR: np.ndarray, cid: str) -> dict:
    from mrengine.spectral import stft
    from separation_bench import metrics
    X, V, M = (np.load(CLIPS / cid / f"{k}.npy") for k in "XVM")
    n = M.shape[1]
    SX, SV, SM, S = stft(X), stft(V), stft(M), stft(MR[:, :n])
    pv = (np.abs(SV) ** 2).sum(axis=(0, 1))
    act = pv > pv.max() * 10 ** (-30 / 10)
    r = metrics(S, SX, SV, SM, act)
    r["a1_all"] = float((np.abs(S) > np.abs(SM) * 1.122).mean() * 100)
    pv, px = proj_leak(S, SX, SV)
    for b in pv:
        r[b]["leakP"] = pv[b]
        r[b]["retP"] = px[b]
    return r


def proj_leak(S, SX, SV, fb=16, tb=32):
    """지역 투영 누출: 작은 시간-주파수 조각(16빈 x 32프레임, 약 0.37초)마다 MR ≈ bX·X + bV·V 를 최소제곱으로 풀어
    MR 안 '보컬 성분' 에너지 Σ|bV|²|V|² / Σ|V|² 를 대역별로(dB). 1차 leak 지표는 보컬 우세 칸에 남은
    진짜 반주까지 누출로 세지만, 이것은 V와 닮은 성분만 센다. retP = Σ|bX|²|X|² / Σ|X|² (반주 유지)."""
    from separation_cut import BANDS, FREQS, db
    F, T = S.shape[1] // fb * fb, S.shape[2] // tb * tb

    def ps(a):  # (ch, F, T) -> 조각 합 (F/fb, T/tb)
        return a[:, :F, :T].reshape(a.shape[0], F // fb, fb, T // tb, tb).sum(axis=(0, 2, 4))
    vv, xx = ps(np.abs(SV) ** 2), ps(np.abs(SX) ** 2)
    vx = ps(SV * np.conj(SX))
    sv, sx = ps(S * np.conj(SV)), ps(S * np.conj(SX))
    det = vv * xx - np.abs(vx) ** 2
    ok = det > 1e-6 * vv * xx + 1e-30
    det = np.where(ok, det, 1.0)
    # [vv vx; vx* xx][bV; bX] = [sv; sx]
    bV = np.where(ok, (sv * xx - vx * sx) / det, sv / np.maximum(vv, 1e-30))
    bX = np.where(ok, (sx * vv - np.conj(vx) * sv) / det, sx / np.maximum(xx, 1e-30))
    ev, ex = np.abs(bV) ** 2 * vv, np.abs(bX) ** 2 * xx
    fc = FREQS[:F].reshape(F // fb, fb).mean(axis=1)
    lv, lx = {}, {}
    for b, (lo, hi) in BANDS.items():
        f = (fc >= lo) & (fc < hi)
        g = f[:, None] & (vv > xx)  # 보컬이 반주와 같거나 큰 조각만(우연한 상관 바닥을 낮춤)
        lv[b] = float(db(ev[g].sum(), vv[g].sum())) if g.any() else float("nan")
        lx[b] = float(db(ex[f].sum(), xx[f].sum()))
    return lv, lx


_KIM = None


def resep_vocals(MR: np.ndarray, tag: str) -> np.ndarray:
    """MR을 Kim으로 다시 분리한 보컬(캐시)."""
    global _KIM
    f = B2 / "resep" / f"{tag}.npy"
    if f.exists():
        return np.load(f)
    if _KIM is None:
        from audio_separator.separator import Separator
        from mrengine.audio_io import SR
        from mrengine.separate import MODEL_DIR, AudioSeparatorBackend
        w = B2 / "_work_resep"
        w.mkdir(parents=True, exist_ok=True)
        raw = no_checksum(Separator(model_file_dir=str(MODEL_DIR), output_dir=str(w), output_format="WAV",
                                    normalization_threshold=1.0, sample_rate=SR, log_level=30))
        raw.load_model("vocals_mel_band_roformer.ckpt")
        _KIM = AudioSeparatorBackend("vocals_mel_band_roformer.ckpt", MODEL_DIR, w, _sep=raw)
    v = _KIM.separate(MR).vocals
    f.parent.mkdir(parents=True, exist_ok=True)
    np.save(f, v)
    return v


def score_real(MR: np.ndarray, cid: str, tag: str) -> dict:
    from mrengine.spectral import stft
    from separation_cut import BANDS, band_power, db, windowed
    M = np.load(CLIPS / cid / "M.npy")
    vocE = np.load(CLIPS / cid / "vocE.npy")
    n = M.shape[1]
    MR = MR[:, :n]
    SM, SR_ = stft(M), stft(MR)
    Wm = {b: windowed(v) for b, v in band_power(SM).items()}
    Wv = {b: windowed(v) for b, v in band_power(stft(vocE)).items()}
    Wr = {b: windowed(v) for b, v in band_power(SR_).items()}
    am = sum(Wm.values())
    has_v = (db(sum(Wv.values()), am) > -10) & (db(am, am.max()) > -45)
    t = np.arange(len(am)) * 0.1 + 0.2
    ev = np.zeros_like(has_v)
    for a, b in REAL_EVAL[cid]:
        ev |= (t >= a) & (t <= b)
    rv = resep_vocals(MR, tag)
    Wrv = {b: windowed(v) for b, v in band_power(stft(rv[:, :n])).items()}
    out = {"leak_all": float(db(sum(Wrv.values())[has_v].sum(), am[has_v].sum())),
           "a1_all": float((np.abs(SR_) > np.abs(SM) * 1.122).mean() * 100)}
    for b in BANDS:
        out[f"ret_{b}"] = float(db(Wr[b][has_v].sum(), Wm[b][has_v].sum()))
        out[f"evret_{b}"] = float(db(Wr[b][ev].sum(), Wm[b][ev].sum()))
        out[f"leak_{b}"] = float(db(Wrv[b][has_v].sum(), Wm[b][has_v].sum()))
    if cid == "r07":
        out["lowjumps"] = lowband_jumps(MR, 5.0, 20.0)
        out["lowjumps_mix"] = lowband_jumps(M, 5.0, 20.0)
    return out


def summarize_bench(rows: dict[str, dict]) -> dict:
    """후보별 요약: 어려운 조건 평균 유지(bass/mid/up), 전 조건 평균 누출(mid/up), 쉬운 조건(b07) 유지."""
    s = {}
    for k, per in rows.items():
        hard = [per[c] for c in HARD if c in per]
        allc = [per[c] for c in per if c.startswith("b")]
        if not hard:
            continue
        s[k] = dict(
            hard_bass=float(np.mean([r["bass"]["ret"] for r in hard])),
            hard_mid=float(np.mean([r["mid"]["ret"] for r in hard])),
            hard_up=float(np.mean([r["up"]["ret"] for r in hard])),
            hard_bass_jumps=float(np.mean([r["bass"]["jumps"] for r in hard])),
            leak_mid=float(np.mean([r["mid"]["leak"] for r in allc])),
            leak_up=float(np.mean([r["up"]["leak"] for r in allc])),
            leak_bass=float(np.mean([r["bass"]["leak"] for r in allc])),
            leakP_bass=float(np.mean([r["bass"]["leakP"] for r in hard])),  # 투영 누출은 어려운 조건만(쉬운 조건은 바닥이 높음)
            leakP_mid=float(np.mean([r["mid"]["leakP"] for r in hard])),
            leakP_up=float(np.mean([r["up"]["leakP"] for r in hard])),
            leakP_hard_mid=float(np.mean([r["mid"]["leakP"] for r in hard])),
            leakP_hard_up=float(np.mean([r["up"]["leakP"] for r in hard])),
            sdr_mid=float(np.mean([r["mid"]["sdr"] for r in allc])),
            easy_mid=per.get("b07", {}).get("mid", {}).get("ret", np.nan),
            a1=float(np.mean([r["a1_all"] for r in allc])),
        )
    return s


# ---------------- 후보 MR 만들기 ----------------
def model_candidates(keys: list[str], cid: str) -> dict[str, np.ndarray]:
    out = {}
    for k in keys:
        d = STEMS / safe(k) / cid
        if not (d / "_done").exists():
            continue
        try:
            out[k] = inst_of(load_stems(k, cid))
        except ValueError:
            pass
    return out


def score_cmd(keys: list[str] | None, combos: bool, real: bool, tagname: str):
    import combos as C  # scripts/combos.py (갈래 B)
    cids = clip_ids()
    if keys is None:
        keys = sorted({p.name.replace("__", ":") for p in STEMS.iterdir() if p.is_dir() and "@" not in p.name})
    res_b, res_r = {}, {}
    for cid in cids:
        cands = model_candidates(keys, cid)
        # 지금 엔진 = Kim + HQ4 평균(분리 단계)
        if "vocals_mel_band_roformer.ckpt" in cands and "UVR-MDX-NET-Inst_HQ_4.onnx" in cands:
            cands["NOW(avg kim+hq4)"] = (cands["vocals_mel_band_roformer.ckpt"] + cands["UVR-MDX-NET-Inst_HQ_4.onnx"]) / 2
        if combos:
            cands.update(C.build_all(cid))
        if cid.startswith("b"):  # 기준: 정답 반주 그대로(투영 누출 바닥), 정답 + 보컬 -20dB
            X, V = np.load(CLIPS / cid / "X.npy"), np.load(CLIPS / cid / "V.npy")
            cands["REF truth X"] = X
            cands["REF X+V-20dB"] = X + 0.1 * V
        for k, MR in cands.items():
            if cid.startswith("b"):
                res_b.setdefault(k, {})[cid] = score_bench(MR, cid)
            elif real:
                tag = f"{safe(k).replace('/', '_').replace(' ', '_').replace('(', '').replace(')', '').replace('+', 'p')}_{cid}"
                res_r.setdefault(k, {})[cid] = score_real(MR, cid, tag)
        print("scored", cid, len(cands), flush=True)
    summ = summarize_bench(res_b)
    p = B2 / f"score_{tagname}.json"
    p.write_text(json.dumps(dict(bench=res_b, real=res_r, summary=summ), ensure_ascii=False, indent=1), encoding="utf-8")
    print_table(summ, res_r)


def print_table(summ, res_r):
    order = sorted(summ, key=lambda k: -(summ[k]["hard_mid"] + summ[k]["hard_up"]))
    print("\n후보 | 어려운조건 유지 bass/mid/up | bass급변 | 누출 bass/mid/up | 투영누출 bass/mid/up | SDRmid | 쉬운 mid | A1% | r02 eval mid/up | r02 누출 | r07 eval bass | r07 급변(원곡) | r07 누출")
    for k in order:
        s = summ[k]
        r2 = res_r.get(k, {}).get("r02", {})
        r7 = res_r.get(k, {}).get("r07", {})
        print(f"{k[:52]:<52} | {s['hard_bass']:5.1f} {s['hard_mid']:5.1f} {s['hard_up']:5.1f} | {s['hard_bass_jumps']:4.1f} | "
              f"{s['leak_bass']:6.1f} {s['leak_mid']:6.1f} {s['leak_up']:6.1f} | {s['leakP_bass']:6.1f} {s['leakP_mid']:6.1f} {s['leakP_up']:6.1f} | "
              f"{s['sdr_mid']:5.1f} | {s['easy_mid']:5.1f} | {s['a1']:4.1f} | "
              f"{r2.get('evret_mid', np.nan):5.1f} {r2.get('evret_up', np.nan):5.1f} | {r2.get('leak_all', np.nan):6.1f} | "
              f"{r7.get('evret_bass', np.nan):5.1f} | {r7.get('lowjumps', -1):3d}({r7.get('lowjumps_mix', -1)}) | {r7.get('leak_all', np.nan):6.1f}")


def wav_cmd(keys: list[str], cids: list[str]):
    """청취용 WAV: listen/<cid>/<번호>_<이름>.wav (+ 원곡, 정답 반주). 이름은 ASCII로 줄인다."""
    import re
    import combos as C
    from mrengine.audio_io import write_wav
    for cid in cids:
        d = B2 / "listen" / cid
        d.mkdir(parents=True, exist_ok=True)
        cands = model_candidates(keys, cid)
        cands.update({k: v for k, v in C.build_all(cid).items() if k in keys})
        if "NOW" in keys:
            cands["NOW"] = (inst_of(load_stems("vocals_mel_band_roformer.ckpt", cid)) + inst_of(load_stems("UVR-MDX-NET-Inst_HQ_4.onnx", cid))) / 2
        write_wav(d / "00_mix.wav", np.load(CLIPS / cid / "M.npy"))
        if (CLIPS / cid / "X.npy").exists():
            write_wav(d / "00_truth_accomp.wav", np.load(CLIPS / cid / "X.npy"))
        for i, k in enumerate([k for k in keys if k in cands], 1):
            nm = re.sub(r"[^A-Za-z0-9]+", "_", k)[:40].strip("_")
            write_wav(d / f"{i:02d}_{nm}.wav", np.clip(cands[k], -1, 1))
        print(cid, "->", d)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("clips")
    s = sub.add_parser("sep")
    s.add_argument("--models", nargs="+", required=True)
    s.add_argument("--on-stem", default=None)
    sc = sub.add_parser("score")
    sc.add_argument("--keys", nargs="+", default=None)
    sc.add_argument("--combos", action="store_true")
    sc.add_argument("--no-real", action="store_true")
    sc.add_argument("--tag", default="all")
    w = sub.add_parser("wav")
    w.add_argument("--keys", nargs="+", required=True)
    w.add_argument("--cids", nargs="+", default=["r02", "r07", "b02"])
    a = ap.parse_args()
    if a.cmd == "clips":
        make_clips()
    elif a.cmd == "sep":
        sep_cmd(a.models, a.on_stem)
    elif a.cmd == "wav":
        wav_cmd(a.keys, a.cids)
    else:
        score_cmd(a.keys, a.combos, not a.no_real, a.tag)


if __name__ == "__main__":
    main()
