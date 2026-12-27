"""Ladida Score 1차(피아노 악보): 합치기·박·악보 만들기·그리기 연결. 채보 모델(GPU)은 가짜로 바꿔 끼운다."""
from pathlib import Path

import numpy as np
import pytest

from mrengine.audio_io import SR, write_mp3, write_wav
from mrengine.score import Note, make_drum_score, make_piano_score
from mrengine.score.merge import gate_db, merge_notes
from mrengine.score.notation import build_score, halve_fast_beats, quantize, split_hands
from mrengine.score.render import render_musescore


def n(start, pitch, dur=0.4):
    return Note(start, start + dur, pitch, 80)


# --- 합치기(D) ---

def test_merge_keeps_po_note_confirmed_by_separated_piano():
    sep = [n(1.00, 60)]
    po = [n(1.03, 60), n(2.0, 72)]  # 72는 분리 피아노에 없음
    gate = np.zeros(100)  # 분리 피아노가 (피아노+그 밖)과 비슷한 크기 → 확인된 음만
    assert merge_notes(sep, po, gate) == [po[0]]


def test_merge_trusts_po_where_separator_lost_the_piano():
    po = [n(1.0, 60), n(5.0, 64)]
    gate = np.zeros(100)
    gate[45:55] = -20.0  # 4.5~5.5초: 분리 피아노가 20dB 작음(분리기가 피아노를 놓친 구간)
    assert merge_notes([], po, gate) == [po[1]]


def test_merge_rejects_same_pitch_too_far_apart():
    assert merge_notes([n(1.0, 60)], [n(1.2, 60)], np.zeros(100)) == []


def test_gate_db_is_negative_when_piano_is_quiet():
    rng = np.random.default_rng(0)
    po = rng.standard_normal(SR * 4).astype(np.float32) * 0.3
    g = gate_db(po * 0.01, po, SR)  # 분리 피아노가 40dB 작음
    assert np.all(g < -35)
    assert np.allclose(gate_db(po, po, SR), 0.0, atol=1e-3)


# --- 박 ---

def test_halve_fast_beats_takes_every_other_beat_on_stronger_side():
    beats = np.arange(0, 20, 60 / 160)  # 160 BPM으로 읽힘
    strength = np.tile([0.2, 1.0], len(beats))[: len(beats)]  # 홀수 박이 센 박
    out = halve_fast_beats(beats, strength)
    assert np.allclose(np.diff(out), 2 * 60 / 160)
    assert out[0] == pytest.approx(beats[1])


def test_halve_fast_beats_leaves_slow_songs_alone():
    beats = np.arange(0, 20, 60 / 80)
    assert np.array_equal(halve_fast_beats(beats, np.ones(len(beats))), beats)


# --- 악보 ---

def grid_at(bpm, count=200):
    return np.arange(count) * 60 / bpm


def test_quantize_snaps_onsets_to_sixteenths_and_groups_chords():
    grid = grid_at(60)  # 1박 = 1초
    ev = quantize([n(1.02, 60, 0.98), n(0.99, 64, 1.0), n(2.26, 67, 0.5)], grid, 0)
    assert [e[0] for e in ev] == [1.0, 2.25]
    assert ev[0][2] == [60, 64]


def test_build_score_writes_two_staff_piano_musicxml(tmp_path):
    grid = grid_at(90)
    notes = [n(i * 60 / 90, 48 + (i % 2) * 24, 0.3) for i in range(32)]
    score, info = build_score(notes, grid, 0, 90.0)
    xml = tmp_path / "s.musicxml"
    score.write("musicxml", fp=str(xml))
    text = xml.read_text(encoding="utf-8")
    assert text.count("<part ") == 1  # 피아노 한 대, 두 단
    assert "<staves>2</staves>" in text
    assert "<beats>4</beats>" in text
    assert info["tempo"] == 90
    assert info["key"]



def _names(score):
    return {p.name for p in score.recurse().getElementsByClass(["Note", "Chord"]) for p in getattr(p, "pitches", [])}


