"""재연주 실험 공용 함수 (연구소 2026-12-09, 연구 전용 — 반목표 A1 예외는 연구에서만).

- 빈 구간 찾기, 빈 구간 노트 추측(지속음 / 크로마 화음 구성음), 악기별 음역
- 렌더러 A(곡 자체 샘플링), B(곡 자체 배음+잡음 음색 모델, DDSP식 직접 구현), C(VSCO 2 CE, CC0)
운영 엔진(engine/src)은 쓰지도 바꾸지도 않는다.
"""
from __future__ import annotations

import re
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_closing, percentile_filter
from scipy.signal import resample_poly

SR = 44100
HOP = 0.05  # 분석 프레임(초)
RNG = np.random.default_rng(7)

# 악기별 음역(MIDI)과 성부. 피아노는 60 미만 왼손 / 이상 오른손.
RANGE = {"strings": (31, 96), "piano": (24, 100), "guitar": (40, 86)}
SUSTAINED = {"strings": True, "piano": False, "guitar": False}


def hz(m):
    return 440.0 * 2 ** ((np.asarray(m, float) - 69) / 12)


def env_db(x, hop=HOP):
    m = x.mean(0) if x.ndim == 2 else x
    h = int(hop * SR)
    n = len(m) // h
    r = np.sqrt(np.mean(m[: n * h].reshape(n, h) ** 2, 1) + 1e-12)
    return 20 * np.log10(r + 1e-9)


# ---------------------------------------------------------------- 빈 구간
def find_gaps(stem, voc, notes, drop=15.0, min_len=0.3, max_len=8.0):
    """악기 트랙이 주변(±6초 상위 20% 크기)보다 drop dB 넘게 꺼지고, 그때 노래(원곡-MR)가 크고,
    앞뒤 3초 안에 그 악기 노트가 있는 구간 = '가려서 빈 구간'."""
    e = env_db(stem)
    v = env_db(voc)[: len(e)]
    e = e[: len(v)]
    w = int(6 / HOP)
    L = percentile_filter(e, 80, size=2 * w + 1, mode="nearest")
    gmax = np.percentile(e, 99)
    cand = (e < L - drop) & (L > gmax - 30) & (v > np.percentile(v, 60))
    cand = binary_closing(cand, np.ones(int(0.2 / HOP))) & (L > gmax - 30)
    gaps = []
    i = 0
    while i < len(cand):
        if cand[i]:
            j = i
            while j < len(cand) and cand[j]:
                j += 1
            gs, ge = i * HOP, j * HOP
            if min_len <= ge - gs <= max_len:
                before = any(gs - 3 <= n[1] <= gs + 0.3 for n in notes)
                after = any(ge - 0.3 <= n[0] <= ge + 3 for n in notes)
                if before and after:
                    gaps.append([round(gs, 2), round(ge, 2)])
            i = j
        else:
            i += 1
    return gaps, e, L


def find_gaps_vs_orig(stem, ostem, notes, diff=10.0, min_len=0.3, max_len=8.0):
    """진짜 빈 구간: 같은 방식으로 원곡 믹스에서 뽑은 그 악기 트랙(ostem)은 소리가 있는데
    MR에서 뽑은 트랙(stem)은 diff dB 넘게 작은 곳. 원곡에서도 조용하면 쉼표이므로 채우지 않는다.
    (12-09 검증: 첫 판 find_gaps의 빈 구간 12곳 중 5곳은 원곡에서도 현악이 없던 쉼표였다.)"""
    e = env_db(stem)
    o = env_db(ostem)[: len(e)]
    e = e[: len(o)]
    k = int(0.25 / HOP)
    ker = np.ones(k) / k
    es = 10 * np.log10(np.convolve(10 ** (e / 10), ker, "same") + 1e-12)
    os_ = 10 * np.log10(np.convolve(10 ** (o / 10), ker, "same") + 1e-12)
    w = int(6 / HOP)
    Lo = percentile_filter(os_, 80, size=2 * w + 1, mode="nearest")
    gmax = np.percentile(os_, 99)
    cand = (os_ - es > diff) & (os_ > Lo - 18) & (os_ > gmax - 35)
    cand = binary_closing(cand, np.ones(int(0.2 / HOP)))
    gaps = []
    i = 0
    while i < len(cand):
        if cand[i]:
            j = i
            while j < len(cand) and cand[j]:
                j += 1
            gs, ge = i * HOP, j * HOP
            if min_len <= ge - gs <= max_len:
                gaps.append([round(gs, 2), round(ge, 2), round(float(np.mean(os_[i:j] - es[i:j])), 1)])
            i = j
        else:
            i += 1
    return gaps


