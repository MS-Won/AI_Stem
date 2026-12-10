"""동호회 합창 세트(대표 녹음, 상업·학습 사용 확인 12-10) 점검: 길이·정렬·mix ≈ mr + voice 인지.

    cd engine && .venv/Scripts/python scripts/choirset/check.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from mrengine.audio_io import load_audio  # noqa: E402

ROOT = Path(__file__).resolve().parents[2] / "out" / "data" / "train_in" / "합창곡"


def kind(p: Path) -> str:
    s = p.stem.replace(" ", "").lower()
    if s.endswith("mr제거") or s.endswith("mr컷"):
        return "voice"
    if s.endswith("mr"):
        return "mr"
    return "mix"


def songs():
    for d in sorted(ROOT.iterdir()):
        fs = {kind(f): f for f in d.glob("*.mp3")}
        if set(fs) == {"mix", "mr", "voice"}:
            yield d.name, fs


def db(x):
    return 10 * np.log10(np.mean(x ** 2) + 1e-12)


def best_lag(a, b, max_lag=44100):
    """b를 몇 샘플 밀어야 a와 맞는지(모노, 앞 60초, FFT 상관)."""
    n = min(len(a), len(b), 60 * 44100)
    a, b = a[:n], b[:n]
    m = 1 << int(np.ceil(np.log2(2 * n)))
    c = np.fft.irfft(np.fft.rfft(a, m) * np.conj(np.fft.rfft(b, m)), m)
    c = np.concatenate([c[-max_lag:], c[: max_lag + 1]])
    return int(np.argmax(c) - max_lag)


if __name__ == "__main__":
    for name, fs in songs():
        x = {k: load_audio(str(p)) for k, p in fs.items()}
        lens = {k: v.shape[-1] / 44100 for k, v in x.items()}
        mono = {k: v.mean(0) for k, v in x.items()}
        lag_mr = best_lag(mono["mix"], mono["mr"])
        lag_v = best_lag(mono["mix"], mono["voice"])
        n = min(v.shape[-1] for v in x.values())
        res = x["mix"][..., :n] - x["mr"][..., :n] - x["voice"][..., :n]
        print(f"{name}: 길이 {', '.join(f'{k} {v:.1f}s' for k, v in lens.items())} | 지연 mr {lag_mr} voice {lag_v} | "
              f"mix {db(x['mix']):.1f} mr {db(x['mr']):.1f} voice {db(x['voice']):.1f} | mix-(mr+voice) {db(res) - db(x['mix'][..., :n]):.1f}dB")