def test_minor_key_spells_leading_tone_as_sharp():
    """c#단조의 이끔음은 B♯(제자리 C가 아님). 딸림화음 G♯-B♯-D♯가 악보에 그대로 읽혀야 한다."""
    grid = grid_at(90)
    notes = []
    t = 0.0
    for _ in range(8):
        for ps in ((49, 61, 64, 68), (56, 60, 63, 68)):  # i: C#-E-G#, V: G#-B#-D#
            notes += [n(t, x, 0.6) for x in ps]
            t += 60 / 90 * 2
    notes += [n(t + i * 0.33, x, 0.3) for i, x in enumerate((73, 75, 76, 78, 80, 81, 84, 85))]  # 화성단음계 선율
    score, info = build_score(notes, grid, 0, 90.0)
    assert info["key"] == "c# minor"
    names = _names(score)
    assert "B#" in names and "C" not in names


def test_flat_key_spells_with_flats():
    grid = grid_at(90)
    notes = []
    t = 0.0
    for _ in range(8):
        for ps in ((41, 53, 57, 60), (48, 52, 55, 58), (41, 53, 57, 60), (46, 53, 58, 62)):  # F, C7, F, Bb
            notes += [n(t, x, 0.6) for x in ps]
            t += 60 / 90 * 2
    score, info = build_score(notes, grid, 0, 90.0)
    assert info["key"] == "F major"
    names = _names(score)
    assert "B-" in names and "A#" not in names



def _spans(hand):
    by = {}
    for x in hand:
        by.setdefault(round(x.start, 3), []).append(x.pitch)
    return [max(v) - min(v) for v in by.values()]


def test_split_hands_keeps_each_hand_within_reach():
    """가운데 도(60)로만 자르면 왼손에 E2~G3(15반음)이 몰린다. 한 손이 닿는 폭으로 나눠야 한다."""
    notes = [n(i * 0.8, x) for i in range(8) for x in (40, 47, 52, 55, 62, 67)]
    rh, lh = split_hands(notes)
    assert len(rh) + len(lh) == len(notes)
    assert max(_spans(lh)) <= 12 and max(_spans(rh)) <= 12


def test_split_hands_keeps_melody_dipping_below_middle_c_in_right_hand():
    notes = []
    for i in range(4):
        t = i * 2.0
        notes += [n(t, 36), n(t, 43), n(t, 64), n(t + 0.5, 62), n(t + 1.0, 59), n(t + 1.5, 57)]
    rh, lh = split_hands(notes)
    assert {x.pitch for x in rh} == {64, 62, 59, 57}
    assert {x.pitch for x in lh} == {36, 43}


def test_split_hands_simple_two_hands():
    notes = [n(i * 0.5, 48 + (i % 2) * 24) for i in range(16)]
    rh, lh = split_hands(notes)
    assert {x.pitch for x in rh} == {72} and {x.pitch for x in lh} == {48}


# --- MuseScore로 그리기 ---

def test_render_musescore_runs_cli_and_caps_pages(tmp_path):
    xml = tmp_path / "score_piano.musicxml"
    xml.write_text("<x/>", encoding="utf-8")
    calls = []

    def fake_run(cmd, **kw):
        calls.append(cmd)
        out = Path(cmd[cmd.index("-o") + 1])
        if out.suffix == ".png":
            for i in range(1, 16):  # MuseScore는 쪽마다 name-N.png를 쓴다
                (out.parent / f"{out.stem}-{i}.png").write_bytes(b"p")
        else:
            out.write_bytes(b"x")

    got = render_musescore(xml, tmp_path, "score_piano", Path("mscore.exe"), run=fake_run, max_pages=12)
    assert got["pdf"].name == "score_piano.pdf" and got["mp3"].name == "score_piano.mp3"
    assert [p.name for p in got["pages"]] == [f"score_piano-{i}.png" for i in range(1, 13)]
    assert not (tmp_path / "score_piano-13.png").exists()  # 넘치는 쪽은 지운다
    assert all(c[0] == "mscore.exe" for c in calls)


