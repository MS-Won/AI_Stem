"""2일째 갈래: B1(악기별 재구성) 저역 볼륨 손실 되살리기 (연구소 2026-12-07).

B1 = 4-stem(htdemucs) drums + bass + (other 위 Kim 반주). 저역(120~250Hz 중심, 교차 100~320Hz)만 B1에서 가져오고
위는 기준 MR(지금 엔진 등)을 쓴다. B1 저역은 출렁임이 적지만 평균이 1dB쯤 작다. 그래서
  g(t) = sqrt( 평활(P_ref) / 평활(P_B1) ), 평활 = win_s 초 이동평균, 1 ~ max_db 로 제한
을 저역에 곱한 뒤 칸마다 |MR| <= |원곡| 으로 자른다(A1). P_ref = 기준 MR의 같은 대역 에너지.
긴 창으로 평균 수준만 맞추므로 B1의 '덜 출렁임'은 남기고 볼륨만 되살린다.
"""
from __future__ import annotations

import numpy as np
from scipy.ndimage import uniform_filter1d

from mrengine.audio_io import SR
from mrengine.spectral import HOP, istft, stft
from separation_bench import clamp_mix, xfade
from separation_cut import FREQS


def band_energy(S, lo=100, hi=320):
    f = (FREQS >= lo) & (FREQS < hi)
    return (np.abs(S[:, f]) ** 2).sum(axis=(0, 1))


def lo_gain(S_b1, S_ref, win_s=3.0, max_db=6.0, static=False):
    pb, pr = band_energy(S_b1), band_energy(S_ref)
    if static:
        g = np.full_like(pb, np.sqrt(pr.sum() / max(pb.sum(), 1e-20)))
    else:
        w = max(1, int(round(win_s * SR / HOP)))
        g = np.sqrt(uniform_filter1d(pr, w) / np.maximum(uniform_filter1d(pb, w), 1e-20))
    return np.clip(g, 1.0, 10 ** (max_db / 20)).astype(np.float32)


def build(mix, b1, ref, mode="none", win_s=3.0, max_db=6.0):
    """mix, b1, ref: (ch, n) 파형 -> 저역은 B1(+보정), 위는 ref, A1 투영. 채널마다 STFT(메모리)."""
    n = mix.shape[1]
    Sm, Sb, Sr = stft(mix), stft(b1[:, :n]), stft(ref[:, :n])
    w = xfade(180, 320)
    if mode != "none":
        g = lo_gain(Sb, Sr, win_s, max_db, static=(mode == "static"))
        Sb = Sb * g[None, None, :]
    S = w * Sb + (1 - w) * Sr
    return istft(clamp_mix(S, Sm), n)