def overlaps(n, gaps, pad=0.05):
    return any(n[0] < ge - pad and n[1] > gs + pad for gs, ge in gaps)


# ---------------------------------------------------------------- 화음
PCN = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
TEMPL = []
for r in range(12):
    TEMPL.append((PCN[r], [r, (r + 4) % 12, (r + 7) % 12]))
    TEMPL.append((PCN[r] + "m", [r, (r + 3) % 12, (r + 7) % 12]))


def chord_of(chroma_seg):
    c = chroma_seg.mean(1)
    c = c / (np.linalg.norm(c) + 1e-9)
    best, bs = None, -1
    for name, pcs in TEMPL:
        t = np.zeros(12)
        t[pcs] = 1
        t[pcs[0]] = 1.2  # 근음 약간 가중
        s = float(c @ (t / np.linalg.norm(t)))
        if s > bs:
            best, bs = (name, pcs), s
    return best[0], best[1], round(bs, 3)


def voice(pcs, ref, lo, hi, nv):
    """화음 구성음만으로 nv개 음을 고른다. ref(직전 음들)에 가장 가까운 구성음으로 이어 감(성부 진행)."""
    cands = [p for p in range(lo, hi + 1) if p % 12 in pcs]
    if not cands:
        return []
    out = []
    ref = sorted(ref)[-nv:] if ref else []
    if not ref:
        mid = (lo + hi) // 2
        ref = [mid - 7 + 5 * i for i in range(nv)]
    for r in ref:
        c = min(cands, key=lambda p: (abs(p - r), p))
        if c not in out:
            out.append(c)
    # 빠진 구성음이 있고 음 수가 모자라면 채움
    for pc in pcs:
        if len(out) >= nv:
            break
        if all(p % 12 != pc for p in out):
            near = [p for p in cands if p % 12 == pc]
            c = min(near, key=lambda p: abs(p - np.mean(out or [lo])))
            out.append(c)
    return sorted(out)


def fill_gap(inst, gs, ge, notes, chroma, chroma_hop, force_chord=False):
    """빈 구간 하나를 채울 노트 목록과 사용 규칙을 돌려준다."""
    lo, hi = RANGE[inst]
    prev = [n for n in notes if gs - 0.5 <= n[1] <= gs + 0.25 and n[0] < gs]
    nxt = [n for n in notes if ge - 0.25 <= n[0] <= ge + 0.5 and n[1] > ge]
    amp_b = float(np.mean([n[3] for n in prev])) if prev else None
    amp_a = float(np.mean([n[3] for n in nxt])) if nxt else None
    amp = np.nanmean([a for a in (amp_b, amp_a) if a is not None] or [0.3])
    bridges = sorted({n[2] for n in prev} & {n[2] for n in nxt})
    out = []
    if bridges and not force_chord:
        for p in bridges:
            out.append([gs - 0.1, ge + 0.1, p, amp, "sustain"])
        return out, {"rule": "sustain", "pitches": bridges}
    # 화음: 1초 창마다 원곡 크로마로 화음을 읽고 같은 화음은 합침
    ref_all = [n for n in notes if gs - 2.0 <= n[1] and n[0] < gs]
    ref = sorted({n[2] for n in ref_all if n[1] >= gs - 1.0}) or sorted({n[2] for n in ref_all})
    if not ref:
        ref = sorted({n[2] for n in nxt})
    nv = int(np.clip(len(ref), 1, 4 if inst != "piano" else 6))
    segs = []
    t = gs
    while t < ge - 1e-6:
        u = min(ge, t + 1.0)
        if ge - u < 0.4:
            u = ge
        a, b = int(t / chroma_hop), max(int(t / chroma_hop) + 1, int(u / chroma_hop))
        name, pcs, sc = chord_of(chroma[:, a:b])
        if segs and segs[-1][2] == name:
            segs[-1][1] = u
        else:
            segs.append([t, u, name, pcs, sc])
        t = u
    info = {"rule": "chord", "chords": []}
    cur = ref
    for k, (a, b, name, pcs, sc) in enumerate(segs):
        if inst == "piano":
            lh = [p for p in cur if p < 60]
            rh = [p for p in cur if p >= 60]
            ps = voice(pcs, lh, 28, 59, max(1, min(2, len(lh) or 1))) + voice(pcs, rh, 60, 88, max(1, min(4, len(rh) or 2)))
        else:
            ps = voice(pcs, cur, lo, hi, nv)
        s0 = a - (0.1 if k == 0 else 0.0)
        s1 = b + (0.1 if k == len(segs) - 1 else 0.0)
        for p in ps:
            out.append([s0, s1, p, amp, "chord"])
        info["chords"].append([round(a, 2), round(b, 2), name, sc, ps])
        cur = ps
    return out, info


