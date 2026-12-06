"""청음실 참고 MR 판별(listening/README.md '참고 MR').

파형 직접 비교는 업로드마다 다른 마스터링·음량 처리에 너무 민감하다(같은 녹음도 -6 dB에 그침).
그래서 두 단계로 본다.
1. 정렬: 원곡을 20초 조각으로 나눠, 조각마다 MR 안에서 '소리 시작(onset) 흐름'이 가장 닮은 위치를 찾는다.
   같은 녹음이면 조각들이 같은 어긋남(lag)에 몰리고 상관이 높다. 다시 연주한 MR은 lag가 흩어진다.
2. 닮음: 정렬된 위치에서 프레임마다 log-mel 모양(대역별 평균을 뺀 것)의 코사인 유사도.
   같은 녹음이면 보컬 없는 프레임(전주·간주)에서 0.9 이상이 나온다.

사용: python engine/scripts/mr_match.py listening/songs
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np

SR = 22050
HOP = 512
NFFT = 2048
NMEL = 64
FPS = SR / HOP
CHUNK_S = 20


def load(path: Path) -> np.ndarray:
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
        capture_output=True, check=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def mel_fb() -> np.ndarray:
    def hz2mel(f):
        return 2595 * np.log10(1 + f / 700)

    def mel2hz(m):
        return 700 * (10 ** (m / 2595) - 1)

    pts = mel2hz(np.linspace(hz2mel(30), hz2mel(SR / 2), NMEL + 2))
    bins = np.floor((NFFT + 1) * pts / SR).astype(int)
    fb = np.zeros((NMEL, NFFT // 2 + 1), dtype=np.float32)
    for i in range(NMEL):
        a, b, c = bins[i], bins[i + 1], bins[i + 2]
        if b > a:
            fb[i, a:b] = (np.arange(a, b) - a) / (b - a)
        if c > b:
            fb[i, b:c] = (c - np.arange(b, c)) / (c - b)
    return fb


FB = mel_fb()


def logmel(x: np.ndarray) -> np.ndarray:
    n = 1 + (len(x) - NFFT) // HOP
    idx = np.arange(NFFT)[None, :] + HOP * np.arange(n)[:, None]
    frames = x[idx] * np.hanning(NFFT).astype(np.float32)
    mag = np.abs(np.fft.rfft(frames, axis=1)) ** 2
    return np.log(mag @ FB.T + 1e-8).astype(np.float32)  # (frames, NMEL)


def onset(m: np.ndarray) -> np.ndarray:
    d = np.maximum(np.diff(m, axis=0), 0).sum(axis=1)
    d = d - d.mean()
    return d / (d.std() + 1e-9)


def ncc_best(chunk: np.ndarray, full: np.ndarray) -> tuple[int, float]:
    """chunk가 full의 어디와 가장 닮았나. (시작 위치, 정규화 상관)"""
    L = len(chunk)
    if len(full) < L:
        return 0, 0.0
    n = 1 << int(np.ceil(np.log2(len(full) + L)))
    c = np.fft.irfft(np.fft.rfft(full, n) * np.conj(np.fft.rfft(chunk, n)), n)[: len(full) - L + 1]
    cs = np.concatenate([[0.0], np.cumsum(full ** 2)])
    energy = np.sqrt(np.maximum(cs[L:] - cs[:-L], 1e-9))
    score = c / (energy * np.linalg.norm(chunk) + 1e-9)
    k = int(np.argmax(score))
    return k, float(score[k])


def global_lag(a: np.ndarray, b: np.ndarray) -> int:
    """곡 전체 onset 흐름 상호상관으로 찾은 어긋남(프레임). 양수: MR이 늦게 시작."""
    n = 1 << int(np.ceil(np.log2(len(a) + len(b))))
    c = np.fft.irfft(np.fft.rfft(b, n) * np.conj(np.fft.rfft(a, n)), n)
    k = int(np.argmax(c))
    return k if k < n // 2 else k - n


def chunk_scores_at(os_: np.ndarray, om: np.ndarray, lag: int) -> np.ndarray:
    """정해진 어긋남(±2프레임)에서 20초 조각마다의 정규화 상관."""
    L = int(CHUNK_S * FPS)
    out = []
    for s in range(0, len(os_) - L, L):
        best = 0.0
        for d in range(-2, 3):
            j = s + lag + d
            if j < 0 or j + L > len(om):
                continue
            x, y = os_[s : s + L], om[j : j + L]
            best = max(best, float(np.dot(x, y) / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-9)))
        out.append(best)
    return np.array(out)


def judge(song: Path, mr: Path) -> dict:
    ms, mm = logmel(load(song)), logmel(load(mr))
    os_, om = onset(ms), onset(mm)
    lag = global_lag(os_, om)
    sc = chunk_scores_at(os_, om, lag)
    ok = float(np.mean(sc > 0.5)) if len(sc) else 0.0
    i0, j0 = max(0, -lag), max(0, lag)
    n = min(len(ms) - i0, len(mm) - j0)
    sims = np.array([0.0])
    if n > 0:
        a = ms[i0 : i0 + n] - ms[i0 : i0 + n].mean(axis=0)
        b = mm[j0 : j0 + n] - mm[j0 : j0 + n].mean(axis=0)
        sims = (a * b).sum(1) / (np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1) + 1e-9)
    p95 = float(np.percentile(sims, 95))
    hi = float(np.mean(sims > 0.9))
    if ok >= 0.6 and p95 >= 0.9:
        verdict = "같은 녹음"
    elif ok >= 0.3:
        verdict = "애매(일부만 맞음: 편집·드리프트?)"
    else:
        verdict = "다른 녹음(참고만)"
    return {
        "lag_s": round(lag / FPS, 2), "chunks_ok": round(ok, 2), "chunk_med": round(float(np.median(sc)) if len(sc) else 0, 2),
        "sim_p95": round(p95, 2), "sim>0.9": round(hi, 2),
        "len": f"{len(ms) / FPS:.0f}s/{len(mm) / FPS:.0f}s", "verdict": verdict,
    }


def main(root: str) -> None:
    for mr in sorted(Path(root).rglob("mr_*.mp3")):
        song = mr.with_name(mr.name[3:])
        if not song.exists():
            print(f"{mr.name}: 원곡 없음", flush=True)
            continue
        r = judge(song, mr)
        print(f"{song.parent.name}/{song.name} | " + " ".join(f"{k}={v}" for k, v in r.items()), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
