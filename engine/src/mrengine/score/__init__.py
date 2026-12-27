"""Ladida Score 1차: Sound 결과의 피아노를 악보(AI 초안)로. 설계 docs/superpowers/specs/2026-12-23-score-piano-mvp-design.md

make_piano_score(Sound 결과 폴더) → 폴더/score/score_piano.{mid,musicxml,pdf,mp3}, score_piano-N.png
make_drum_score(같은 폴더) → 폴더/score/score_drums.{mid,musicxml,pdf,mp3}, score_drums-N.png (12-27 대표 "추가하자")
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
DRUM_NAME = "score_drums"
MIN_NOTES = 40  # 이보다 적으면 피아노가 거의 없는 곡으로 보고 만들지 않는다
MIN_HITS = 64  # 이보다 적으면 드럼이 거의 없는 곡(카레 같은 합창곡도 수백 개라 넉넉히 낮게)
BEAT_SR = 22050

RenderFn = Callable[[Path, Path, str], dict]

__all__ = ["Note", "make_piano_score", "make_drum_score", "SCORE_DIR", "NAME", "DRUM_NAME"]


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
    from mrengine.score.notation import build_score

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

    tempo, grid, idx0, dur = _song_grid(out_dir)
    score, info = build_score(notes, grid, idx0, tempo, dur=dur)
    dest = out_dir / SCORE_DIR
    dest.mkdir(parents=True, exist_ok=True)
    write_midi(notes, dest / f"{NAME}.mid")
    xml = dest / f"{NAME}.musicxml"
    score.write("musicxml", fp=str(xml))
    files = render(xml, dest, NAME)
    return {"score": {**info, "notes": len(notes), "pages": len(files["pages"])}}


def _song_grid(out_dir: Path) -> tuple[float, np.ndarray, int, float]:
    """박은 복구 MR(곡 전체)에서 찾는다. (빠르기, 박 격자, 첫 박 번호, 곡 길이 초)."""
    import librosa

    from mrengine.score.notation import beat_grid

    y, _ = librosa.load(str(Path(out_dir) / "mr_restored.wav"), sr=BEAT_SR, mono=True)
    tempo, grid, idx0 = beat_grid(y, BEAT_SR)
    return tempo, grid, idx0, len(y) / BEAT_SR


def write_drum_midi(hits: dict[str, list[float]], path: Path) -> None:
    import pretty_midi

    from mrengine.score.drum_notation import GM

    pm = pretty_midi.PrettyMIDI()
    inst = pretty_midi.Instrument(program=0, is_drum=True, name="Drums")
    inst.notes = [pretty_midi.Note(velocity=96, pitch=GM[c], start=t, end=t + 0.1)
                  for c, ts in hits.items() if c in GM for t in sorted(ts)]
    pm.instruments.append(inst)
    pm.write(str(path))


def make_drum_score(out_dir: Path, transcribe: Callable[[np.ndarray, int], dict[str, list[float]]], render: RenderFn,
                    min_hits: int = MIN_HITS) -> dict:
    """{"score_drums": {...}} 또는 {"score_drums_skipped": 이유}. transcribe(오디오, 샘플레이트) → 분류별 타격 시각(초)."""
    from mrengine.score.drum_notation import build_drum_score, write_drum_xml

    out_dir = Path(out_dir)
    if not (out_dir / "drums.mp3").exists():
        return {"score_drums_skipped": "no_drum_stem"}
    hits = transcribe(load_audio(out_dir / "drums.mp3"), SR)
    if sum(len(v) for v in hits.values()) < min_hits:
        return {"score_drums_skipped": "no_drums"}
    tempo, grid, idx0, dur = _song_grid(out_dir)
    score, info = build_drum_score(hits, grid, idx0, tempo, dur=dur)
    dest = out_dir / SCORE_DIR
    dest.mkdir(parents=True, exist_ok=True)
    write_drum_midi(hits, dest / f"{DRUM_NAME}.mid")
    xml = write_drum_xml(score, dest / f"{DRUM_NAME}.musicxml")
    files = render(xml, dest, DRUM_NAME)
    return {"score_drums": {**info, "tempo": int(round(tempo)), "pages": len(files["pages"])}}

