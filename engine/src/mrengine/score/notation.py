"""채보 음(초 단위) → 피아노 두 단 악보(music21). 연구 코드 engine/scripts/scorebench/midi_to_score.py를 옮겼다.

- 박: 복구 MR(드럼 포함)에서 librosa로 찾는다. 135 BPM보다 빠르게 읽히면 반으로(느린 곡을 두 배로 읽는 실수, 카레 161→81).
- 박자: 4/4 고정(대표 12-20: 카레 4/4. 박 찾기 모델의 '한 마디 2박'은 틀렸다).
- 16분음표 격자, 가운데 도(60) 기준 오른손/왼손, 왼손이 정박에 가장 많이 걸리는 박을 1박으로.
"""
from __future__ import annotations

import numpy as np

STEP = 0.25  # 16분음표(4분음표 = 1)
MAX_BPM = 135.0
SPLIT_PITCH = 60
TITLE = "Piano (AI draft)"
COMPOSER = "Ladida Score"


def halve_fast_beats(beats: np.ndarray, strength: np.ndarray, max_bpm: float = MAX_BPM) -> np.ndarray:
    """박 간격이 max_bpm보다 빠르면 하나 건너 쓴다. strength(박마다 세기)가 큰 쪽을 고른다."""
    beats = np.asarray(beats, dtype=float)
    if len(beats) <= 8:
        return beats
    period = float(np.median(np.diff(beats)))
    if 60.0 / period <= max_bpm:
        return beats
    strength = np.asarray(strength, dtype=float)
    start = int(np.argmax([strength[0::2].mean(), strength[1::2].mean()]))
    return beats[start::2]


def beat_grid(y: np.ndarray, sr: int) -> tuple[float, np.ndarray, int]:
    """(빠르기 BPM, 박 시각 격자, 첫 박 앞에 붙인 박 수). 격자는 곡 앞뒤로 늘려 모든 음이 들어가게 한다."""
    import librosa

    _tempo, beats = librosa.beat.beat_track(y=y, sr=sr, units="time", tightness=100)
    beats = np.asarray(beats, dtype=float)
    if len(beats) < 4:
        raise ValueError("박을 찾지 못했습니다")
    env = librosa.onset.onset_strength(y=y, sr=sr)
    fr = np.clip(librosa.time_to_frames(beats, sr=sr), 0, len(env) - 1)
    beats = halve_fast_beats(beats, env[fr])
    period = float(np.median(np.diff(beats)))
    pre = beats[0] - period * np.arange(1, int(beats[0] / period) + 3)[::-1]
    post = beats[-1] + period * np.arange(1, 64)
    return 60.0 / period, np.concatenate([pre, beats, post]), len(pre)


def quantize(notes: list, grid: np.ndarray, idx0: int) -> list[tuple[float, float, list[int]]]:
    """같은 16분음표에 시작하는 음을 화음으로 묶는다. (시작, 길이, 음 높이들), 4분음표 단위."""
    idx = np.arange(len(grid), dtype=float)
    q: dict[float, list[tuple[int, float]]] = {}
    for x in notes:
        on = round((float(np.interp(x.start, grid, idx)) - idx0) / STEP) * STEP
        off = round((float(np.interp(x.end, grid, idx)) - idx0) / STEP) * STEP
        q.setdefault(on, []).append((x.pitch, max(STEP, off - on)))
    ons = sorted(q)
    out = []
    for i, on in enumerate(ons):
        du = max(d for _p, d in q[on])
        if i + 1 < len(ons):
            gap = ons[i + 1] - on
            du = gap if gap <= du + 1.0 else min(du, gap)
        out.append((on, du, sorted({p for p, _d in q[on]})))
    return out


