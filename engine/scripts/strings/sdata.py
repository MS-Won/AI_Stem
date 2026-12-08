"""현악 분리 학습·평가용 합성 믹스 (연구소 2026-12-08).

입력 = 지금 Stem '그 밖'과 비슷한 것(드럼·베이스·보컬 없는 반주), 목표 = 현악(바이올린·비올라·첼로·콘트라베이스·현악 합주).
어젯밤(12-07) 판과 다른 점
1. 진짜 현악: Musopen 현악 4중주 실연(퍼블릭 도메인), EnsembleSet 현악 스템(CC BY 4.0, 고급 샘플 렌더).
2. 진짜 피아노: Musopen 슈베르트 소나타(퍼블릭 도메인)를 '나머지'에 넣음(발라드 곡의 주된 혼동 상대).
3. Slakh 정답 정정: 어젯밤은 'Strings (continued)' 전체를 현악으로 봤는데, 그 안에 Choir Aahs·Voice Oohs·Synth Voice(사람 목소리 음색)
   가 섞여 있었다(현악 스템의 약 3분의 1). 오늘은 목소리 음색·하프를 '나머지'로, 신스 현악은 아예 뺀다.
4. 보컬 누출 대비(A2): VocalSet 합창(CC BY 4.0)을 작게 '나머지'에 섞어 현악 트랙으로 목소리가 오지 않게 배운다.
5. 증강: 소스별 EQ(셸빙), 잔향(현악 50%, 전체 30%), 크기 -12~+12dB, 가끔 모노·좌우 바꿈. 현악 없음/나머지 없음 각 8%.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.signal import fftconvolve, lfilter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "overnight"))
import ft_common as F  # noqa: E402

SR = 44100
SN = F.ENGINE / "out" / "data" / "strings_npy"
STR_PROGRAMS = {"Violin", "Viola", "Cello", "Contrabass", "Tremolo Strings", "Pizzicato Strings",
                "String Ensemble 1", "String Ensemble 2"}
SKIP_PROGRAMS = {"Synth Strings 1", "Synth Strings 2"}  # 현악인지 아닌지 애매 → 양쪽 다 안 씀
OTHER_EXCLUDE = {"Drums", "Bass"}
WIND_P = 0.0  # str5: 나머지에 Slakh 관악 단독을 넣는 비율
PIANO_DOM_P = 0.0  # str5: 피아노가 주인이고 현악이 작게 깔린 경우(실제 곡 겟세마네·Nella fantasia에서 피아노를 현악으로 뽑는 문제)
O_REVERB_P = 0.0  # str4에서 0.5(train_strings.py --o-reverb-p)
ORCH_P = 0.0  # str3에서 0.3으로 켬(train_strings.py --orch-p)


def _ld(p):
    return np.load(p, mmap_mode="r")


def seg(arr, n, rng, start=None):
    """int16 (2, L) 또는 (L,) mmap에서 n 샘플 조각 → float32 (2, n)."""
    L = arr.shape[-1]
    s = int(rng.integers(0, max(1, L - n))) if start is None else start
    x = np.asarray(arr[..., s:s + n], dtype=np.float32) / 32767
    if x.ndim == 1:
        x = F.pan(x, rng)
    if x.shape[-1] < n:
        x = np.pad(x, ((0, 0), (0, n - x.shape[-1])))
    return x


def rms(x):
    return float(np.sqrt(np.mean(x ** 2)) + 1e-9)


def shelf_eq(x, rng):
    """저역·고역 셸빙 ±6dB (1차 근사, 빠름)."""
    out = x
    for kind in ("low", "high"):
        g = 10 ** (rng.uniform(-6, 6) / 20)
        fc = rng.uniform(150, 400) if kind == "low" else rng.uniform(3000, 9000)
        a = math.exp(-2 * math.pi * fc / SR)
        lp = lfilter([1 - a], [1, -a], out, axis=-1).astype(np.float32)
        out = out + (g - 1) * (lp if kind == "low" else (out - lp))
    return out.astype(np.float32)


def reverb(x, rng, rt=None):
    rt = rt or rng.uniform(0.5, 2.5)
    n = int(rt * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal((2, n)).astype(np.float32) * np.exp(-6.9 * t / rt).astype(np.float32)
    ir[:, : int(rng.uniform(0.005, 0.03) * SR)] = 0
    ir /= np.sqrt((ir ** 2).sum(axis=1, keepdims=True)) + 1e-9
    wet = np.stack([fftconvolve(x[c], ir[c])[: x.shape[1]] for c in range(2)]).astype(np.float32)
    w = rng.uniform(0.1, 0.5)
    return (1 - w) * x + w * wet


class Pools:
    def __init__(self, split: str):
        self.split = split
        mo = json.loads((SN / "musopen" / "index.json").read_text(encoding="utf-8"))
        mo = [m for m in mo if m["split"] == split]
        self.quartet = [SN / "musopen" / m["file"] for m in mo if m["kind"] == "strings"]
        self.piano = [SN / "musopen" / m["file"] for m in mo if m["kind"] == "piano"]
        p2 = SN / "piano2" / "index.json"  # Musopen Chopin(CC0)·Goldberg(PD), 학습만(검증은 슈베르트 D.958)
        if p2.exists() and split == "train":
            self.piano += [SN / "piano2" / f for f in json.loads(p2.read_text(encoding="utf-8"))]
        self.ens = []
        p = SN / "ensembleset" / "index.json"
        if p.exists():
            ix = json.loads(p.read_text(encoding="utf-8"))
            ix = sorted(ix, key=lambda t: t["track"])
            # 검증: 'set'이 train이 아닌 곡(없으면 뒤 8곡)
            val = [t for t in ix if t.get("set") not in (None, "train")] or ix[-8:]
            tr = [t for t in ix if t not in val]
            self.ens = tr if split == "train" else val
        self.orch = []  # Musopen 오케스트라 스팟 마이크(CC0/PD), 같은 시각의 (현악, 관악). 검증은 PHENICX로 따로 하므로 전부 학습
        p = SN / "musopen_orch" / "index.json"
        if p.exists() and split == "train" and ORCH_P > 0:
            self.orch = [(SN / "musopen_orch" / f"{t['name']}_strings.npy", SN / "musopen_orch" / f"{t['name']}_other.npy")
                         for t in json.loads(p.read_text())]
        sl = json.loads((F.DATA / "slakh" / "index.json").read_text(encoding="utf-8"))
        tracks = sorted(sl)
        tracks = tracks[:-15] if split == "train" else tracks[-15:]
        self.sl_str, self.sl_oth, self.sl_wind = [], [], []  # 곡별 (현악 스템들, 나머지 스템들)
        for t in tracks:
            st = [s for s in sl[t]["stems"] if s["inst_class"] not in OTHER_EXCLUDE and s["program"] not in SKIP_PROGRAMS]
            S = [s["file"] for s in st if s["program"] in STR_PROGRAMS]
            O = [s["file"] for s in st if s["program"] not in STR_PROGRAMS]
            if S:
                self.sl_str.append((S, O))
            self.sl_wind += [s["file"] for s in st if s["inst_class"] in ("Brass", "Reed", "Pipe")]
            if O:
                self.sl_oth.append(O)
        self.voc = F.Pool(split)

    # ---- 현악 ----
    def strings(self, n, rng):
        """-> (현악, 같은 곡의 나머지 또는 None)"""
        r = rng.random()
        if self.orch and rng.random() < ORCH_P:
            fs, fo = self.orch[rng.integers(len(self.orch))]
            S0, O0 = _ld(fs), _ld(fo)
            st = int(rng.integers(0, max(1, S0.shape[1] - n)))
            return seg(S0, n, rng, st), seg(O0, n, rng, st), "orch"
        if r < 0.45 and self.quartet:
            x = seg(_ld(self.quartet[rng.integers(len(self.quartet))]), n, rng)
            return x, None, "quartet"
        if r < 0.8 and self.ens:
            t = self.ens[rng.integers(len(self.ens))]
            S = [s for s in t["stems"] if s["strings"]]
            O = [s for s in t["stems"] if not s["strings"]]
            if S:
                L = _ld(SN / "ensembleset" / S[0]["file"]).shape[-1]
                st = int(rng.integers(0, max(1, L - n)))
                xs = sum(seg(_ld(SN / "ensembleset" / s["file"]), n, rng, st) * np.float32(10 ** (rng.uniform(-3, 3) / 20)) for s in S)
                xo = sum(seg(_ld(SN / "ensembleset" / s["file"]), n, rng, st) * np.float32(10 ** (rng.uniform(-3, 3) / 20)) for s in O) if O else None
                return xs, xo, "ens"
        S, O = self.sl_str[rng.integers(len(self.sl_str))]
        st = int(rng.integers(0, 30 * SR - n))
        xs = sum(F.pan(np.asarray(F.Pool._ld("slakh", f)[st:st + n], np.float32) / 32767, rng) for f in S)
        xo = sum(F.pan(np.asarray(F.Pool._ld("slakh", f)[st:st + n], np.float32) / 32767, rng) for f in O) if O and rng.random() < 0.7 else None
        return _fit(xs, n), (_fit(xo, n) if xo is not None else None), "slakh"

    # ---- 나머지 ----
    def other(self, n, rng):
        parts = []
        k = int(rng.integers(1, 3))
        for _ in range(k):
            r = rng.random()
            if WIND_P > 0 and self.sl_wind and rng.random() < WIND_P:  # str5: 관악(금관·목관) 단독 음색을 현악과 구분
                f = self.sl_wind[rng.integers(len(self.sl_wind))]
                for _ in range(5):
                    w = _fit(F.pan(np.asarray(F.Pool._ld("slakh", f)[(st := int(rng.integers(0, 30 * SR - n))):st + n], np.float32) / 32767, rng), n)
                    if rms(w) > 1e-3:
                        break
                parts.append(w)
            elif r < 0.45 and self.piano:
                parts.append(seg(_ld(self.piano[rng.integers(len(self.piano))]), n, rng))
            elif r < 0.85:
                O = self.sl_oth[rng.integers(len(self.sl_oth))]
                st = int(rng.integers(0, 30 * SR - n))
                parts.append(_fit(sum(F.pan(np.asarray(F.Pool._ld("slakh", f)[st:st + n], np.float32) / 32767, rng)
                                      * np.float32(10 ** (rng.uniform(-4, 4) / 20)) for f in O), n))
            elif self.orch and rng.random() < 0.6:
                parts.append(seg(_ld(self.orch[rng.integers(len(self.orch))][1]), n, rng))
            elif self.ens:
                t = self.ens[rng.integers(len(self.ens))]
                O = [s for s in t["stems"] if not s["strings"]]
                if O:
                    parts.append(seg(_ld(SN / "ensembleset" / O[rng.integers(len(O))]["file"]), n, rng))
        parts = [p for p in parts if rms(p) > 1e-4]
        if not parts:
            return None
        return sum(p / rms(p) * np.float32(10 ** (rng.uniform(-6, 3) / 20)) for p in parts)


def _fit(x, n):
    if np.isscalar(x):
        return np.zeros((2, n), np.float32)
    if x.shape[-1] < n:
        x = np.pad(x, ((0, 0), (0, n - x.shape[-1])))
    return x[:, :n].astype(np.float32)


def make(pools: Pools, n: int, rng):
    """-> mix, strings (2, n) float32, 출처 태그."""
    for _ in range(20):
        S, Oc, tag = pools.strings(n, rng)
        if rms(S) > 3e-3:
            break
    O = pools.other(n, rng)
    if Oc is not None and rms(Oc) > 1e-4 and rng.random() < (0.9 if tag == "orch" else 0.6):
        Oc = Oc / rms(Oc) * np.float32(10 ** (rng.uniform(-6, 3) / 20))
        O = Oc if O is None else O + Oc
    if O is None:
        O = np.zeros_like(S)
    S = shelf_eq(S, rng)
    if rms(O) > 1e-6:
        O = shelf_eq(O, rng)
        if rng.random() < O_REVERB_P:  # str4: 잔향 긴 피아노·패드가 현악처럼 들리는 혼동을 줄이려고 나머지에도 잔향
            O = reverb(O, rng, rng.uniform(1.0, 3.0))
    if rng.random() < 0.5:
        S = reverb(S, rng)
    lo, hi = -12, 12
    if PIANO_DOM_P > 0 and pools.piano and rng.random() < PIANO_DOM_P:
        P = seg(_ld(pools.piano[rng.integers(len(pools.piano))]), n, rng)
        P = shelf_eq(P, rng)
        if rng.random() < 0.6:
            P = reverb(P, rng, rng.uniform(0.8, 2.5))
        O = P / rms(P) + (O / rms(O) * np.float32(10 ** (rng.uniform(-15, -3) / 20)) if rms(O) > 1e-6 and rng.random() < 0.5 else 0)
        lo, hi = -24, -3
    S = S / rms(S)
    O = O / rms(O) if rms(O) > 1e-6 else O
    S = S * np.float32(10 ** (rng.uniform(lo, hi) / 20))
    r = rng.random()
    if r < 0.08:
        S = S * 0  # 현악 없음: 현악 트랙이 조용해야 한다
    elif r < 0.16 or rms(O) < 1e-6:
        O = O * 0
    if rng.random() < 0.25:  # 목소리 누출(A2): 현악 트랙으로 오면 안 됨
        V = F.make_choir(pools.voc, n, int(rng.integers(1, 9)), rng)
        ref = max(rms(S), rms(O))
        O = O + V / rms(V) * np.float32(ref * 10 ** (rng.uniform(-24, -6) / 20))
    M = S + O
    if rng.random() < 0.3:  # 전체 잔향: 같은 방 → 현악·나머지 모두에 같은 잔향
        rt = rng.uniform(0.5, 2.0)
        sd = int(rng.integers(1 << 30))
        S = reverb(S, np.random.default_rng(sd), rt)
        O = reverb(O, np.random.default_rng(sd), rt)
        M = S + O
    if rng.random() < 0.1:
        S, M = np.repeat(S.mean(0, keepdims=True), 2, 0), np.repeat(M.mean(0, keepdims=True), 2, 0)
    if rng.random() < 0.5:
        S, M = S[::-1].copy(), M[::-1].copy()
    g = rng.uniform(0.3, 0.9) / max(float(np.max(np.abs(M))), 1e-6)
    return (M * g).astype(np.float32), (S * g).astype(np.float32), tag
