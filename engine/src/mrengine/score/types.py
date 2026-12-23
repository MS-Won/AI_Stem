from __future__ import annotations

from typing import NamedTuple


class Note(NamedTuple):
    start: float  # 초
    end: float
    pitch: int  # MIDI 음 높이
    velocity: int
