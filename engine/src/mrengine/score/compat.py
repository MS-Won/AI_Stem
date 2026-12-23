"""torchaudio가 없는 가상환경에서 Transkun이 쓰는 함수 하나(functional.melscale_fbanks)만 채운다.

torchaudio(BSD-2) melscale_fbanks와 같은 계산(HTK·Slaney 멜 척도)을 다시 썼다. 진짜 torchaudio가 있으면 그걸 쓴다.
"""
from __future__ import annotations

import math
import sys
import types


def _hz_to_mel(freq: float, mel_scale: str = "htk") -> float:
    if mel_scale == "htk":
        return 2595.0 * math.log10(1.0 + freq / 700.0)
    f_sp = 200.0 / 3
    mels = freq / f_sp
    min_log_hz, logstep = 1000.0, math.log(6.4) / 27.0
    if freq >= min_log_hz:
        mels = min_log_hz / f_sp + math.log(freq / min_log_hz) / logstep
    return mels


def _mel_to_hz(mels, mel_scale: str = "htk"):
    import torch

    if mel_scale == "htk":
        return 700.0 * (10.0 ** (mels / 2595.0) - 1.0)
    f_sp = 200.0 / 3
    freqs = f_sp * mels
    min_log_hz, logstep = 1000.0, math.log(6.4) / 27.0
    min_log_mel = min_log_hz / f_sp
    log_t = mels >= min_log_mel
    freqs[log_t] = min_log_hz * torch.exp(logstep * (mels[log_t] - min_log_mel))
    return freqs


def melscale_fbanks(n_freqs, f_min, f_max, n_mels, sample_rate, norm=None, mel_scale="htk"):
    import torch

    all_freqs = torch.linspace(0, sample_rate // 2, n_freqs)
    m_pts = torch.linspace(_hz_to_mel(f_min, mel_scale), _hz_to_mel(f_max, mel_scale), n_mels + 2)
    f_pts = _mel_to_hz(m_pts, mel_scale)
    f_diff = f_pts[1:] - f_pts[:-1]
    slopes = f_pts.unsqueeze(0) - all_freqs.unsqueeze(1)
    down = (-1.0 * slopes[:, :-2]) / f_diff[:-1]
    up = slopes[:, 2:] / f_diff[1:]
    fb = torch.max(torch.zeros(1), torch.min(down, up))
    if norm == "slaney":
        fb *= (2.0 / (f_pts[2:n_mels + 2] - f_pts[:n_mels])).unsqueeze(0)
    return fb


def ensure_torchaudio() -> None:
    try:
        import torchaudio  # noqa: F401
        return
    except ImportError:
        pass
    mod = types.ModuleType("torchaudio")
    fn = types.ModuleType("torchaudio.functional")
    fn.melscale_fbanks = melscale_fbanks
    mod.functional = fn
    sys.modules["torchaudio"] = mod
    sys.modules["torchaudio.functional"] = fn
