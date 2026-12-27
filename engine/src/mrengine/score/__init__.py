"""Ladida Score 1차: Sound 결과의 피아노를 악보(AI 초안)로. 설계 docs/superpowers/specs/2026-12-23-score-piano-mvp-design.md

make_piano_score(Sound 결과 폴더) → 폴더/score/score_piano.{mid,musicxml,pdf,mp3}, score_piano-N.png
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable

import numpy as np

from mrengine.audio_io import SR, load_audio
from mrengine.score.merge import gate_db, merge_notes
from mrengine.score.types import Note

SCORE_DIR = "score"
NAME = "score_piano"
MIN_NOTES = 40  # 이보다 적으면 피아노가 거의 없는 곡으로 보고 만들지 않는다
BEAT_SR = 22050

RenderFn = Callable[[Path, Path, str], dict]

__all__ = ["Note", "make_piano_score", "SCORE_DIR", "NAME"]


def _mono(x: np.ndarray) -> np.ndarray:
    return x.mean(axis=0) if x.ndim == 2 else x


def write_midi(notes: list[Note], path: Path) -> None:
    import pretty_midi

    pm = pretty_midi.PrettyMIDI()
    inst = pretty_midi.Instrument(program=0, name="Piano")
    inst.notes = [pretty_midi.Note(velocity=max(1, min(127, x.velocity)), pitch=x.pitch, start=x.start,
                                   end=max(x.end, x.start + 0.01)) for x in sorted(notes)]
    pm.instruments.append(inst)
    pm.write(str(path))


def make_piano_score(out_dir: Path, transcribe: Callable[[np.ndarray], list[Note]], render: RenderFn,
                     min_notes: int = MIN_NOTES) -> dict:
    """작업 기록(report)에 더할 값을 돌려준다: {"score": {...}} 또는 {"score_skipped": 이유}."""
    from mrengine.score.notation import beat_grid, build_score

    out_dir = Path(out_dir)
    if not (out_dir / "piano.mp3").exists() or not (out_dir / "other.mp3").exists():
        return {"score_skipped": "no_piano_stem"}
    piano = load_audio(out_dir / "piano.mp3")
    other = load_audio(out_dir / "other.mp3")
    m = min(piano.shape[1], other.shape[1])
    piano, po = piano[:, :m], piano[:, :m] + other[:, :m]
    sep_notes = transcribe(piano)
    po_notes = transcribe(po)
    notes = merge_notes(sep_notes, po_notes, gate_db(_mono(piano), _mono(po), SR))
    if len(notes) < min_notes:
        return {"score_skipped": "no_piano"}

    import librosa

    y, _ = librosa.load(str(out_dir / "mr_restored.wav"), sr=BEAT_SR, mono=True)
    tempo, grid, idx0 = beat_grid(y, BEAT_SR)
    score, info = build_score(notes, grid, idx0, tempo, dur=len(y) / BEAT_SR)
    dest = out_dir / SCORE_DIR
    dest.mkdir(parents=True, exist_ok=True)
    write_midi(notes, dest / f"{NAME}.mid")
    xml = dest / f"{NAME}.musicxml"
    score.write("musicxml", fp=str(xml))
    files = render(xml, dest, NAME)
    return {"score": {**info, "notes": len(notes), "pages": len(files["pages"])}}