# ---------------------------------------------------------------- 공통 렌더 도구
def resample_ratio(x, r):
    """x를 r배 빠르게(음높이 r배). x: (2, n)."""
    if abs(r - 1) < 1e-4:
        return x
    fr = Fraction(1 / r).limit_denominator(400)
    return resample_poly(x, fr.numerator, fr.denominator, axis=1).astype(np.float32)


def stretch_loop(x, n, start, seg=0.35, xf=0.08):
    """지속음 늘이기: start 뒤 지속부에서 seg초 조각을 무작위로 골라 xf초 등전력 교차로 이어 붙임."""
    if x.shape[1] >= n:
        return x[:, :n]
    S, X = int(seg * SR), int(xf * SR)
    lo, hi = start, x.shape[1] - S - 1
    if hi <= lo:
        reps = int(np.ceil(n / x.shape[1])) + 1
        return np.tile(x, reps)[:, :n]
    out = x[:, : hi].copy()
    fi = np.sqrt(np.linspace(0, 1, X, dtype=np.float32))
    fo = np.sqrt(1 - np.linspace(0, 1, X, dtype=np.float32))
    while out.shape[1] < n:
        p = int(RNG.integers(lo, hi))
        g = x[:, p:p + S]
        out[:, -X:] = out[:, -X:] * fo + g[:, :X] * fi
        out = np.concatenate([out, g[:, X:]], 1)
    return out[:, :n]


def adsr(n, att, rel, sustained=True):
    e = np.ones(n, np.float32)
    a = min(int(att * SR), n // 2)
    r = min(int(rel * SR), n // 2)
    if a > 0:
        e[:a] = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, a))
    if r > 0:
        e[-r:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, r))
    return e


def place(buf, y, t0):
    s = int(round(t0 * SR))
    a, b = max(0, s), min(buf.shape[1], s + y.shape[1])
    if b > a:
        buf[:, a:b] += y[:, a - s:b - s]


def note_env(inst, n, attack_override=None):
    if SUSTAINED[inst]:
        return adsr(n, attack_override or 0.08, 0.2)
    return adsr(n, 0.003, 0.15)


