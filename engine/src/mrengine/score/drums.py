"""우리 드럼 채보 모델(2026-12-26 연구, 12-27 운영으로 옮김; 가중치 models/score_drums_adt1.pt, CC BY 데이터로 학습). 흔한 CRNN 구조(합성곱 2단 + 양방향 GRU 3층 + 분류 5개)를 우리 코드로 구현.
입력: 22.05kHz 모노 → 멜 96칸 로그 크기(약 100fps, hop 220). 출력: 프레임마다 BD·SD·TT·HH·CY 타격 확률.
"""
from __future__ import annotations
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

SR = 22050
HOP = 220
NFFT = 2048
NMEL = 96
CLASSES = ["BD", "SD", "TT", "HH", "CY"]
FPS = SR / HOP


class Frontend(nn.Module):
    def __init__(self):
        super().__init__()
        import librosa
        fb = librosa.filters.mel(sr=SR, n_fft=NFFT, n_mels=NMEL, fmin=20, fmax=11025)
        self.register_buffer("fb", torch.tensor(fb, dtype=torch.float32))
        self.register_buffer("win", torch.hann_window(NFFT))

    def forward(self, y: torch.Tensor) -> torch.Tensor:  # (B, n) → (B, T, F)
        S = torch.stft(y.float(), NFFT, HOP, window=self.win, return_complex=True, center=True).abs()
        M = torch.matmul(self.fb, S)
        return torch.log1p(10 * M).transpose(1, 2)


class CRNN(nn.Module):
    def __init__(self, hidden: int = 64):
        super().__init__()
        self.front = Frontend()

        def block(i, o):
            return nn.Sequential(nn.Conv2d(i, o, 3, padding=1), nn.BatchNorm2d(o), nn.ReLU(),
                                 nn.Conv2d(o, o, 3, padding=1), nn.BatchNorm2d(o), nn.ReLU(),
                                 nn.MaxPool2d((1, 3)), nn.Dropout(0.1))
        self.cnn = nn.Sequential(block(1, 32), block(32, 64))
        self.gru = nn.GRU(64 * (NMEL // 9), hidden, num_layers=3, batch_first=True, bidirectional=True, dropout=0.1)
        self.out = nn.Linear(2 * hidden, len(CLASSES))

    def forward(self, y: torch.Tensor) -> torch.Tensor:  # (B, n) → logits (B, T, C)
        x = self.front(y)
        x = (x - 1.0) / 1.0
        h = self.cnn(x.unsqueeze(1))  # (B, 64, T, F/9)
        B, C, T, F = h.shape
        h = h.permute(0, 2, 1, 3).reshape(B, T, C * F)
        h, _ = self.gru(h)
        return self.out(h)


def pick_peaks(prob: np.ndarray, thr: list[float] | float = 0.4, wait: int = 3) -> dict[str, list[float]]:
    """프레임 확률 → 타격 시각. 앞뒤 2프레임 안 최댓값이고 문턱을 넘으면 타격, 같은 분류는 wait 프레임 안에 한 번."""
    thr = [thr] * len(CLASSES) if isinstance(thr, (int, float)) else thr
    out = {}
    for c, name in enumerate(CLASSES):
        p = prob[:, c]
        hits, last = [], -10 ** 9
        for t in range(len(p)):
            if p[t] < thr[c]:
                continue
            lo, hi = max(0, t - 2), min(len(p), t + 3)
            if p[t] < p[lo:hi].max() or t - last < wait:
                continue
            hits.append(t / FPS)
            last = t
        out[name] = hits
    return out


_cache: dict[str, tuple[CRNN, list[float]]] = {}


def load(ckpt: str | Path) -> tuple[CRNN, list[float]]:
    k = str(ckpt)
    if k not in _cache:
        st = torch.load(k, map_location="cpu", weights_only=True)
        m = CRNN()
        m.load_state_dict(st["model"])
        thr = st.get("thr") or [0.4] * len(CLASSES)
        _cache[k] = (m.eval().to("cuda" if torch.cuda.is_available() else "cpu"), thr)
    return _cache[k]


@torch.no_grad()
def probs(model: CRNN, y: np.ndarray) -> np.ndarray:
    dev = next(model.parameters()).device
    x = torch.tensor(y, dtype=torch.float32, device=dev).unsqueeze(0)
    return torch.sigmoid(model(x))[0].cpu().numpy()


def transcribe_file(path: str | Path, ckpt: str | Path | None) -> dict[str, list[float]]:
    import librosa
    m, thr = load(ckpt)
    y, _ = librosa.load(str(path), sr=SR, mono=True)
    return pick_peaks(probs(m, y), thr)


MODEL_PATH = Path(__file__).resolve().parents[3] / "models" / "score_drums_adt1.pt"


def load_drum_transcriber(path: str | Path = MODEL_PATH):
    """운영(Ladida Score): (오디오 (채널, 샘플), 샘플레이트) → 분류별 타격 시각(초). 모델은 한 번 불러와 계속 쓴다."""
    m, thr = load(path)

    def run(audio: np.ndarray, sr: int) -> dict[str, list[float]]:
        import librosa
        y = audio.mean(axis=0) if audio.ndim == 2 else audio
        y = librosa.resample(np.asarray(y, dtype=np.float32), orig_sr=sr, target_sr=SR)
        return pick_peaks(probs(m, y), thr)

    return run

