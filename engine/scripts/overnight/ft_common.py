"""밤샘 미세조정 공용: 모델 로드, 합성 믹스, 조각 추론 (연구소 2026-12-07).

데이터(상업 사용 가능만, 커밋 안 함): engine/out/data/npy/
  slakh/     Slakh2100 test split 30초 조각 스템(CC BY 4.0), 반주 X 재료
  vocalset/  VocalSet 독창(CC BY 4.0), 여러 가수를 겹쳐 '가짜 합창' V 재료
운영 Kim 가중치(engine/models/vocals_mel_band_roformer.ckpt)는 읽기만 한다.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import torch
import yaml

ENGINE = Path(__file__).resolve().parents[2]
DATA = ENGINE / "out" / "data" / "npy"
SR = 44100
VAL_SINGERS = {"f9", "m11"}


def load_cfg():
    class Loader(yaml.SafeLoader):
        pass
    Loader.add_constructor("tag:yaml.org,2002:python/tuple", lambda l, n: tuple(l.construct_sequence(n)))
    return yaml.load((ENGINE / "models" / "vocals_mel_band_roformer.yaml").read_text(), Loader=Loader)["model"]


def build_model(state_path: Path | None = None):
    from audio_separator.separator.uvr_lib_v5.roformer.mel_band_roformer import MelBandRoformer
    model = MelBandRoformer(**load_cfg())
    p = state_path or (ENGINE / "models" / "vocals_mel_band_roformer.ckpt")
    sd = torch.load(p, map_location="cpu", weights_only=False)
    if isinstance(sd, dict) and "state_dict" in sd:
        sd = sd["state_dict"]
    if isinstance(sd, dict) and "model" in sd and not any(k.startswith("layers") for k in sd):
        sd = sd["model"]
    model.load_state_dict(sd, strict=True)
    return model


def freeze_front(model, n_frozen: int):
    for p in model.band_split.parameters():
        p.requires_grad = False
    for i, layer in enumerate(model.layers):
        if i < n_frozen:
            for p in layer.parameters():
                p.requires_grad = False


# ---------------- 합성 믹스 ----------------
class Pool:
    def __init__(self, split: str):
        sl = json.loads((DATA / "slakh" / "index.json").read_text(encoding="utf-8"))
        tracks = sorted(sl)
        tracks = tracks[:-15] if split == "train" else tracks[-15:]
        self.tracks = [[s for s in sl[t]["stems"]] for t in tracks]
        vs = json.loads((DATA / "vocalset" / "index.json").read_text(encoding="utf-8"))
        vs = [v for v in vs if v["len"] > SR and v["singer"] != "spoken"]
        keep = (lambda s: s not in VAL_SINGERS) if split == "train" else (lambda s: s in VAL_SINGERS)
        self.voc = [v for v in vs if keep(v["singer"])]
        self.by_singer: dict[str, list] = {}
        for v in self.voc:
            self.by_singer.setdefault(v["singer"], []).append(v)

    @staticmethod
    def _ld(sub, f):
        return np.load(DATA / sub / f, mmap_mode="r")


def pan(x, rng):
    """모노 -> 스테레오(일정 파워 팬)."""
    th = rng.uniform(0.15, 0.85) * math.pi / 2
    return np.stack([x * math.cos(th), x * math.sin(th)]).astype(np.float32) * math.sqrt(2)


def reverb(x, rng):
    rt = rng.uniform(0.4, 2.0)
    n = int(rt * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal((2, n)).astype(np.float32) * np.exp(-6.9 * t / rt).astype(np.float32)
    ir[:, : int(0.01 * SR)] = 0
    ir /= np.sqrt((ir ** 2).sum(axis=1, keepdims=True)) + 1e-9
    from scipy.signal import fftconvolve
    wet = np.stack([fftconvolve(x[c], ir[c])[: x.shape[1]] for c in range(2)]).astype(np.float32)
    w = rng.uniform(0.1, 0.45)
    return (1 - w) * x + w * wet


def make_accomp(pool: Pool, n: int, rng) -> np.ndarray:
    st = pool.tracks[rng.integers(len(pool.tracks))]
    off = int(rng.integers(0, 30 * SR - n))
    out = np.zeros((2, n), np.float32)
    for s in st:
        if rng.random() < 0.1:  # 가끔 스템 하나 빼기(다양성)
            continue
        x = np.asarray(pool._ld("slakh", s["file"])[off:off + n], dtype=np.float32) / 32767
        if len(x) < n:
            x = np.pad(x, (0, n - len(x)))
        out += pan(x, rng) * np.float32(10 ** (rng.uniform(-3, 3) / 20))
    return out


def make_voice(pool: Pool, singer: str, n: int, rng) -> np.ndarray:
    """한 성부: 같은 가수 클립을 이어 붙여 n을 채운다."""
    clips = pool.by_singer[singer]
    out = np.zeros(n, np.float32)
    pos = int(rng.integers(0, int(0.5 * SR)))
    while pos < n:
        c = clips[rng.integers(len(clips))]
        x = np.asarray(pool._ld("vocalset", c["file"]), dtype=np.float32) / 32767
        s = int(rng.integers(0, max(1, len(x) - SR)))
        x = x[s:s + n - pos]
        out[pos:pos + len(x)] += x
        pos += len(x) + int(rng.integers(0, int(0.3 * SR)))
    return out


def make_choir(pool: Pool, n: int, k: int, rng) -> np.ndarray:
    singers = list(pool.by_singer)
    pick = rng.choice(len(singers), size=min(k, len(singers)), replace=False)
    out = np.zeros((2, n), np.float32)
    for i in pick:
        v = make_voice(pool, singers[i], n, rng)
        v /= np.sqrt(np.mean(v ** 2)) + 1e-6
        out += pan(v, rng) * np.float32(10 ** (rng.uniform(-4, 4) / 20))
    if rng.random() < 0.8:
        out = reverb(out, rng)
    return out


def rms(x):
    return float(np.sqrt(np.mean(x ** 2)) + 1e-9)


def make_example(pool: Pool, n: int, rng, mode: str | None = None):
    """-> mix, accomp, vocals (2, n) float32. mode 'choir' = 보컬 +6~+20dB(70%), 'normal' = -6~+6dB."""
    mode = mode or ("choir" if rng.random() < 0.7 else "normal")
    X = make_accomp(pool, n, rng)
    if mode == "choir":
        V = make_choir(pool, n, int(rng.integers(4, 13)), rng)
        ratio = rng.uniform(6, 20)
    else:
        V = make_choir(pool, n, int(rng.integers(1, 4)), rng)
        ratio = rng.uniform(-6, 6)
    V = V * np.float32(rms(X) / rms(V) * 10 ** (ratio / 20))
    M = X + V
    g = rng.uniform(0.3, 0.9) / max(float(np.max(np.abs(M))), 1e-6)
    return (M * g).astype(np.float32), (X * g).astype(np.float32), (V * g).astype(np.float32), mode, ratio


# ---------------- 조각 추론(원본·미세조정 같은 방식으로) ----------------
@torch.no_grad()
def separate_vocals(model, mix: np.ndarray, chunk: int = 352800, hop: int | None = None, device="cuda") -> np.ndarray:
    """mix (2, n) -> 보컬 (2, n). 50% 겹침, 삼각 창 겹쳐 더하기, fp16."""
    hop = hop or chunk // 2
    n = mix.shape[1]
    pad = chunk
    x = np.pad(mix, ((0, 0), (pad, pad + chunk)))
    out = np.zeros_like(x)
    wsum = np.zeros(x.shape[1], np.float32)
    win = np.bartlett(chunk + 2)[1:-1].astype(np.float32)
    model.eval()
    for s in range(0, x.shape[1] - chunk + 1, hop):
        seg = torch.from_numpy(x[:, s:s + chunk][None]).to(device)
        with torch.autocast("cuda", dtype=torch.float16):
            y = model(seg)
        y = y.float().cpu().numpy()[0]
        if y.ndim == 3:
            y = y[0]
        out[:, s:s + chunk] += y[:, :chunk] * win
        wsum[s:s + chunk] += win
    out /= np.maximum(wsum, 1e-6)
    return out[:, pad:pad + n].astype(np.float32)


# ---------------- 과제 2: 'other' -> 현악 ----------------
STRINGS = {"Strings", "Strings (continued)"}
OTHER_EXCLUDE = {"Drums", "Bass"}


def strings_tracks(split: str):
    sl = json.loads((DATA / "slakh" / "index.json").read_text(encoding="utf-8"))
    tracks = sorted(sl)
    tracks = tracks[:-15] if split == "train" else tracks[-15:]
    out = []
    for t in tracks:
        st = [s for s in sl[t]["stems"] if s["inst_class"] not in OTHER_EXCLUDE]
        if any(s["inst_class"] in STRINGS for s in st) and any(s["inst_class"] not in STRINGS for s in st):
            out.append(st)
    return out


def make_strings_example(tracks, n: int, rng):
    """-> other_mix, strings (2, n). other = 드럼·베이스를 뺀 모든 스템(현악 포함), 목표 = 현악 스템 합."""
    st = tracks[rng.integers(len(tracks))]
    for _ in range(10):
        off = int(rng.integers(0, 30 * SR - n))
        S = np.zeros((2, n), np.float32)
        O = np.zeros((2, n), np.float32)
        for s in st:
            x = np.asarray(Pool._ld("slakh", s["file"])[off:off + n], dtype=np.float32) / 32767
            if len(x) < n:
                x = np.pad(x, (0, n - len(x)))
            y = pan(x, rng) * np.float32(10 ** (rng.uniform(-4, 4) / 20))
            (S if s["inst_class"] in STRINGS else O)[:] += y
        if rms(S) > 1e-3 and rms(O) > 1e-3:
            break
    M = S + O
    g = rng.uniform(0.3, 0.9) / max(float(np.max(np.abs(M))), 1e-6)
    return (M * g).astype(np.float32), (S * g).astype(np.float32)
