"""갈래 B: 우리만의 조합 후보 (연구소 2026-12-06~13). sepbench2.py score --combos 가 부른다.

설정 out/research/sepbench2/combo_cfg.json
  {"full": 꽉 찬 쪽 모델, "clean": 누출 적은 쪽 모델, "four": 4-stem 모델, "other_sep": 'other' 위 보컬 제거 모델,
   "lo": 저역 모델, "mid": 중역 모델, "up": 고역 모델}
후보(모두 마지막에 A1 투영 = 칸마다 |MR| <= |원곡|. '_noA1'은 투영 전)
  B1 recon4      : 원곡에 4-stem → drums + bass 그대로 + (other 위에서 other_sep 분리한 반주)
  B1 recon4raw   : drums + bass + other 그대로(= 4-stem 반주)  ※ 비교용
  B3 lo4+clean   : 250Hz 아래는 recon4, 위는 clean
  B3 lo4+full    : 250Hz 아래는 recon4, 위는 full
  B3 band        : 대역마다 lo / mid / up 모델(교차 180~320Hz, 1600~2500Hz)
  B2 adapt       : 시간·대역마다 보컬/반주 비(clean 기준)가 큰 칸은 full, 작은 칸은 clean (0dB→10dB 사이 선형, 0.5초 평활)
  B2 adapt+lo4   : adapt + 250Hz 아래 recon4
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d

from mrengine.audio_io import SR
from mrengine.spectral import HOP, istft, stft
from separation_bench import clamp_mix, xfade
from separation_cut import BANDS, FREQS

B2 = Path(__file__).resolve().parents[1] / "out" / "research" / "sepbench2"


def _cfg():
    return json.loads((B2 / "combo_cfg.json").read_text(encoding="utf-8"))


def _inst(key, cid):
    from sepbench2 import STEMS, inst_of, load_stems, safe
    if key == "NOW":  # 지금 엔진 분리 단계(Kim + HQ4 평균)
        a, b = _inst("vocals_mel_band_roformer.ckpt", cid), _inst("UVR-MDX-NET-Inst_HQ_4.onnx", cid)
        return None if a is None or b is None else (a + b) / 2
    if not (STEMS / safe(key) / cid / "_done").exists():
        return None
    return inst_of(load_stems(key, cid))


def _stems(key, cid):
    from sepbench2 import STEMS, load_stems, safe
    if not (STEMS / safe(key) / cid / "_done").exists():
        return None
    return load_stems(key, cid)


def adapt_weight(S_clean: np.ndarray, S_mix: np.ndarray, lo_db=0.0, hi_db=10.0, smooth_s=0.5) -> np.ndarray:
    """(1, f, t) 가중치: 대역·프레임마다 추정 보컬(mix-clean)/반주(clean) 비가 클수록 1(full 쪽)."""
    Pv = (np.abs(S_mix - S_clean) ** 2).sum(axis=0)
    Pi = (np.abs(S_clean) ** 2).sum(axis=0)
    w = np.zeros(Pv.shape, dtype=np.float32)
    nfr = max(1, int(round(smooth_s * SR / HOP)))
    for lo, hi in list(BANDS.values()) + [(0, 30), (16000, SR)]:
        f = (FREQS >= lo) & (FREQS < hi)
        if not f.any():
            continue
        v = uniform_filter1d(Pv[f].sum(axis=0), nfr)
        i = uniform_filter1d(Pi[f].sum(axis=0), nfr)
        r = 10 * np.log10(np.maximum(v, 1e-20) / np.maximum(i, 1e-20))
        w[f] = np.clip((r - lo_db) / (hi_db - lo_db), 0, 1)[None, :]
    return w[None]


def build_all(cid: str, cfg: dict | list | None = None) -> dict[str, np.ndarray]:
    cfg = cfg or _cfg()
    if isinstance(cfg, list):  # 설정 여러 개
        out = {}
        for c in cfg:
            out.update(build_one(cid, c))
        return out
    return build_one(cid, cfg)


def build_one(cid: str, cfg: dict) -> dict[str, np.ndarray]:
    from sepbench2 import CLIPS
    M = np.load(CLIPS / cid / "M.npy")
    n = M.shape[1]
    SM = stft(M)
    out: dict[str, np.ndarray] = {}
    S = {}

    def get(k):
        if k not in S:
            x = _inst(k, cid)
            S[k] = None if x is None else stft(x[:, :n])
        return S[k]

    full, clean = get(cfg["full"]), get(cfg["clean"])
    sfx = cfg.get("suffix", "")
    w250 = xfade(180, 320)
    cand: dict[str, np.ndarray] = {}
    four = _stems(cfg["four"], cid)
    osep = _inst(f"{cfg['other_sep']}@{cfg['four']}:other", cid)
    rec = None
    if four is not None:
        db_ = four["drums"] + four["bass"]
        cand["B1 recon4raw"] = stft((db_ + four["other"])[:, :n])
        if osep is not None:
            rec = stft((db_ + osep)[:, :n])
            cand["B1 recon4"] = rec
    if rec is not None and clean is not None:
        cand["B3 lo4+clean"] = w250 * rec + (1 - w250) * clean
    if rec is not None and full is not None:
        cand["B3 lo4+full"] = w250 * rec + (1 - w250) * full
    lo, mid, up = (get(cfg[k]) if cfg.get(k) else None for k in ("lo", "mid", "up"))
    if cfg.get("lo") == "recon4":
        lo = rec
    if lo is not None and mid is not None and up is not None:
        w2k = xfade(1600, 2500)
        cand["B3 band"] = w250 * lo + (1 - w250) * (w2k * mid + (1 - w2k) * up)
    if full is not None and clean is not None:
        w = adapt_weight(clean, SM)
        ad = w * full + (1 - w) * clean
        cand["B2 adapt"] = ad
        if rec is not None:
            cand["B2 adapt+lo4"] = w250 * rec + (1 - w250) * ad
        # NOW 구성(Kim+HQ4 평균)에도 A1만 붙인 것
    for k, v in cand.items():
        out[k + sfx] = istft(clamp_mix(v, SM), n)
        if k in cfg.get("noA1", []):
            out[k + sfx + "_noA1"] = istft(v, n)
    kim, hq = get("vocals_mel_band_roformer.ckpt"), get("UVR-MDX-NET-Inst_HQ_4.onnx")
    if kim is not None and hq is not None:
        out["NOW+A1"] = istft(clamp_mix((kim + hq) / 2, SM), n)
    for a_, b_ in cfg.get("pairs", []):  # 두 모델 평균(+A1)
        xa, xb = get(a_), get(b_)
        if xa is not None and xb is not None:
            out[f"avg {a_[:18]}+{b_[:18]}+A1"] = istft(clamp_mix((xa + xb) / 2, SM), n)
    for k in cfg.get("a1_models", []):
        x = get(k)
        if x is not None:
            out[k + "+A1"] = istft(clamp_mix(x, SM), n)
    return out
