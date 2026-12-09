"""MR 'fullness' 학습용 합성 믹스 (연구소 2026-12-09, 과제 mr1).

목표 = 보컬(합창 포함). 모델은 Kim Mel-RoFormer(보컬 모델)에서 출발하고, MR = 믹스 - 보컬 추정.
12-07 미세조정 실패 원인 = '반주가 MIDI 합성(Slakh)뿐이라 실제 곡과 멂' → 이번엔 반주에 실연 녹음을 섞는다.
반주 X(상업 사용 가능만, 라이선스 원문 확인)
- 드럼: Groove MIDI Dataset 실연(CC BY 4.0, Roland TD-11) 55% / Slakh 드럼 30% / 없음 15%
- 베이스: Slakh 베이스 60%
- 화성 악기 1~3개: Musopen 피아노·현악 4중주 실연(PD/CC0), GuitarSet·Guitar-TECHS 실연(CC BY 4.0), EnsembleSet(CC BY 4.0), Slakh 반주(CC BY 4.0)
보컬 V: VocalSet(CC BY 4.0) 독창을 겹친 합창(4~12명, 잔향) 60% / 독창~3명 40%. ChoralSynth(CC BY-SA)는 법무 확인 전이라 안 씀.
크기: 합창 +6~+20dB(큰 합창 아래 반주 = fullness가 이긴 조건), 일반 -6~+6dB. 보컬 없음 8%(반주를 지우지 않게).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import idata as I  # noqa: E402
from idata import F, _fit, _ld, _slakh, reverb, rms, seg, shelf_eq  # noqa: E402

SR = 44100
DN = F.ENGINE / "out" / "data" / "drums_npy"


class MPools:
    def __init__(self, split):
        self.P = I.Pools(split, "piano")
        ix = DN / "index.json"
        self.groove = [DN / e["file"] for e in json.loads(ix.read_text(encoding="utf-8")) if e["split"] == split] if ix.exists() else []
        sl = json.loads((F.DATA / "slakh" / "index.json").read_text(encoding="utf-8"))
        tracks = sorted(sl)
        tracks = tracks[:-15] if split == "train" else tracks[-15:]
        self.drums = [s["file"] for t in tracks for s in sl[t]["stems"] if s["inst_class"] == "Drums"]
        self.bass = [s["file"] for t in tracks for s in sl[t]["stems"] if s["inst_class"] == "Bass"]

    def drum(self, n, rng):
        r = rng.random()
        if r < 0.55 and self.groove:
            return I._nonsilent(lambda: seg(_ld(self.groove[rng.integers(len(self.groove))]), n, rng))
        if r < 0.85:
            return I._nonsilent(lambda: self.P.slakh_one(self.drums, n, rng))
        return None

    def harmonic(self, n, rng):
        P = self.P
        r = rng.random()
        if r < 0.2:
            return seg(_ld(P.piano[rng.integers(len(P.piano))]), n, rng)
        if r < 0.35:
            return seg(_ld(P.quartet[rng.integers(len(P.quartet))]), n, rng)
        if r < 0.5 and P.guitar:
            return P.real_guitar(n, rng)
        if r < 0.65 and P.ens:
            t = P.ens[rng.integers(len(P.ens))]
            ss = t["stems"]
            st = int(rng.integers(0, max(1, _ld(I.SN / "ensembleset" / ss[0]["file"]).shape[-1] - n)))
            return sum(seg(_ld(I.SN / "ensembleset" / s["file"]), n, rng, st) for s in ss)
        T, O, _ = P.sl[rng.integers(len(P.sl))]
        st = int(rng.integers(0, 30 * SR - n))
        fs = T + O
        return _fit(sum(_slakh(f, n, rng, st) * np.float32(10 ** (rng.uniform(-4, 4) / 20)) for f in fs), n) if fs else None


def make(mp: MPools, n: int, rng):
    """-> mix, vocals (2, n) float32."""
    parts = []
    d = mp.drum(n, rng)
    if d is not None and rms(d) > 1e-4:
        parts.append((d, rng.uniform(-6, 3)))
    if rng.random() < 0.6:
        b = I._nonsilent(lambda: mp.P.slakh_one(mp.bass, n, rng))
        if b is not None:
            parts.append((b, rng.uniform(-9, 0)))
    for _ in range(int(rng.integers(1, 4))):
        h = mp.harmonic(n, rng)
        if h is not None and rms(h) > 1e-4:
            parts.append((shelf_eq(h, rng), rng.uniform(-6, 3)))
    X = sum(p / rms(p) * np.float32(10 ** (g / 20)) for p, g in parts) if parts else np.zeros((2, n), np.float32)
    if rng.random() < 0.3:
        X = reverb(X, rng, rng.uniform(0.5, 1.8))
    mode = "choir" if rng.random() < 0.6 else "normal"
    if mode == "choir":
        V = F.make_choir(mp.P.voc, n, int(rng.integers(4, 13)), rng)
        ratio = rng.uniform(6, 20)
    else:
        V = F.make_choir(mp.P.voc, n, int(rng.integers(1, 4)), rng)
        ratio = rng.uniform(-6, 6)
    V = V * np.float32(rms(X) / rms(V) * 10 ** (ratio / 20)) if rms(X) > 1e-6 else V / rms(V) * np.float32(0.1)
    if rng.random() < 0.08:
        V = V * 0
    M = X + V
    if rng.random() < 0.1:
        V, M = np.repeat(V.mean(0, keepdims=True), 2, 0), np.repeat(M.mean(0, keepdims=True), 2, 0)
    g = rng.uniform(0.3, 0.9) / max(float(np.max(np.abs(M))), 1e-6)
    return (M * g).astype(np.float32), (V * g).astype(np.float32)