def test_render_musescore_without_pdf_raises(tmp_path):
    xml = tmp_path / "score_piano.musicxml"
    xml.write_text("<x/>", encoding="utf-8")
    with pytest.raises(RuntimeError):
        render_musescore(xml, tmp_path, "score_piano", Path("m.exe"), run=lambda cmd, **kw: None)


# --- 연결 ---

def sound_out(tmp_path, seconds=12.0):
    out = tmp_path / "out"
    out.mkdir()
    t = np.arange(int(SR * seconds)) / SR
    clicks = (np.sin(2 * np.pi * 880 * t) * (np.mod(t, 0.75) < 0.03)).astype(np.float32)[None, :]  # 80 BPM
    write_wav(out / "mr_restored.wav", clicks)
    write_mp3(out / "piano.mp3", clicks * 0.5)
    write_mp3(out / "other.mp3", clicks * 0.5)
    return out


def fake_render(xml, dest, name):
    pdf = dest / f"{name}.pdf"
    pdf.write_bytes(b"%PDF")
    page = dest / f"{name}-1.png"
    page.write_bytes(b"p")
    return {"pdf": pdf, "mp3": None, "pages": [page]}


def test_make_piano_score_writes_files_and_reports(tmp_path):
    out = sound_out(tmp_path)
    notes = [n(0.75 * i, 55 + (i % 8), 0.5) for i in range(14)] * 4  # 56음
    seen = []

    def transcribe(audio):
        seen.append(audio.shape)
        return notes

    report = make_piano_score(out, transcribe, fake_render)
    assert len(seen) == 2  # 분리 피아노, (피아노+그 밖)
    assert report["score"]["notes"] > 0 and report["score"]["pages"] == 1
    names = {p.name for p in (out / "score").iterdir()}
    assert {"score_piano.mid", "score_piano.musicxml", "score_piano.pdf", "score_piano-1.png"} <= names


def test_make_piano_score_skips_when_few_notes(tmp_path):
    out = sound_out(tmp_path)
    report = make_piano_score(out, lambda audio: [n(1.0, 60)], fake_render)
    assert report == {"score_skipped": "no_piano"}
    assert not (out / "score").exists()


