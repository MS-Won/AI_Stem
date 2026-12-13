"""박수·환호(관객 소리) 제거. 완성된 MR 뒤에 붙인다 (대표 지시 2026-12-13).

연구(docs/company/research/2026-12-13-crowd-removal.md): Mel-Roformer Crowd(aufr33·viperx)는 곡 앞뒤 박수를
크게 줄이고 노래는 거의 건드리지 않는다. MDX Crowd는 합창까지 깎아 쓰지 않는다.
MR 뒤에 붙이는 이유: 보컬 분리·복구는 그대로 두고, 반주 쪽에 남은 관객 소리만 걷어 낸다.
"""
from __future__ import annotations

from pathlib import Path
from typing import Protocol

import numpy as np
import soundfile as sf

from mrengine.audio_io import SR
from mrengine.separate import INPUT_HEADROOM, _STEM_RE, normalize_stems
from mrengine.spectral import istft, stft

CROWD_MODEL = "mel_band_roformer_crowd_aufr33_viperx_sdr_8.7144.ckpt"
EPS = 1e-9


class CrowdRemover(Protocol):
    name: str

    def separate_crowd(self, audio: np.ndarray) -> np.ndarray:
        """관객 소리를 뺀 신호. 모양은 입력과 같다."""
        ...


def remove_crowd(audio: np.ndarray, remover: CrowdRemover) -> tuple[np.ndarray, float]:
    """관객 소리를 뺀 신호와 지운 몫(dB, 입력 대비)을 돌려준다.

    모델 출력이 어느 칸에서든 입력보다 커지지 않게 크기를 묶는다(A1: MR ≤ 원곡 믹스).
    """
    y = remover.separate_crowd(audio)
    X, Y = stft(audio), stft(y)
    Y *= np.minimum(1.0, np.abs(X) / (np.abs(Y) + EPS)).astype(np.float32)
    out = istft(Y, audio.shape[1]).astype(np.float32)
    e_in = float(np.mean(np.square(audio, dtype=np.float64)))
    e_rm = float(np.mean(np.square(audio - out, dtype=np.float64)))
    removed_db = 10 * np.log10((e_rm + 1e-20) / (e_in + 1e-20)) if e_in > 0 else 0.0
    return out, float(removed_db)


class AudioSeparatorCrowd:
    """audio-separator 관객 모델 하나. 모델은 생성 시 한 번 로드해 재사용한다."""

    def __init__(self, model_filename: str, model_dir: Path, work_dir: Path, _sep=None):
        self.name = model_filename
        self.work_dir = Path(work_dir)
        self.work_dir.mkdir(parents=True, exist_ok=True)
        if _sep is not None:
            self._sep = _sep
            return
        from audio_separator.separator import Separator as _Separator

        Path(model_dir).mkdir(parents=True, exist_ok=True)
        self._sep = _Separator(model_file_dir=str(model_dir), output_dir=str(self.work_dir), output_format="WAV",
                               normalization_threshold=1.0, sample_rate=SR)
        self._sep.load_model(model_filename)

    def separate_crowd(self, audio: np.ndarray) -> np.ndarray:
        inp = self.work_dir / "input.wav"
        peak = float(np.max(np.abs(audio))) if audio.size else 0.0
        p = max(1.0, peak / INPUT_HEADROOM)  # 라이브러리의 피크 1 정규화를 피한다(separate.py와 같은 이유)
        sf.write(str(inp), (audio / p).T, SR, subtype="FLOAT")
        try:
            outs = self._sep.separate(str(inp))
        finally:
            inp.unlink(missing_ok=True)
        other = None
        for o in outs:
            path = Path(o) if Path(o).is_absolute() else self.work_dir / o
            m = _STEM_RE.search(path.name)
            if m and m.group(1).lower() in ("other", "no crowd") and other is None:
                other, _ = sf.read(str(path), dtype="float32", always_2d=True)
            path.unlink(missing_ok=True)
        if other is None:
            raise RuntimeError(f"{self.name}: 관객 없음 스템이 없다")
        return normalize_stems(other.T * p, other.T * p, like=audio).vocals
