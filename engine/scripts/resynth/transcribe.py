"""재연주 실험 2단계: 악기 트랙 → 노트 목록 (연구소 2026-12-09, 연구 전용).

별도 venv(engine/out/venv_bp, basic-pitch 0.4.0 Apache-2.0 + onnxruntime)에서 돌린다. engine/.venv는 건드리지 않음.
    engine/out/venv_bp/Scripts/python scripts/resynth/transcribe.py s00 s09
출력: out/research/resynth/<sid>/notes_<inst>.json  [[start, end, midi, amp], ...]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[2]
OUT = ENGINE / "out" / "research" / "resynth"
# 악기별 음역(Hz)과 문턱. 현악은 콘트라베이스~바이올린, 피아노 전 음역, 기타 표준 음역.
INST = {
    "strings": dict(minimum_frequency=40.0, maximum_frequency=2100.0, minimum_note_length=120, onset_threshold=0.45, frame_threshold=0.3),
    "piano": dict(minimum_frequency=27.5, maximum_frequency=4200.0, minimum_note_length=60, onset_threshold=0.5, frame_threshold=0.3),
    "guitar": dict(minimum_frequency=80.0, maximum_frequency=1400.0, minimum_note_length=60, onset_threshold=0.5, frame_threshold=0.3),
}


def main():
    from basic_pitch import ICASSP_2022_MODEL_PATH
    from basic_pitch.inference import Model, predict
    model = Model(ICASSP_2022_MODEL_PATH)
    for sid in sys.argv[1:]:
        for inst, kw in INST.items():
            p = OUT / sid / f"{inst}.wav"
            _, _, ev = predict(str(p), model, melodia_trick=True, multiple_pitch_bends=False, **kw)
            notes = sorted([[round(float(s), 4), round(float(e), 4), int(m), round(float(a), 4)] for s, e, m, a, _ in ev])
            (OUT / sid / f"notes_{inst}.json").write_text(json.dumps(notes))
            print(sid, inst, len(notes), flush=True)


if __name__ == "__main__":
    main()
