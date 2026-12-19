"""채보된 음마다 '피아노 음인가, 다른 악기 음이 새어 든 것인가'를 가를 단서를 잰다 (12-19 대표 연구 과제).

세 갈래:
  맥락(악보만 봄): 두 손으로 한 번에 칠 수 있는 화음인가, 주변 음들과 동떨어진 음역인가, 주변보다 약한가
  음색(분리된 피아노 트랙): 원곡 대비 피아노 트랙에 남은 비율, 피아노처럼 감쇠하나, 타건처럼 시작하나, 떨림(비브라토)
  트랙 비교: 같은 음 높이가 다른 트랙(보컬·현악·그 밖)에 더 크게 있나

사용(모듈): note_features(notes, piano_path, mix_path, other_paths) → 음마다 특징 dict 목록
notes는 (시작 초, 끝 초, MIDI 음 높이, 세기) 목록.
"""
from __future__ import annotations

from pathlib import Path

import librosa
import numpy as np

SR = 22050
HOP = 256
BPO = 60  # 반음당 5칸
FMIN = 27.5  # A0 = MIDI 21
NBINS = 500
HAND = 16  # 한 손 최대 폭(반음): 장10도
CLUSTER = 0.05  # 동시에 친 음으로 볼 시작 차(초)


def load(path: Path, n: int | None = None) -> np.ndarray:
    y, _ = librosa.load(str(path), sr=SR, mono=True)
    if n is not None:
        y = y[:n] if len(y) >= n else np.pad(y, (0, n - len(y)))
    return y


def lag(a: np.ndarray, b: np.ndarray, max_lag: int = 2048) -> int:
    """b를 몇 샘플 밀어야 a와 맞는지(앞 20초 상호상관). mp3 인코더 지연 보정용."""
    n = min(len(a), len(b), 20 * SR)
    fa, fb = np.fft.rfft(a[:n], 2 * n), np.fft.rfft(b[:n], 2 * n)
    cc = np.fft.irfft(fa * np.conj(fb))
    cc = np.concatenate([cc[-max_lag:], cc[:max_lag + 1]])
    return int(np.argmax(cc)) - max_lag


def shift(y: np.ndarray, k: int) -> np.ndarray:
    if k > 0:
        return np.concatenate([np.zeros(k, y.dtype), y[:-k]])
    if k < 0:
        return np.concatenate([y[-k:], np.zeros(-k, y.dtype)])
    return y


def cqt(y: np.ndarray) -> np.ndarray:
    return np.abs(librosa.cqt(y, sr=SR, hop_length=HOP, fmin=FMIN, n_bins=NBINS, bins_per_octave=BPO))


def harm(M: np.ndarray, p: int, f0: int, f1: int, hs=(1, 2, 3, 4)) -> np.ndarray:
    """음 높이 p의 배음(1~4배) 크기를 프레임마다 더한다(배음 h는 1/h 가중, 각 ±0.4반음 안 최댓값)."""
    out = np.zeros(max(1, f1 - f0))
    for h in hs:
        k = int(round((p - 21 + 12 * np.log2(h)) * BPO / 12))
        if k + 2 >= M.shape[0]:
            break
        x = M[max(0, k - 2):k + 3, f0:f1]
        if x.shape[1]:
            out[:x.shape[1]] += x.max(axis=0)[:len(out)] / h
    return out


def db(x) -> float:
    return float(20 * np.log10(np.maximum(x, 1e-7)))


def playable(ps: list[int]) -> bool:
    """동시에 친 음들을 두 손(각 폭 HAND 이하, 5음 이하, 아래 손·위 손)으로 나눌 수 있나."""
    ps = sorted(ps)
    for s in range(len(ps) + 1):
        lo, hi = ps[:s], ps[s:]
        if len(lo) <= 5 and len(hi) <= 5 and (not lo or lo[-1] - lo[0] <= HAND) and (not hi or hi[-1] - hi[0] <= HAND):
            return True
    return False


def context_features(notes) -> list[dict]:
    on = np.array([n[0] for n in notes])
    pit = np.array([n[2] for n in notes])
    vel = np.array([n[3] for n in notes], dtype=float)
    feats = []
    for i, (t0, t1, p, v) in enumerate(notes):
        cl = np.where(np.abs(on - t0) <= CLUSTER)[0]
        cps = pit[cl].tolist()
        f = {"dur": t1 - t0, "pitch": p, "n_cluster": len(cl), "cluster_span": max(cps) - min(cps)}
        ok = playable(cps)
        rest = [q for j, q in zip(cl, cps) if j != i]
        # 못 치는 화음인데 이 음을 빼면 칠 수 있게 되는 바깥쪽 음 → 다른 악기 의심
        f["unplayable_extreme"] = float((not ok) and bool(rest) and (p >= max(rest) or p <= min(rest)) and playable(rest))
        f["unplayable_cluster"] = float(not ok)
        win = np.where((np.abs(on - t0) <= 1.5) & (np.arange(len(notes)) != i))[0]
        f["gap_up"] = float(p - pit[win].max()) if len(win) else 24.0
        f["gap_down"] = float(pit[win].min() - p) if len(win) else 24.0
        f["gap_out"] = max(f["gap_up"], f["gap_down"])
        f["nb_1s"] = float(np.sum((np.abs(on - t0) <= 1.0))) - 1
        w2 = np.where(np.abs(on - t0) <= 2.0)[0]
        f["vel_rel"] = float(v - np.median(vel[w2]))
        f["vel"] = float(v)
        feats.append(f)
    return feats


def stft(y: np.ndarray, n_fft: int) -> np.ndarray:
    return np.abs(librosa.stft(y, n_fft=n_fft, hop_length=HOP, center=True))


