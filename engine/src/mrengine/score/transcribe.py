"""Transkun(MIT, 피아노 전용 채보 모델)을 불러 (채널, 샘플) 오디오를 음 목록으로 바꾼다.

워커 가상환경에는 transkun을 --no-deps로 설치한다(torchaudio 의존성이 CUDA torch를 바꿀 수 있어서).
Transkun이 torchaudio에서 쓰는 것은 functional.melscale_fbanks 하나라 compat 모듈로 채운다.
"""
from __future__ import annotations

from importlib import resources
from typing import Callable

import numpy as np

from mrengine.audio_io import SR
from mrengine.score.compat import ensure_torchaudio
from mrengine.score.types import Note

TranscribeFn = Callable[[np.ndarray], list[Note]]


def load_transkun(device: str = "cuda") -> TranscribeFn:
    ensure_torchaudio()
    import moduleconf
    import soxr
    import torch

    base = resources.files("transkun") / "pretrained"
    conf = moduleconf.parseFromFile(str(base / "2.0.conf"))
    model = conf["Model"].module.TransKun(conf=conf["Model"].config).to(device)
    ck = torch.load(str(base / "2.0.pt"), map_location=device)
    model.load_state_dict(ck.get("best_state_dict", ck.get("state_dict")), strict=False)
    model.eval()

    def run(audio: np.ndarray) -> list[Note]:
        x = np.ascontiguousarray(np.asarray(audio, dtype=np.float32).T)  # (샘플, 채널)
        if model.fs != SR:
            x = soxr.resample(x, SR, model.fs)
        with torch.no_grad():
            notes = model.transcribe(torch.from_numpy(np.ascontiguousarray(x)).to(device), discardSecondHalf=False)
        return [Note(float(m.start), float(m.end), int(m.pitch), int(m.velocity)) for m in notes if m.pitch > 0]

    return run
