"""코드 기호 추정(12-26 대표: 기타 타브 대신 피아노 악보 위에 코드)."""
import pytest

from mrengine.score.chords import chord_name, estimate_chords

C, D, E, F, G, A, B = 60, 62, 64, 65, 67, 69, 71


def held(on, du, *ps):
    return (on, du, list(ps))


@pytest.mark.parametrize("pitches, want", [
    ((48, C, E, G), ("C", "major")),
    ((45, A, C + 12, E + 12), ("A", "minor")),
    ((43, G, B, D + 12, F + 12), ("G", "dominant-seventh")),
    ((50, D, F, A, C + 12), ("D", "minor-seventh")),
    ((41, F, A, C + 12, E + 12), ("F", "major-seventh")),
])
def test_estimate_chords_names_held_chords(pitches, want):
    got = estimate_chords([held(0, 4, *pitches)], "C major")
    assert [(name, kind) for _on, name, kind in got] == [want]


def test_passing_melody_note_does_not_change_triad():
    ev = [held(0, 2, 48, C, E, G), held(0, 0.5, 72), held(0.5, 0.5, 74), held(1, 1, 76)]  # 선율 C-D-E
    assert [(n, k) for _o, n, k in estimate_chords(ev, "C major")] == [("C", "major")]


def test_triad_is_preferred_when_seventh_is_faint():
    ev = [held(0, 4, 43, G, B, D + 12), held(3.75, 0.25, F + 12)]  # 7음이 아주 잠깐
    assert estimate_chords(ev, "C major")[0][1:] == ("G", "major")


def test_repeated_chord_is_written_once_and_changes_are_kept():
    ev = [held(0, 2, 48, C, E, G), held(2, 2, 48, C, E, G), held(4, 2, 45, A, C + 12, E + 12), held(6, 2, 41, F, A, C + 12)]
    got = estimate_chords(ev, "C major")
    assert [(o, n, k) for o, n, k in got] == [(0.0, "C", "major"), (4.0, "A", "minor"), (6.0, "F", "major")]


def test_silence_gets_no_chord():
    ev = [held(0, 2, 48, C, E, G), held(8, 2, 43, G, B, D + 12)]
    got = estimate_chords(ev, "C major")
    assert [o for o, _n, _k in got] == [0.0, 8.0]


def test_root_is_spelled_for_the_key():
    ev = [held(0, 4, 46, 58, 62, 65)]  # B♭ 장3화음
    assert estimate_chords(ev, "F major")[0][1] == "B-"
    ev = [held(0, 4, 44, 56, 60, 63)]  # G#/A♭ 장3화음, c#단조에서는 G#
    assert estimate_chords(ev, "c# minor")[0][1] == "G#"


def test_chord_name_for_display():
    assert chord_name("A", "minor") == "Am"
    assert chord_name("G", "dominant-seventh") == "G7"
    assert chord_name("B-", "major-seventh") == "B♭maj7"
    assert chord_name("F#", "diminished") == "F#dim"