# ---------------------------------------------------------------- 국소 STFT와 배음 마스크
def lstft(x, nfft=4096, hop=512):
    w = np.hanning(nfft).astype(np.float32)
    m = x if x.ndim == 2 else x[None]
    pad = np.pad(m, ((0, 0), (nfft // 2, nfft // 2)))
    nf = 1 + (pad.shape[1] - nfft) // hop
    idx = np.arange(nfft)[None] + hop * np.arange(nf)[:, None]
    fr = pad[:, idx] * w
    return np.fft.rfft(fr, axis=-1), w  # (ch, frames, bins)


def listft(X, w, n, nfft=4096, hop=512):
    fr = np.fft.irfft(X, n=nfft, axis=-1) * w
    ch, nf, _ = fr.shape
    out = np.zeros((ch, nfft + hop * (nf - 1)), np.float32)
    ws = np.zeros(out.shape[1], np.float32)
    for i in range(nf):
        out[:, i * hop:i * hop + nfft] += fr[:, i]
        ws[i * hop:i * hop + nfft] += w ** 2
    out /= np.maximum(ws, 1e-6)
    return out[:, nfft // 2:nfft // 2 + n]


def harm_mask(f0, nbins=2049, nfft=4096, kmax=60):
    # 폭: 합주 현악의 비브라토 퍼짐(±30~50센트)과 방 울림을 남기려고 배음 주파수의 2.5%(약 43센트) 표준편차
    f = np.arange(nbins) * SR / nfft
    m = np.zeros(nbins, np.float32)
    for k in range(1, kmax + 1):
        fk = k * f0
        if fk > 16000:
            break
        bw = max(18.0, fk * 0.025)
        m = np.maximum(m, np.exp(-0.5 * ((f - fk) / bw) ** 2))
    return m


def extract_note(stem, n, inst):
    """노트 하나를 배음 마스크로 트랙에서 떼어 낸다. (샘플, 깨끗함 점수, 배음 진폭들, 잔여 스펙트럼)"""
    s, e, p, a = n[:4]
    pre = 0.03 if not SUSTAINED[inst] else 0.05
    dur = min(e - s, 3.0 if SUSTAINED[inst] else 2.5)
    i0 = max(0, int((s - pre) * SR))
    i1 = min(stem.shape[1], int((s + dur + 0.25) * SR))
    seg = stem[:, i0:i1]
    if seg.shape[1] < 8192:
        return None
    X, w = lstft(seg)
    f0 = float(hz(p))
    M = harm_mask(f0)
    Y = X * M
    y = listft(Y, w, seg.shape[1])
    P = np.abs(X.mean(0)) ** 2
    core = slice(int(pre * SR / 512) + 3, max(int(pre * SR / 512) + 4, int((pre + dur) * SR / 512) - 2))
    ratio = float(np.sum(P[core] * M ** 2) / (np.sum(P[core]) + 1e-12))
    # 배음 진폭(B 학습용): 각 배음 주변 최대치, 프레임 중앙값
    f = np.arange(P.shape[1]) * SR / 4096
    amps = []
    for k in range(1, 41):
        fk = k * f0
        if fk > 16000:
            break
        bw = max(14.0, fk * 0.012)
        sel = (f > fk - bw) & (f < fk + bw)
        amps.append(np.median(np.sqrt(P[core][:, sel].max(1) + 1e-20)))
    resid = np.median(np.abs((X * (1 - M)).mean(0))[core], 0)
    henv = np.sqrt(np.sum(P * M ** 2, 1))
    return {"y": y.astype(np.float32), "ratio": ratio, "amps": np.array(amps), "resid": resid,
            "henv": henv, "pitch": p, "amp": a, "dur": dur, "pre": pre}


# ---------------------------------------------------------------- A: 곡 자체 샘플 악기
class SelfSampler:
    def __init__(self, inst, stem, notes, gaps, max_notes=400):
        self.inst = inst
        min_d = 0.35 if SUSTAINED[inst] else 0.2
        cand = [n for n in notes if n[1] - n[0] >= min_d and not overlaps(n, gaps)]
        cand.sort(key=lambda n: -(n[3] * min(n[1] - n[0], 2.0)))
        cand = cand[:max_notes]
        self.samples = {}
        self.learn = []
        for n in cand:
            r = extract_note(stem, n, inst)
            if r is None:
                continue
            self.learn.append(r)
            self.samples.setdefault(n[2], []).append(r)
        for p in self.samples:
            self.samples[p].sort(key=lambda r: -(r["ratio"] * np.sqrt(r["dur"])))
            self.samples[p] = self.samples[p][:2]
        self.pitches = np.array(sorted(self.samples))

    def render(self, note, attack=None):
        s, e, p, a = note[:4]
        if len(self.pitches) == 0:
            return None
        ps = int(self.pitches[np.argmin(np.abs(self.pitches - p) + 0.01 * (self.pitches > p))])
        cands = self.samples[ps]
        smp = cands[int(RNG.integers(0, len(cands)))]
        y = resample_ratio(smp["y"], 2 ** ((p - ps) / 12))
        d = e - s
        sustained = SUSTAINED[self.inst]
        n = int((d + (0.2 if sustained else 0.3)) * SR) + int(smp["pre"] * SR)
        if sustained:
            y = stretch_loop(y, n, start=int((smp["pre"] + 0.15) * SR))
        else:
            y = y[:, :n]
        g = float(np.clip(a / max(smp["amp"], 1e-3), 0.3, 3.0))
        env = note_env(self.inst, y.shape[1], attack)
        return y * env * g, s - smp["pre"], abs(p - ps)


# ---------------------------------------------------------------- B: 곡 자체 배음+잡음 음색 모델
class HarmonicModel:
    """곡의 악기 트랙에서 측정한 배음 분포(음높이 6반음 구간별)와 잡음 스펙트럼, 어택/감쇠로 노트를 합성.
    DDSP(Engel et al. 2020)의 '배음 가산 합성 + 필터 잡음' 구조를 신경망 없이 측정값 표로 직접 구현."""

    def __init__(self, inst, learn):
        self.inst = inst
        self.table = {}
        rows = {}
        resid = []
        atts, decs = [], []
        for r in learn:
            if r["ratio"] < 0.3 or len(r["amps"]) < 2:
                continue
            a = r["amps"] / (np.linalg.norm(r["amps"]) + 1e-12)
            rows.setdefault(r["pitch"] // 6, []).append(a)
            hsum = np.sum(r["amps"] ** 2)
            resid.append(r["resid"] / (np.sqrt(hsum) + 1e-12))
            he = r["henv"]
            if len(he) > 10:
                pk = int(np.argmax(he))
                k90 = int(np.argmax(he >= 0.9 * he[pk]))
                atts.append(max(0, k90 - int(r["pre"] * SR / 512)) * 512 / SR)
                tail = 20 * np.log10(he[pk:] + 1e-9)
                if len(tail) > 8:
                    t = np.arange(len(tail)) * 512 / SR
                    decs.append(np.polyfit(t, tail, 1)[0])
        for b, v in rows.items():
            L = max(len(x) for x in v)
            M = np.full((len(v), L), np.nan)
            for i, x in enumerate(v):
                M[i, :len(x)] = x
            self.table[b] = np.nan_to_num(np.nanmedian(M, 0))
        self.bins = np.array(sorted(self.table))
        self.noise = np.median(np.array(resid), 0) if resid else np.zeros(2049)
        self.attack = float(np.clip(np.median(atts) if atts else 0.1, 0.03, 0.35))
        self.decay = float(np.clip(np.median(decs) if decs else -12, -40, -2))  # dB/s (피아노·기타)
        self.n_learn = len(resid)

    def profile(self, p):
        b = int(self.bins[np.argmin(np.abs(self.bins - p // 6))])
        return self.table[b]

    def render(self, note, attack=None):
        s, e, p, a = note[:4]
        if len(self.bins) == 0:
            return None
        sustained = SUSTAINED[self.inst]
        d = e - s
        n = int((d + (0.25 if sustained else 0.6)) * SR)
        t = np.arange(n) / SR
        prof = self.profile(p)
        f0 = float(hz(p))
        y = np.zeros((2, n), np.float32)
        voices = [(-7, -0.35), (0, 0.0), (6, 0.35)] if sustained else [(0, 0.0)]
        for cents, pan in voices:
            if sustained:
                depth = 10 + 6 * RNG.random()
                rate = 5.0 + RNG.random()
                ramp = np.clip((t - 0.25) / 0.4, 0, 1)
                dev = cents + depth * ramp * np.sin(2 * np.pi * rate * t + RNG.random() * 6.28)
            else:
                dev = np.full(n, float(cents))
            f = f0 * 2 ** (dev / 1200)
            ph = 2 * np.pi * np.cumsum(f) / SR
            v = np.zeros(n, np.float32)
            for k, ak in enumerate(prof, 1):
                if k * f0 > 16000 or ak < 1e-4:
                    continue
                if sustained:
                    v += (ak * np.sin(k * ph + RNG.random() * 6.28)).astype(np.float32)
                else:
                    # 높은 배음이 더 빨리 꺼짐(곡에서 잰 감쇠율을 배음 번호로 키움)
                    dk = self.decay * (1 + 0.15 * (k - 1))
                    v += (ak * 10 ** (dk * t / 20) * np.sin(k * ph + RNG.random() * 6.28)).astype(np.float32)
            gl, gr = np.sqrt(0.5 * (1 - pan)), np.sqrt(0.5 * (1 + pan))
            y[0] += v * gl / len(voices) ** 0.5
            y[1] += v * gr / len(voices) ** 0.5
        # 잡음(활 긁힘 / 해머): 곡에서 잰 잔여 스펙트럼 모양
        wn = RNG.standard_normal((2, n)).astype(np.float32)
        W = np.fft.rfft(wn, axis=1)
        fbin = np.arange(W.shape[1]) * SR / n
        shape = np.interp(fbin, np.arange(len(self.noise)) * SR / 4096, self.noise)
        nz = np.fft.irfft(W * shape, n=n, axis=1).astype(np.float32)
        nz = nz / (np.std(nz) + 1e-9) * np.std(y) * float(np.clip(np.linalg.norm(self.noise) / 1.0, 0.02, 0.5))
        if not sustained:
            nz *= np.exp(-t / 0.04)
        y += nz
        env = adsr(n, attack or self.attack, 0.2) if sustained else adsr(n, 0.002, 0.2)
        y *= env * a / (np.max(np.abs(y)) + 1e-9)
        return y, s, 0


# ---------------------------------------------------------------- C: VSCO 2 CE (CC0) 비교 기준
NOTE_RE = re.compile(r"_([A-G])(#|b)?(-?\d)_")
SEMI = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def _trim(x, thr=-45):
    e = env_db(x, 0.005)
    k = int(np.argmax(e > e.max() + thr))
    return x[:, max(0, k * int(0.005 * SR) - 64):]


class VSCO:
    def __init__(self, inst, root: Path):
        import soundfile as sf
        self.inst = inst
        self.samples = {}  # pitch -> list of (layer, y)
        if inst == "strings":
            for sub in ("Violin_Section", "Viola_Section", "Cello_Section"):
                for f in sorted((root / sub).glob("*.wav")):
                    m = NOTE_RE.search(f.name)
                    if not m:
                        continue
                    p = 12 * (int(m.group(3)) + 1) + SEMI[m.group(1)] + (1 if m.group(2) == "#" else -1 if m.group(2) == "b" else 0)
                    lay = 0 if "_v1" in f.name else 1
                    self.samples.setdefault(p, []).append((lay, f))
        elif inst == "piano":
            for f in sorted((root / "Upright_Piano").glob("Player_dyn*_rr1_*.wav")):
                k = int(f.stem.split("_")[-1])
                lay = int(f.stem.split("_")[1][3:]) - 1
                p = 21 + 2 * k if k < 44 else 108
                self.samples.setdefault(p, []).append((lay, f))
        self.pitches = np.array(sorted(self.samples))
        self._cache = {}
        self._sf = sf

    def _load(self, f):
        if f not in self._cache:
            x, sr = self._sf.read(str(f), dtype="float32", always_2d=True)
            x = x.T
            if x.shape[0] == 1:
                x = np.repeat(x, 2, 0)
            x = x[:2]
            if sr != SR:
                fr = Fraction(SR, sr).limit_denominator(1000)
                x = resample_poly(x, fr.numerator, fr.denominator, axis=1).astype(np.float32)
            self._cache[f] = _trim(x)
        return self._cache[f]

    def render(self, note, attack=None):
        if len(self.pitches) == 0:
            return None
        s, e, p, a = note[:4]
        ps = int(self.pitches[np.argmin(np.abs(self.pitches - p))])
        lays = self.samples[ps]
        want = 1 if a > 0.45 else 0
        lay, f = min(lays, key=lambda t: abs(t[0] - want * (max(l for l, _ in lays))))
        y = resample_ratio(self._load(f), 2 ** ((p - ps) / 12))
        sustained = SUSTAINED[self.inst]
        n = int((e - s + (0.25 if sustained else 0.4)) * SR)
        y = stretch_loop(y, n, start=int(0.4 * SR)) if sustained else y[:, :n]
        env = note_env(self.inst, y.shape[1], attack)
        return y * env * a / (np.max(np.abs(y)) + 1e-9), s, abs(p - ps)


class SineBaseline:
    """측정 눈금용 바닥 기준: 배음 없는 사인파(같은 노트, 같은 셈여림). 청취 파일로는 안 냄."""

    def __init__(self, inst):
        self.inst = inst

    def render(self, note, attack=None):
        s, e, p, a = note[:4]
        n = int((e - s + 0.2) * SR)
        t = np.arange(n) / SR
        v = np.sin(2 * np.pi * float(hz(p)) * t).astype(np.float32) * note_env(self.inst, n, attack)
        return np.stack([v, v]) * a, s, 0


def follow_level(y, stem, gaps_w, hop=0.05, lo_db=-40.0, hi_db=15.0, gap_target=None):
    """셈여림: 빈 구간 밖은 실제 트랙의 크기 흐름(0.2초 평활)을 따르고, 빈 구간 안은 앞(0.1~0.6초 전)과
    뒤(0.1~0.6초 후) 크기를 dB로 직선 보간한 크기로 맞춘다. 트랙이 조용한 곳의 잘못 옮긴 노트는 자연히 꺼진다.
    gap_target(원곡 믹스에서 같은 방식으로 뽑은 그 악기 트랙)이 있으면 빈 구간 안 크기는 그 크기(0.3초 평활)를 쓴다.
    (12-09: s09 겟세마네는 빈 구간 앞뒤의 MR 현악도 이미 작아서, 앞뒤 보간만 쓰면 채운 소리가 MR보다 28~33dB 작아 안 들렸다.)"""
    h = int(hop * SR)
    n = y.shape[1] // h
    def pw(x):
        m = x.mean(0)[: n * h].reshape(n, h)
        return np.mean(m ** 2, 1)
    k = np.ones(4) / 4
    R = np.convolve(pw(y), k, "same") + 1e-14
    S = np.convolve(pw(stem), k, "same") + 1e-14
    T = 10 * np.log10(S)
    tt = (np.arange(n) + 0.5) * hop
    for gs, ge in gaps_w:
        b = (tt > gs - 0.6) & (tt < gs - 0.1)
        a = (tt > ge + 0.1) & (tt < ge + 0.6)
        lb = float(10 * np.log10(np.mean(S[b]))) if b.any() else None
        la = float(10 * np.log10(np.mean(S[a]))) if a.any() else None
        lb = la if lb is None else lb
        la = lb if la is None else la
        if lb is None:
            continue
        g = (tt >= gs - 0.1) & (tt <= ge + 0.1)
        T[g] = np.interp(tt[g], [gs, ge], [lb, la])
        if gap_target is not None:
            O = np.convolve(pw(gap_target), np.ones(6) / 6, "same") + 1e-14
            T[g] = np.minimum(10 * np.log10(O[g]), T[g] + 25)
    G = np.clip(T - 10 * np.log10(R), lo_db, hi_db)
    G[10 * np.log10(R) < 10 * np.log10(R.max()) - 70] = lo_db
    gs_ = np.interp(np.arange(y.shape[1]) / SR, tt, 10 ** (G / 20))
    return (y * gs_).astype(np.float32)


def click_count(x, thr=10.0):
    """진짜 딸깍(표본 단위 불연속) 세기: 2차 차분(고역) 크기가 앞뒤 20ms RMS의 thr배를 넘고 3ms 안에 끝나는 곳."""
    m = x.mean(0)
    d2 = np.abs(np.diff(m, 2))
    w = int(0.02 * SR)
    ker = np.ones(w) / w
    loc = np.sqrt(np.convolve(d2 ** 2, ker, "same")) + 1e-6
    full = 20 * np.log10(np.sqrt(np.convolve(m ** 2, ker, "same")) + 1e-9)
    hit = (d2 > thr * loc) & (full[1:-1] > full.max() - 50)
    idx = np.where(hit)[0]
    if len(idx) == 0:
        return 0
    groups = np.split(idx, np.where(np.diff(idx) > int(0.003 * SR))[0] + 1)
    return int(sum(1 for g in groups if g[-1] - g[0] < int(0.003 * SR)))


THIRD = 40.0 * 2 ** (np.arange(0, 28) / 3)  # 1/3옥타브 경계 40Hz~16kHz


def band_ltas(x, mask_samples=None):
    m = x.mean(0)
    if mask_samples is not None:
        m = m[mask_samples[: len(m)]]
    P = np.abs(np.fft.rfft(m)) ** 2
    f = np.fft.rfftfreq(len(m), 1 / SR)
    return np.array([10 * np.log10(np.mean(P[(f >= a) & (f < b)]) + 1e-20) for a, b in zip(THIRD[:-1], THIRD[1:])])


def apply_eq(y, eq_db):
    """1/3옥타브 띠별 dB 보정을 영위상(FFT)으로 적용."""
    Y = np.fft.rfft(y, axis=1)
    f = np.fft.rfftfreq(y.shape[1], 1 / SR)
    cen = np.sqrt(THIRD[:-1] * THIRD[1:])
    g = np.interp(np.log(np.maximum(f, 20)), np.log(cen), eq_db)
    return np.fft.irfft(Y * 10 ** (g / 20), n=y.shape[1], axis=1).astype(np.float32)


def render_notes(renderer, notes, t0, t1, fill_attack=0.15):
    """[t0, t1] 창 안에 노트들을 렌더(창 시작 = 0)."""
    buf = np.zeros((2, int((t1 - t0) * SR)), np.float32)
    shifts = []
    for n in notes:
        if n[1] < t0 - 0.5 or n[0] > t1:
            continue
        att = fill_attack if (len(n) > 4 and n[4] in ("sustain", "chord")) else None
        r = renderer.render(n, att)
        if r is None:
            continue
        y, start, sh = r
        place(buf, y, start - t0)
        shifts.append(sh)
    return buf, (float(np.mean(shifts)) if shifts else 0.0)


# ---------------------------------------------------------------- A2: 구간 이어 붙이기(연결 합성)
def piano_roll(notes, n_frames, hop=HOP):
    roll = np.zeros((128, n_frames), bool)
    for s, e, p, *_ in notes:
        a, b = int(s / hop), max(int(s / hop) + 1, int(e / hop))
        roll[p, max(0, a):min(n_frames, b)] = True
    return roll


class ConcatFill:
    """빈 구간에 필요한 음 묶음(지속음 또는 화음 구성음)을 그 곡의 같은 악기 트랙에서
    같은 음 묶음이 실제로 울리던 다른 구간을 찾아 통째로 가져와 이어 붙인다(필요하면 ±2반음 이동).
    노트 하나씩이 아니라 '그 곡의 그 합주 소리' 자체를 쓰는 방식."""

    def __init__(self, inst, stem, notes, gaps, exclude=()):
        self.inst = inst
        self.stem = stem
        n = stem.shape[1] // int(HOP * SR)
        self.roll = piano_roll(notes, n)
        e = env_db(stem)[:n]
        L = percentile_filter(e, 80, size=int(12 / HOP) + 1, mode="nearest")
        ok = e > L - 15
        t = np.arange(n) * HOP
        for gs, ge in list(gaps) + list(exclude):
            ok &= ~((t > gs - 0.5) & (t < ge + 0.5))
        self.ok = ok
        self.n = n

    def find(self, pset, dur):
        L = max(1, int((dur + 0.3) / HOP))
        best = (-1, 0, 0)
        pset = sorted(set(pset))
        roll = self.roll
        okc = np.convolve(self.ok.astype(float), np.ones(L), "valid") / L
        for sh in (0, -1, 1, -2, 2):
            src = [p - sh for p in pset if 0 <= p - sh < 128]
            if len(src) != len(pset):
                continue
            want = np.zeros(128, bool)
            want[src] = True
            wpc = np.zeros(12)
            wpc[[p % 12 for p in src]] = 1
            inter = roll[want].sum(0)
            uni = roll.sum(0) + len(src) - inter
            jac = inter / np.maximum(uni, 1)
            pcr = np.zeros((12, self.n))
            for pc in range(12):
                pcr[pc] = roll[pc::12].any(0)
            jpc = (pcr * wpc[:, None]).sum(0) / np.maximum(np.maximum(pcr.sum(0), wpc.sum()), 1)
            sc = 0.7 * jac + 0.3 * jpc
            scc = np.convolve(sc, np.ones(L), "valid") / L
            scc = scc * (okc > 0.95) - 0.1 * abs(sh)
            i = int(np.argmax(scc))
            if scc[i] > best[0]:
                best = (float(scc[i]), i, sh)
        return best

    def render_segment(self, a, b, pset):
        sc, i, sh = self.find(pset, b - a)
        if sc <= 0:
            return None, sc, sh
        s0 = int(i * HOP * SR)
        need = int((b - a + 0.3) / (2 ** (sh / 12)) * SR)
        y = self.stem[:, s0:s0 + need]
        y = resample_ratio(y, 2 ** (sh / 12))
        return y, sc, sh


def render_concat(cf, fills, t0, t1, xf=0.08):
    """fills(같은 시작·끝을 가진 노트 = 한 묶음)를 연결 합성으로 렌더. 묶음 경계는 xf초 등전력 교차."""
    buf = np.zeros((2, int((t1 - t0) * SR)), np.float32)
    segs = {}
    for f in fills:
        segs.setdefault((round(f[0], 3), round(f[1], 3)), []).append(f[2])
    info = []
    for (a, b), ps in sorted(segs.items()):
        if b < t0 or a > t1:
            continue
        y, sc, sh = cf.render_segment(a, b, ps)
        if y is None:
            continue
        n = y.shape[1]
        X = min(int(xf * SR), n // 3)
        w = np.ones(n, np.float32)
        w[:X] = np.sqrt(np.linspace(0, 1, X))
        w[-X:] = np.sqrt(np.linspace(1, 0, X))
        place(buf, y * w, a - 0.1 - t0)
        info.append([a, b, sorted(ps), round(sc, 3), sh])
    return buf, info