def spelling(k) -> dict[int, str]:
    """조성에 맞는 음 이름표 {음높이 종류(0~11): 이름}. 조의 음계 음 + 단조의 올린 6·7음(c#단조의 이끔음 = B♯)은
    그 이름으로, 나머지는 조표 방향(♯조는 ♯, ♭조는 ♭)으로 적는다."""
    import music21 as m21

    sc = (m21.scale.MinorScale if k.mode == "minor" else m21.scale.MajorScale)(k.tonic)
    ps = sc.getPitches()[:7]
    if k.mode == "minor":
        ps += [ps[5].transpose("A1"), ps[6].transpose("A1")]
    names: dict[int, str] = {}
    for x in ps:
        names.setdefault(int(round(x.ps)) % 12, x.name)
    for pc in range(12):
        if pc not in names:
            q = m21.pitch.Pitch(midi=60 + pc)
            acc = q.accidental.name if q.accidental is not None else None
            if (k.sharps > 0 and acc == "flat") or (k.sharps < 0 and acc == "sharp"):
                q = q.getEnharmonic()
            names[pc] = q.name
    return names


def _speller(k):
    """미디 음 번호 → 조에 맞게 적은 music21 Pitch(새 객체)."""
    import music21 as m21

    names, cache = spelling(k), {}

    def spell(midi: int):
        if midi not in cache:
            p = m21.pitch.Pitch(midi=midi)
            want = names[midi % 12]
            if p.name != want:
                p = next((q for q in p.getAllCommonEnharmonics(alterLimit=2) if q.name == want), p)
            cache[midi] = p.nameWithOctave
        return m21.pitch.Pitch(cache[midi])

    return spell


def _part(events, name, k, tempo, clef, end):
    import music21 as m21

    pt = m21.stream.PartStaff()
    pt.partName = name
    pt.insert(0, m21.instrument.Piano())
    pt.insert(0, clef)
    pt.insert(0, m21.key.KeySignature(k.sharps))
    pt.insert(0, m21.meter.TimeSignature("4/4"))
    pt.insert(0, m21.tempo.MetronomeMark(number=round(tempo)))
    last = 0.0
    spell = _speller(k)
    for on, du, ps in events:
        pitches = [spell(x) for x in ps]
        el = m21.note.Note(pitches[0]) if len(pitches) == 1 else m21.chord.Chord(pitches)
        el.quarterLength = du
        pt.insert(on, el)
        last = max(last, on + du)
    if end > last:
        r = m21.note.Rest()
        r.quarterLength = end - last
        pt.insert(last, r)
    pt.makeRests(fillGaps=True, inPlace=True)
    return pt.makeNotation()


def build_score(notes: list, grid: np.ndarray, idx0: int, tempo: float):
    """(music21 Score, {"tempo", "key"})."""
    import music21 as m21

    rh = quantize([x for x in notes if x.pitch >= SPLIT_PITCH], grid, idx0)
    lh = quantize([x for x in notes if x.pitch < SPLIT_PITCH], grid, idx0)
    both = rh + lh
    if not both:
        raise ValueError("음이 없습니다")
    # 마디 시작: 왼손이 정박에 가장 많이 걸리는 박을 1박으로(왼손이 없으면 오른손)
    score4 = [0.0] * 4
    for on, du, _ps in (lh or rh):
        if abs(on - round(on)) < 1e-6:
            score4[int(round(on)) % 4] += du
    phase = float(int(np.argmax(score4)))
    first = min(e[0] for e in both) - phase
    shift = -phase + (4 * np.ceil(-first / 4) if first < 0 else 0)
    rh = [(a + shift, d, p) for a, d, p in rh]
    lh = [(a + shift, d, p) for a, d, p in lh]
    k = m21.stream.Stream([m21.note.Note(midi=x.pitch) for x in notes]).analyze("key")
    end = 4 * np.ceil(max(a + d for a, d, _p in rh + lh) / 4)
    sc = m21.stream.Score()
    upper = _part(rh, "Piano", k, tempo, m21.clef.TrebleClef(), end)
    lower = _part(lh, "Piano", k, tempo, m21.clef.BassClef(), end)
    sc.insert(0, upper)
    sc.insert(0, lower)
    # 두 단을 중괄호로 묶은 피아노 한 대(MusicXML <part> 하나, <staves>2)
    sc.insert(0, m21.layout.StaffGroup([upper, lower], name="Piano", abbreviation="Pno.", symbol="brace", barTogether=True))
    sc.insert(0, m21.metadata.Metadata())
    sc.metadata.title = TITLE
    sc.metadata.composer = COMPOSER
    return sc, {"tempo": int(round(tempo)), "key": str(k)}