def test_make_piano_score_skips_without_piano_stem(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    assert make_piano_score(out, lambda a: [], fake_render) == {"score_skipped": "no_piano_stem"}


def test_build_score_puts_chord_symbols_above_right_hand(tmp_path):
    grid = grid_at(90)
    notes, t = [], 0.0
    for _ in range(4):
        for ps in ((48, 60, 64, 67), (45, 57, 60, 64), (41, 53, 57, 60), (43, 55, 59, 62)):  # C Am F G
            notes += [n(t, x, 60 / 90 * 4 - 0.05) for x in ps]
            t += 60 / 90 * 4
    score, info = build_score(notes, grid, 0, 90.0)
    xml = tmp_path / "s.musicxml"
    score.write("musicxml", fp=str(xml))
    text = xml.read_text(encoding="utf-8")
    assert text.count("<harmony") >= 4
    assert info["chords"] >= 4
    import music21 as m21
    figs = [cs.figure for cs in score.recurse().getElementsByClass(m21.harmony.ChordSymbol)][:4]
    assert figs == ["C", "Am", "F", "G"]


# --- 곡 처음·끝 맞추기 (12-27 대표: 악기가 늦게 들어오면 악보도 곡 처음부터, 빈 마디는 여러 마디 쉼표로) ---

def test_song_frame_counts_whole_empty_bars_before_first_note_and_after_last():
    from mrengine.score.notation import song_frame
    # 첫 음 32박(9번째 마디), 곡 처음 0박, 마지막 음 끝 47.5박, 곡 끝 60박
    assert song_frame(32.0, 47.5, 0.0, 60.0) == (0.0, 8, 60.0, 3)
    # 곡 처음이 첫 음 마디 안이면 쉼표 마디 없음, 첫 음이 0보다 앞이면 마디째 민다
    assert song_frame(-0.1, 15.0, -1.2, None) == (4.0, 0, 20.0, 0)
    # 첫 박 격자보다 앞(음수)에서 들어와도 곡 처음부터 센다
    assert song_frame(-8.0, 4.0, -40.0, None) == (40.0, 8, 44.0, 0)


def test_build_score_starts_at_song_start_with_multimeasure_rest(tmp_path):
    import music21 as m21
    grid = grid_at(60)  # 1박 = 1초
    notes = [n(32 + i, 48 + (i % 2) * 24, 0.5) for i in range(16)]  # 32초(8마디) 뒤에 피아노가 들어온다
    score, info = build_score(notes, grid, 0, 60.0, dur=60.0)
    assert info["rest_bars_start"] == 8 and info["rest_bars_end"] == 3
    for part in score.parts:
        ms = list(part.getElementsByClass(m21.stream.Measure))
        assert len(ms) == 15  # 곡 길이 60박 = 15마디
        assert not any(m.notes for m in ms[:8]) and ms[8].notes
    xml = tmp_path / "s.musicxml"
    score.write("musicxml", fp=str(xml))
    text = xml.read_text(encoding="utf-8")
    assert ">8</multiple-rest>" in text and ">3</multiple-rest>" in text


def test_build_score_without_song_length_keeps_old_layout():
    grid = grid_at(60)
    notes = [n(i, 48 + (i % 2) * 24, 0.5) for i in range(16)]
    score, info = build_score(notes, grid, 0, 60.0)
    assert info["rest_bars_start"] == 0 and info["rest_bars_end"] == 0


def test_make_piano_score_passes_song_length(tmp_path):
    out = sound_out(tmp_path, seconds=30.0)  # 80 BPM 클릭, 30초 = 40박 = 10마디
    late = [n(15.0 + 0.75 * i, 55 + (i % 8), 0.5) for i in range(14)] * 4  # 15초(20박, 5마디)부터
    report = make_piano_score(out, lambda audio: late, fake_render)
    assert report["score"]["rest_bars_start"] >= 4


# --- 드럼 악보 (Ladida Score, 12-27 대표 "추가하자") ---

def drum_hits(n_beats=40, beat=0.75):
    return {"BD": [beat * i for i in range(0, n_beats, 2)], "SD": [beat * i for i in range(1, n_beats, 2)],
            "HH": [beat * i / 2 for i in range(2 * n_beats)], "TT": [], "CY": [0.0]}


def test_make_drum_score_writes_files_and_reports(tmp_path):
    out = sound_out(tmp_path, seconds=30.0)
    write_mp3(out / "drums.mp3", np.zeros((1, SR * 30), np.float32))
    seen = []
    report = make_drum_score(out, lambda audio, sr: seen.append(sr) or drum_hits(), fake_render)
    assert seen == [SR]
    assert report["score_drums"]["hits"] > 0 and report["score_drums"]["pages"] == 1
    names = {p.name for p in (out / "score").iterdir()}
    assert {"score_drums.mid", "score_drums.musicxml", "score_drums.pdf", "score_drums-1.png"} <= names
    assert "<midi-unpitched>" in (out / "score" / "score_drums.musicxml").read_text(encoding="utf-8")


def test_make_drum_score_skips_when_few_hits(tmp_path):
    out = sound_out(tmp_path)
    write_mp3(out / "drums.mp3", np.zeros((1, SR * 12), np.float32))
    few = {"BD": [1.0, 2.0], "SD": [], "TT": [], "HH": [], "CY": []}
    assert make_drum_score(out, lambda a, sr: few, fake_render) == {"score_drums_skipped": "no_drums"}


def test_make_drum_score_skips_without_drum_stem(tmp_path):
    out = sound_out(tmp_path)
    assert make_drum_score(out, lambda a, sr: drum_hits(), fake_render) == {"score_drums_skipped": "no_drum_stem"}
