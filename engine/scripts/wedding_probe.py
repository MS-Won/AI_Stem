"""축가 아이디어 실현 가능성 짧은 확인 (연구소 2026-12-14, CPU만, 몇 분 이내).

1) 곡 구조: 원곡 믹스에서 박자 + 크로마 반복 행렬로 구간 경계 후보를 뽑는다(librosa).
2) 음역: 분리된 보컬(stems_cache 재사용)에서 pyin으로 최저·최고 음(5·95 백분위)을 잰다.
엔진 코드(engine/src)는 건드리지 않는다.

사용: python scripts/wedding_probe.py struct <mp3> [k]
      python scripts/wedding_probe.py range <vocals.npy> [start_s] [dur_s]
"""
from __future__ import annotations

import sys
import time

import librosa
import numpy as np
import scipy.cluster.hierarchy  # noqa: F401  (librosa.segment 내부)


def mmss(t: float) -> str:
    return f"{int(t // 60):02d}:{int(t % 60):02d}"


def structure(path: str, k: int = 8) -> None:
    t0 = time.time()
    y, sr = librosa.load(path, sr=22050, mono=True)
    tempo, beats = librosa.beat.beat_track(y=y, sr=sr, trim=False)
    chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
    feat = np.vstack([librosa.util.normalize(chroma, axis=0), mfcc / (np.abs(mfcc).max() + 1e-9)])
    sync = librosa.util.sync(feat, beats, aggregate=np.median)
    bounds = librosa.segment.agglomerative(sync, k)
    bt = librosa.frames_to_time(librosa.util.fix_frames(beats, x_max=chroma.shape[1]), sr=sr)
    times = [bt[min(b, len(bt) - 1)] for b in bounds]
    # 구간별 크로마 평균으로 '같은 부분' 묶기(1절·2절 반복 찾기)
    seg_feats = []
    edges = list(bounds) + [sync.shape[1]]
    for a, b in zip(edges[:-1], edges[1:]):
        seg_feats.append(sync[:12, a:max(b, a + 1)].mean(1))
    S = np.array(seg_feats)
    S = S / (np.linalg.norm(S, axis=1, keepdims=True) + 1e-9)
    sim = S @ S.T
    rms = librosa.feature.rms(y=y)[0]
    rt = librosa.times_like(rms, sr=sr)
    tempo_v = float(np.atleast_1d(tempo)[0])
    print(f"길이 {mmss(len(y)/sr)}, 템포 {tempo_v:.1f} BPM, 박 {len(beats)}개, 계산 {time.time()-t0:.1f}s")
    for i, t in enumerate(times):
        end = times[i + 1] if i + 1 < len(times) else len(y) / sr
        m = (rt >= t) & (rt < end)
        loud = 20 * np.log10(rms[m].mean() + 1e-9)
        best = max((j for j in range(len(times)) if j != i), key=lambda j: sim[i, j])
        print(f"  구간{i}: {mmss(t)}~{mmss(end)}  음량 {loud:5.1f}dB  가장 닮은 구간{best}({sim[i,best]:.3f})")


def vocal_range(npy: str, start: float = 0.0, dur: float = 60.0) -> None:
    t0 = time.time()
    v = np.load(npy, mmap_mode="r")
    sr = 44100
    seg = np.asarray(v[:, int(start * sr):int((start + dur) * sr)]).mean(0)
    seg = librosa.resample(seg, orig_sr=sr, target_sr=16000)
    f0, voiced, prob = librosa.pyin(seg, fmin=65, fmax=1050, sr=16000, frame_length=1024)
    f = f0[voiced & (prob > 0.5)]
    midi = librosa.hz_to_midi(f)
    lo, med, hi = np.percentile(midi, [5, 50, 95])
    print(f"유성 프레임 {len(f)}/{len(f0)}, 계산 {time.time()-t0:.1f}s")
    print(f"  최저(5%) {librosa.midi_to_note(lo)}  중앙 {librosa.midi_to_note(med)}  최고(95%) {librosa.midi_to_note(hi)}")
    # 옥타브 오류 확인: 이웃 프레임과 11~13반음 튀는 비율
    d = np.abs(np.diff(midi))
    print(f"  옥타브 튐 비율 {(np.abs(d-12) < 1).mean()*100:.1f}%")


if __name__ == "__main__":
    if sys.argv[1] == "struct":
        structure(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 8)
    else:
        vocal_range(sys.argv[2], *(float(x) for x in sys.argv[3:5]))
