"""피아노 채보 MIDI → 피아노 악보(MusicXML) → MuseScore로 PDF·PNG·MP3. 박은 MR(드럼 포함)에서 찾는다.

12-19 실험(score_spike)과 달라진 점: 음 세기로 거르지 않고 화음 음 수도 자르지 않는다(Transkun은 틀린 음이 적다).
같은 시작의 음은 화음으로 묶고, 다음 화음까지 1박 이하로 비면 이어 붙인다. 오른손·왼손은 C4 기준.

사용: venv_bp/Scripts/python scripts/scorebench/midi_to_score.py <MIDI> <MR 오디오> <출력 폴더> <이름> [초] [--flag 의심음.json]
--flag: 다른 악기 음으로 의심되는 음 목록([[시작 초, MIDI 음 높이(, 색)], ...], 12-19 연구 과제 ①)을 색으로 표시한다(기본 빨강).
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import librosa
import music21 as m21
import numpy as np
import pretty_midi

MSCORE = r"C:\Program Files\MuseScore 4\bin\MuseScore4.exe"
STEP = 0.25
MAX_BPM = 135.0  # 이보다 빠르게 읽히면 반으로(악보는 느린 곡이 많다: 축가·합창·발라드)
FLAG_COLOR = "#E03131"


def beat_grid(mr: Path, limit: float):
    y, sr = librosa.load(str(mr), sr=22050, mono=True, duration=limit)
    tempo, beats = librosa.beat.beat_track(y=y, sr=sr, units="time", tightness=100)
    beats = np.asarray(beats, dtype=float)
    period = float(np.median(np.diff(beats)))
    if 60.0 / period > MAX_BPM and len(beats) > 8:
        # 12-20: 느린 곡을 두 배 빠르기로 읽는 실수(카레 161) → 박을 하나 건너 쓴다. 센 박이 많은 쪽을 고른다.
        env = librosa.onset.onset_strength(y=y, sr=sr)
        fr = np.clip(librosa.time_to_frames(beats, sr=sr), 0, len(env) - 1)
        beats = beats[int(np.argmax([env[fr[0::2]].mean(), env[fr[1::2]].mean()]))::2]
        period = float(np.median(np.diff(beats)))
    pre = beats[0] - period * np.arange(1, int(beats[0] / period) + 3)[::-1]
    grid = np.concatenate([pre, beats, beats[-1] + period * np.arange(1, 64)])
    return 60.0 / period, grid, len(pre)


def chords(notes, grid, idx0):
    idx = np.arange(len(grid), dtype=float)
    q = {}
    for s, e, p, *fl in notes:
        on = round((np.interp(s, grid, idx) - idx0) / STEP) * STEP
        off = round((np.interp(e, grid, idx) - idx0) / STEP) * STEP
        q.setdefault(on, []).append((p, max(STEP, off - on), fl[0] if fl else None))
    ons = sorted(q)
    out = []
    for i, on in enumerate(ons):
        du = max(d for _, d, _f in q[on])
        if i + 1 < len(ons):
            gap = ons[i + 1] - on
            du = gap if gap <= du + 1.0 else min(du, gap)
        out.append((on, du, sorted({p for p, _d, _f in q[on]}), {p: f for p, _d, f in q[on] if f}))
    return out


def respell(p, k):
    if p.accidental is not None and ((p.accidental.name == "sharp" and k.sharps < 0) or (p.accidental.name == "flat" and k.sharps > 0)):
        return p.getEnharmonic()
    return p


def part(events, name, k, tempo, clef, end):
    pt = m21.stream.Part()
    pt.partName = name
    pt.insert(0, m21.instrument.Piano())
    pt.insert(0, clef)
    pt.insert(0, m21.key.KeySignature(k.sharps))
    pt.insert(0, m21.meter.TimeSignature("4/4"))
    pt.insert(0, m21.tempo.MetronomeMark(number=round(tempo)))
    last = 0.0
    for on, du, ps, fl in events:
        pitches = [respell(m21.pitch.Pitch(midi=x), k) for x in ps]
        el = m21.note.Note(pitches[0]) if len(pitches) == 1 else m21.chord.Chord(pitches)
        el.quarterLength = du
        for n in ([el] if isinstance(el, m21.note.Note) else el.notes):
            if n.pitch.midi in fl:
                n.style.color = fl[n.pitch.midi]
        pt.insert(on, el)
        last = max(last, on + du)
    if end > last:
        r = m21.note.Rest()
        r.quarterLength = end - last
        pt.insert(last, r)
    pt.makeRests(fillGaps=True, inPlace=True)
    return pt.makeNotation()


def main() -> int:
    argv = list(sys.argv)
    flags = []
    if "--flag" in argv:
        i = argv.index("--flag")
        flags = json.loads(Path(argv[i + 1]).read_text(encoding="utf-8"))
        del argv[i:i + 2]
    mid, mr, out, name = Path(argv[1]), Path(argv[2]), Path(argv[3]), argv[4]
    limit = float(argv[5]) if len(argv) > 5 else 90.0
    out.mkdir(parents=True, exist_ok=True)
    pm = pretty_midi.PrettyMIDI(str(mid))
    def flagged(n):
        for t, q, *c in flags:
            if abs(n.start - t) < 0.005 and n.pitch == q:
                return c[0] if c else FLAG_COLOR
        return None

    notes = [(n.start, n.end, n.pitch, flagged(n)) for i in pm.instruments for n in i.notes if n.start < limit]
    tempo, grid, idx0 = beat_grid(mr, limit)
    rh = chords([n for n in notes if n[2] >= 60], grid, idx0)
    lh = chords([n for n in notes if n[2] < 60], grid, idx0)
    # 마디 시작: 왼손이 정박에 가장 많이 걸리는 박을 1박으로
    score4 = [0.0] * 4
    for on, du, *_ in lh:
        if abs(on - round(on)) < 1e-6:
            score4[int(round(on)) % 4] += du
    phase = float(int(np.argmax(score4)))
    first = min(e[0] for e in rh + lh) - phase
    shift = -phase + (4 * np.ceil(-first / 4) if first < 0 else 0)
    rh = [(a + shift, *rest) for a, *rest in rh]
    lh = [(a + shift, *rest) for a, *rest in lh]
    k = m21.stream.Stream([m21.note.Note(midi=n[2]) for n in notes]).analyze("key")
    end = 4 * np.ceil(max(a + b for a, b, *_ in rh + lh) / 4)
    sc = m21.stream.Score()
    sc.insert(0, part(rh, "Piano RH", k, tempo, m21.clef.TrebleClef(), end))
    sc.insert(0, part(lh, "Piano LH", k, tempo, m21.clef.BassClef(), end))
    sc.insert(0, m21.metadata.Metadata())
    sc.metadata.title = "Piano — AI draft"
    sc.metadata.composer = "Ladida Score (AI)"
    xml = out / f"{name}.musicxml"
    sc.write("musicxml", fp=str(xml))
    for o in (f"{name}.pdf", f"{name}.png", f"{name}_score.mp3"):
        subprocess.run([MSCORE, "-o", str(out / o), str(xml)], check=False, timeout=300,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print({"tempo": round(tempo, 1), "key": str(k), "notes": len(notes), "flagged": sum(bool(n[3]) for n in notes)})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
