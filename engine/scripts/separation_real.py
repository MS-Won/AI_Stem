"""실제 곡에서 앙상블 결합 후보의 보컬 누출(A2)과 대역별 유지 비교 (연구소 2026-12-06).

    cd engine && .venv/Scripts/python scripts/separation_real.py --only s02 s07 --cands avg max lo250max

후보 MR(분리 앙상블 단계만, 합창 복구·음량·잔여 전)을 모델별 분리 캐시(stems_cache)로 만들고
out/research/sepcut/real/<sid>/<cand>.npy 로 저장한다. 그 MR을 첫 모델(Mel-Band)로 다시 분리해
남은 보컬(resep)을 잰다(GPU, 곡당 후보당 약 40초, 캐시).
  누출 = resep 보컬 에너지 / 원곡 에너지, 보컬 있음 창 합계(dB, 낮을수록 좋음). 엔진 잔여 스캔과 같은 모델.
모든 후보는 칸마다 |MR| <= |원곡| 으로 자른다(A1). avg는 지금 엔진과 같게 자르지 않은 것도 같이 본다.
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
from mrengine.spectral import istft, stft  # noqa: E402
from separation_cut import BANDS, MODELS, OUT, band_power, db, windowed  # noqa: E402
from separation_bench import clamp_mix, xfade  # noqa: E402

REAL = ENGINE / "out" / "research" / "sepcut" / "real"


def build(sid: str, cand: str, mix: np.ndarray) -> np.ndarray:
    d = REAL / sid
    f = d / f"{cand}.npy"
    if f.exists():
        return np.load(f)
    n = mix.shape[1]
    A = np.load(OUT / sid / "stems_cache" / MODELS[0] / "instrumental.npy")
    B = np.load(OUT / sid / "stems_cache" / MODELS[1] / "instrumental.npy")
    out = np.zeros_like(mix)
    for c in range(mix.shape[0]):  # 채널마다(메모리)
        Sa, Sb, Sm = stft(A[c:c + 1, :n]), stft(B[c:c + 1, :n]), stft(mix[c:c + 1])
        avg = (Sa + Sb) / 2
        mx = np.where(np.abs(Sa) >= np.abs(Sb), Sa, Sb)
        if cand == "avg":
            S = avg
        elif cand == "avgA1":
            S = clamp_mix(avg, Sm)
        elif cand == "max":
            S = clamp_mix(mx, Sm)
        elif cand == "lo250max":
            w = xfade(180, 320)
            S = clamp_mix(w * mx + (1 - w) * avg, Sm)
        else:
            raise ValueError(cand)
        out[c] = istft(S, n)[0]
        del Sa, Sb, Sm, avg, mx, S
    d.mkdir(parents=True, exist_ok=True)
    np.save(f, out)
    return out


def resep(sid: str, cand: str, mr: np.ndarray) -> np.ndarray:
    f = REAL / sid / f"{cand}_resep.npy"
    if f.exists():
        return np.load(f)
    from mrengine.separate import MODEL_DIR, AudioSeparatorBackend
    sep = AudioSeparatorBackend(MODELS[0], MODEL_DIR, REAL / sid / "_work")
    v = sep.separate(mr).vocals
    del sep
    gc.collect()
    try:
        import torch
        torch.cuda.empty_cache()
    except Exception:
        pass
    np.save(f, v)
    return v


def measure(sid: str, cands: list[str]):
    idx = json.loads((OUT / "index.json").read_text(encoding="utf-8"))
    mix = load_audio(ROOT / idx[sid])
    n = mix.shape[1]
    vocE = np.load(OUT / sid / "vocals.npy")
    Wm = {b: windowed(v) for b, v in band_power(stft(mix)).items()}
    Wv = {b: windowed(v) for b, v in band_power(stft(vocE[:, :n])).items()}
    am, av = sum(Wm.values()), sum(Wv.values())
    vr = db(av, am)
    ok = db(am, am.max()) > -45
    has_v = (vr > -10) & ok
    rows = {}
    for c in cands:
        mr = build(sid, c, mix)
        rv = resep(sid, c, mr)
        Wr = {b: windowed(v) for b, v in band_power(stft(mr)).items()}
        Wrv = {b: windowed(v) for b, v in band_power(stft(rv[:, :n])).items()}
        row = {"leak_all": float(db(sum(Wrv.values())[has_v].sum(), am[has_v].sum()))}
        for b in BANDS:
            row[f"ret_{b}"] = float(db(Wr[b][has_v].sum(), Wm[b][has_v].sum()))
            row[f"leak_{b}"] = float(db(Wrv[b][has_v].sum(), Wm[b][has_v].sum()))
        rows[c] = row
    return idx[sid], rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="+", default=["s02", "s07"])
    ap.add_argument("--cands", nargs="+", default=["avg", "max", "lo250max"])
    a = ap.parse_args()
    logp = REAL / "real_log.json"
    REAL.mkdir(parents=True, exist_ok=True)
    allres = json.loads(logp.read_text(encoding="utf-8")) if logp.exists() else {}
    for sid in a.only:
        name, rows = measure(sid, a.cands)
        print(f"\n== {sid} {name}  (보컬 있음 창 합계, 원곡 대비 dB)")
        print("후보       누출전체 | " + " | ".join(f"{b} 유지/누출" for b in BANDS))
        for c, r in rows.items():
            print(f"{c:<10} {r['leak_all']:7.1f} | " + " | ".join(f"{r['ret_'+b]:6.1f}/{r['leak_'+b]:6.1f}" for b in BANDS))
        allres[sid] = {"name": name, "rows": {**allres.get(sid, {}).get("rows", {}), **rows}}
        logp.write_text(json.dumps(allres, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
