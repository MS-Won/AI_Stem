"""악기 분리(Stem). 확정된 복구 MR을 드럼·베이스·그 밖으로 나눈다.

반목표 A1: 트랙은 복구 MR에서만 나온다(생성 모델 없음). 합 보정으로 드럼 + 베이스 + 그 밖 = 복구 MR을
정확히 맞춘다(모델의 other·vocals 출력과 모델 오차를 모두 '그 밖'이 흡수). 그래야 믹서에서 보컬만 껐을 때
복구 MR과 같게 들린다(설계서 반목표 1번).
"""
from __future__ import annotations

from pathlib import Path
from typing import Protocol

import numpy as np
import soundfile as sf

from mrengine.audio_io import SR, fit_length
from mrengine.separate import _STEM_RE, INPUT_HEADROOM, _match_channels

STEM_NAMES: tuple[str, ...] = ("drums", "bass", "other")

# Demucs v4 htdemucs(4트랙). audio-separator 0.48.0 model-checksums.json에 있는 이름.
# 모델을 바꿀 때는 이 상수만 고친다(가중치 라이선스는 engine/MODELS.md).
STEM_MODEL = "htdemucs.yaml"


class StemSplitter(Protocol):
    name: str

    def split(self, mix: np.ndarray) -> dict[str, np.ndarray]: ...


def split_restored(restored: np.ndarray, splitter: StemSplitter) -> dict[str, np.ndarray]:
    """복구 MR을 STEM_NAMES 세 트랙으로 나눈다. 채널·길이는 restored에 맞추고 other = restored - drums - bass."""
    raw = splitter.split(restored)
    missing = [k for k in ("drums", "bass") if k not in raw]
    if missing:
        raise RuntimeError(f"{splitter.name}: 스템이 없다 {missing}. 출력={sorted(raw)}")

    def fix(x: np.ndarray) -> np.ndarray:
        x = _match_channels(np.asarray(x, dtype=np.float32), restored.shape[0])
        return np.ascontiguousarray(fit_length(x, restored.shape[1]), dtype=np.float32)

    drums, bass = fix(raw["drums"]), fix(raw["bass"])
    other = (restored.astype(np.float32) - drums - bass).astype(np.float32)
    return {"drums": drums, "bass": bass, "other": other}


class DemucsSplitter:
    """audio-separator로 부르는 Demucs 4트랙 모델. 모델은 생성 시 한 번 로드해 재사용한다."""

    def __init__(self, model_filename: str, model_dir: Path, work_dir: Path, _sep=None):
        """`_sep`은 테스트용: 라이브러리 Separator 대신 쓸 객체(load_model 불필요)."""
        self.name = model_filename
        self.work_dir = Path(work_dir)
        self.work_dir.mkdir(parents=True, exist_ok=True)
        Path(model_dir).mkdir(parents=True, exist_ok=True)
        if _sep is not None:
            self._sep = _sep
            return
        from audio_separator.separator import Separator as _Separator

        self._sep = _Separator(
            model_file_dir=str(model_dir),
            output_dir=str(self.work_dir),
            output_format="WAV",
            normalization_threshold=1.0,  # 피크가 1을 넘을 때만 줄인다. 상대 크기를 건드리지 않기 위해
            sample_rate=SR,
        )
        self._sep.load_model(model_filename)

    def split(self, mix: np.ndarray) -> dict[str, np.ndarray]:
        # 경로 문제(한글·#)를 피하려 ASCII 임시 이름. 피크를 INPUT_HEADROOM 이하로 낮춰 넣고
        # 나온 스템에 같은 배율을 곱해 원래 크기로 돌린다(AudioSeparatorBackend와 같은 이유).
        inp = self.work_dir / "input.wav"
        peak = float(np.max(np.abs(mix))) if mix.size else 0.0
        p = max(1.0, peak / INPUT_HEADROOM)
        sf.write(str(inp), (mix / p).T, SR, subtype="FLOAT")
        try:
            outs = self._sep.separate(str(inp))
        finally:
            inp.unlink(missing_ok=True)

        stems: dict[str, np.ndarray] = {}
        for out in outs:
            path = Path(out)
            if not path.is_absolute():
                path = self.work_dir / path
            m = _STEM_RE.search(path.name)
            if m:
                data, _ = sf.read(str(path), dtype="float32", always_2d=True)
                stems[m.group(1).lower()] = data.T * np.float32(p)
            path.unlink(missing_ok=True)
        return stems
