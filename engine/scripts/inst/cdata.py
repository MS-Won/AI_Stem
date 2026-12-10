"""mr2 학습 문제(12-11): 동호회 실제 합창 녹음 + mr1 합성 믹스를 반씩.

목표 = 보컬(합창). 실제 합창 문제(make_real):
- 같은 곡 짝(50%): 같은 위치의 mr·voice, 원래 비율에서 ±3dB 흔듦 → 진짜 곡 그대로
- 다른 곡 짝(50%): 아무 곡 voice + 아무 곡 mr, voice/mr 비율 -3~+12dB → 문제 수 불리기
- 모노 10%, 좌우 바꿈 50%, 전체 크기 무작위
재료: engine/out/data/choir_npy (scripts/choirset/prep_train.py). 시험곡(You'll be found·해바라기)은 재료에 없음.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

CDIR = Path(__file__).resolve().parents[2] / "out" / "data" / "choir_npy"


def rms(x):
    return float(np.sqrt(np.mean(np.square(x, dtype=np.float32)) + 1e-12))


class CPools:
    def __init__(self, root: Path = CDIR):
        idx = json.loads((root / "index.json").read_text(encoding="utf-8"))
        self.voice = [np.load(root / e["voice"], mmap_mode="r") for e in idx]
        self.mr = [np.load(root / e["mr"], mmap_mode="r") if "mr" in e else None for e in idx]
        self.pair = [i for i, m in enumerate(self.mr) if m is not None]


def _cut(a, st, n):
    return np.asarray(a[:, st:st + n], dtype=np.float32)


def _active(a, n, rng, tries=8):
    """소리가 있는 n샘플 조각(8번 안에 못 찾으면 마지막 것)."""
    for _ in range(tries):
        st = int(rng.integers(0, a.shape[1] - n))
        x = _cut(a, st, n)
        if rms(x) > 1e-3:
            break
    return x, st


def make_real(cp: CPools, n: int, rng):
    """-> mix, voice (2, n) float32."""
    if rng.random() < 0.5:
        i = cp.pair[rng.integers(len(cp.pair))]
        X, st = _active(cp.mr[i], n, rng)
        V = _cut(cp.voice[i], st, n)
        g = 10 ** (rng.uniform(-3, 3) / 20)
    else:
        X, _ = _active(cp.mr[cp.pair[rng.integers(len(cp.pair))]], n, rng)
        V, _ = _active(cp.voice[rng.integers(len(cp.voice))], n, rng)
        g = rms(X) / max(rms(V), 1e-6) * 10 ** (rng.uniform(-3, 12) / 20) if rms(V) > 1e-4 else 1.0
    V = V * np.float32(g)
    if rng.random() < 0.5:
        X, V = X[::-1], V[::-1]
    M = X + V
    if rng.random() < 0.1:
        V, M = np.repeat(V.mean(0, keepdims=True), 2, 0), np.repeat(M.mean(0, keepdims=True), 2, 0)
    s = rng.uniform(0.3, 0.9) / max(float(np.max(np.abs(M))), 1e-6)
    return np.ascontiguousarray(M * s, dtype=np.float32), np.ascontiguousarray(V * s, dtype=np.float32)


if __name__ == "__main__":  # 점검: 조각 모양·합·크기, 들어 볼 예시 6개
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
    from mrengine.audio_io import write_wav
    cp = CPools()
    rng = np.random.default_rng(0)
    n = 4 * 44100
    out = Path(__file__).resolve().parents[2] / "out" / "research" / "mr2" / "examples"
    out.mkdir(parents=True, exist_ok=True)
    for k in range(200):
        M, V = make_real(cp, n, rng)
        assert M.shape == V.shape == (2, n) and M.dtype == np.float32
        assert np.isfinite(M).all() and np.abs(M).max() <= 0.9 + 1e-5
        if k < 6:
            write_wav(out / f"ex{k}_mix.wav", M)
            write_wav(out / f"ex{k}_voice.wav", V)
            print(k, f"mix {20*np.log10(rms(M)):.1f}dB voice/mr {20*np.log10(rms(V)/max(rms(M-V),1e-6)):+.1f}dB")
    print("ok", len(cp.voice), "voice", len(cp.pair), "mr")