def band(S: np.ndarray, n_fft: int, p: int, f0: int, f1: int, hs=(1, 2, 3, 4)) -> np.ndarray:
    """STFT에서 음 높이 p의 배음(±3%) 크기를 프레임마다 더한다(배음 h는 1/h 가중)."""
    hz = float(librosa.midi_to_hz(p))
    df = SR / n_fft
    out = np.zeros(max(1, f1 - f0))
    for h in hs:
        fc = hz * h
        if fc > SR / 2 - 200:
            break
        lo, hi = int(np.floor(fc * 0.97 / df)), int(np.ceil(fc * 1.03 / df)) + 1
        x = S[lo:hi, f0:f1]
        if x.shape[1]:
            out[:x.shape[1]] += x.max(axis=0)[:len(out)] / h
    return out


def audio_features(notes, piano: np.ndarray, mix: np.ndarray, others: list[np.ndarray]) -> list[dict]:
    """음색 단서. 낮은 음은 CQT 창이 길어(A2 약 0.8초) 시간 모양이 뭉개지므로(12-19 버그),
    감쇠·떨림은 긴 STFT(4096, 0.19초), 시작 속도는 짧은 STFT(1024, 0.05초)로 잰다."""
    Mp, Mm = cqt(piano), cqt(mix)
    Mo = sum(cqt(o) for o in others) if others else None
    SL, SS = stft(piano, 4096), stft(piano, 1024)
    flux = librosa.onset.onset_strength(y=piano, sr=SR, hop_length=HOP)
    nf = Mp.shape[1]
    fr = lambda t: int(round(t * SR / HOP))
    feats = []
    for i, (t0, t1, p, _) in enumerate(notes):
        f0 = min(fr(t0), nf - 1)
        f1 = min(nf, max(f0 + 4, fr(min(t1, t0 + 0.4))))
        ep, em = harm(Mp, p, f0, f1), harm(Mm, p, f0, f1)
        f = {"mask_db": db(ep.mean()) - db(em.mean())}
        if Mo is not None:
            f["other_db"] = db(harm(Mo, p, f0, f1).mean()) - db(ep.mean())
        # 같은 음을 다시 치기 전까지만 본다
        nxt = min([n[0] for n in notes[i + 1:] if n[2] == p and n[0] > t0 + 0.03] + [t0 + 1.0])
        g_end = min(nf, fr(nxt))
        # 감쇠(dB/초): 봉우리(시작 후 0.25초 안) 뒤 0.35초의 기울기. 피아노는 줄고, 현악·노래·패드는 버티거나 커진다
        a0 = max(0, f0 - 2)
        e = np.array([db(x) for x in band(SL, 4096, p, a0, g_end)])
        pk = int(np.argmax(e[:max(1, fr(0.25))]))
        seg = e[pk:pk + fr(0.35)]
        f["decay_db_s"] = float(np.polyfit(np.arange(len(seg)) * HOP / SR, seg, 1)[0]) if len(seg) >= 6 else np.nan
        f["drop_db"] = float(seg[0] - seg[-1]) if len(seg) >= 6 else np.nan
        # 시작 속도(ms): 짧은 창에서 봉우리까지 걸린 시간. 피아노는 바로, 활·숨으로 내는 소리는 천천히 커진다
        es = band(SS, 1024, p, a0, min(nf, f0 + fr(0.3)), (1, 2, 3, 4, 5, 6))
        f["rise_ms"] = float((int(np.argmax(es)) - (f0 - a0)) * HOP / SR * 1000)
        # 타건: 피아노 트랙 전체의 시작 세기(주변 2초 중앙값 대비)
        w = flux[max(0, f0 - fr(2)):f0 + fr(2)]
        f["flux_rel"] = float(np.log((flux[max(0, f0 - 1):f0 + 3].max() + 1e-6) / (np.median(w) + 1e-6)))
        # 떨림(센트): 봉우리 뒤 0.5초, 기음(낮은 음은 2·3배음) 꼭짓점 주파수의 흔들림
        h = 1 if p >= 55 else 2 if p >= 43 else 3
        fc = float(librosa.midi_to_hz(p)) * h
        df = SR / 4096
        lo, hi = int(np.floor(fc * 0.97 / df)), int(np.ceil(fc * 1.03 / df)) + 1
        v0, v1 = a0 + pk, min(g_end, a0 + pk + fr(0.5))
        cents = []
        if hi + 1 < SL.shape[0] and v1 - v0 >= 6:
            blk = SL[lo - 1:hi + 1, v0:v1]
            top = blk.max(axis=0)
            for j in range(blk.shape[1]):
                if top[j] < top.max() * 0.18:  # -15dB
                    continue
                b = int(np.argmax(blk[1:-1, j])) + 1
                a, c, d_ = np.log(blk[b - 1:b + 2, j] + 1e-9)
                off = 0.5 * (a - d_) / (a - 2 * c + d_) if (a - 2 * c + d_) != 0 else 0.0
                cents.append(1200 * np.log2(((lo - 1 + b + off) * df) / fc))
        if len(cents) >= 6:
            x = np.arange(len(cents))
            resid = np.array(cents) - np.polyval(np.polyfit(x, cents, 1), x)
            f["vib_cents"] = float(np.std(resid))
        else:
            f["vib_cents"] = np.nan
        feats.append(f)
    return feats


def note_features(notes, piano_path: Path, mix_path: Path, other_paths: list[Path]) -> list[dict]:
    mix = load(mix_path)
    piano = load(piano_path, len(mix))
    k = lag(mix, piano)
    piano = shift(piano, k)
    others = [shift(load(o, len(mix)), k) for o in other_paths]
    ctx = context_features(notes)
    aud = audio_features(notes, piano, mix, others)
    return [{**a, **b, "lag_ms": k / SR * 1000} for a, b in zip(ctx, aud)]
