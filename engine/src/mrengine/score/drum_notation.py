"""드럼 타격(분류별 초) → 드럼 악보 MusicXML (2026-12-26 연구 시안, 12-27 운영으로 옮김: Ladida Score 드럼 악보).
- 박 격자·16분음표 양자화는 피아노 악보(mrengine.score.notation)와 같은 함수를 쓴다.
- 두 성부: 위(손) = 하이햇·심벌·스네어·탐, 아래(발) = 베이스드럼. 음 길이는 다음 타격까지(최대 4분음표), 빈 곳은 쉼표.
- 줄 위치(흔한 드럼 악보 규칙): BD F4, SD C5, TT D5(탐 하나로), HH G5 ×, CY A5 ×.
- music21은 타악기 소리 정보를 MusicXML에 안 넣어서, 쓴 뒤 score-instrument·midi-unpitched·음마다 instrument를 덧붙인다
  (MuseScore가 드럼 세트로 읽고 맞는 소리로 연주하게).
"""
from __future__ import annotations
import re
from pathlib import Path

import numpy as np

STEP = 0.25
POS = {"BD": ("F", 4, None), "SD": ("C", 5, None), "TT": ("D", 5, None), "HH": ("G", 5, "x"), "CY": ("A", 5, "x")}
GM = {"BD": 36, "SD": 38, "TT": 47, "HH": 42, "CY": 49}
NAME = {"BD": "Bass Drum", "SD": "Snare", "TT": "Tom", "HH": "Hi-Hat", "CY": "Crash"}
UP = ("HH", "CY", "SD", "TT")
DOWN = ("BD",)


def drop_tt_on_sd(hits: dict[str, list[float]], w: float = 0.03) -> dict[str, list[float]]:
    """실제 어쿠스틱 스네어를 '스네어+탐'으로 같이 내는 일이 많다(12-27 선물: 탐 102개 중 84개가 스네어와 동시,
    시험지 정답은 12%). 스네어와 30ms 안에 겹친 탐은 뺀다. 시험지 탐 F1은 0.868→0.851로 거의 그대로."""
    sd = np.sort(np.asarray(hits.get("SD", []), float))
    if not len(sd):
        return hits
    return {**hits, "TT": [t for t in hits.get("TT", []) if np.min(np.abs(sd - t)) > w]}


def quantize_hits(hits: dict[str, list[float]], grid: np.ndarray, idx0: int) -> dict[float, set[str]]:
    idx = np.arange(len(grid), dtype=float)
    q: dict[float, set[str]] = {}
    for c, ts in hits.items():
        for t in ts:
            on = round((float(np.interp(t, grid, idx)) - idx0) / STEP) * STEP
            q.setdefault(on, set()).add(c)  # 첫 박 앞(음수)도 둔다: 드럼이 들어오는 필인(12-27, 곡마다 3~13개 버려지던 것)
    return q


def bar_phase(q: dict[float, set[str]]) -> float:
    """마디 첫 박 고르기: 베이스드럼은 1·3박, 스네어는 2·4박에 많이 오도록 0~3.5박(반 박 단위) 밀기 중 가장 잘 맞는 것.
    반 박 밀기는 박 찾기가 8분음표 하나 어긋난 곡(12-27 널 위한 멜로디: 매 박 킥이 모두 '&'에 그려짐)을 바로잡는다."""
    best = (-1e9, 0.0)
    for sh in (x * 0.5 for x in range(8)):
        sc = 0.0
        for on, cs in q.items():
            p = on + sh
            if abs(p - round(p)) > 1e-6:
                continue
            b = int(round(p)) % 4
            sc += ("BD" in cs) * (1.0 if b in (0, 2) else -0.5) + ("SD" in cs) * (1.0 if b in (1, 3) else -1.0)
        if sc > best[0] + 1e-9:
            best = (sc, sh)
    return best[1]


def shift(q: dict[float, set[str]], sh: float) -> dict[float, set[str]]:
    return {on + sh: cs for on, cs in q.items()}


def _events(q: dict[float, set[str]], classes: tuple, end: float) -> list[tuple[float, float, list[str]]]:
    """(시작, 길이, 분류들 — 빈 목록이면 쉼표). 길이는 다음 타격까지·최대 4분음표·마디 줄을 넘지 않게."""
    ons = sorted(on for on, cs in q.items() if cs & set(classes))
    out: list[tuple[float, float, list[str]]] = []
    t = 0.0

    def rest(a: float, b: float):
        while a < b - 1e-9:
            bar = (a // 4 + 1) * 4
            e = min(b, bar)
            out.append((a, e - a, []))
            a = e
    for i, on in enumerate(ons):
        rest(t, on)
        nxt = ons[i + 1] if i + 1 < len(ons) else end
        du = min(1.0, nxt - on, (on // 4 + 1) * 4 - on)
        out.append((on, du, [c for c in classes if c in q[on]]))
        t = on + du
    rest(t, end)
    return out


def _element(du: float, cs: list[str], stem: str):
    from music21 import note, percussion
    if not cs:
        return note.Rest(quarterLength=du)
    us = []
    for c in cs:
        s, o, head = POS[c]
        u = note.Unpitched()
        u.displayStep, u.displayOctave = s, o
        if head:
            u.notehead = head
        u.stemDirection = stem
        us.append(u)
    el = us[0] if len(us) == 1 else percussion.PercussionChord(us)
    el.quarterLength = du
    el.stemDirection = stem
    return el


def build_drum_score(hits: dict[str, list[float]], grid: np.ndarray, idx0: int, tempo: float, dur: float | None = None,
                     title: str = "Drums (AI draft)"):
    """dur = 곡 길이(초). 주면 곡 처음·끝에 맞춘다(12-27 대표: 드럼이 늦게 들어오는 곡은 앞 마디를 여러 마디 쉼표로)."""
    from music21 import clef, instrument, meter, metadata, note, stream, tempo as m21tempo
    from mrengine.score.notation import add_multirests, song_beats, song_frame
    q = quantize_hits(drop_tt_on_sd(hits), grid, idx0)
    if not q:
        raise ValueError("드럼 타격이 없습니다")
    sh = bar_phase(q)
    q = shift(q, sh)
    start = (song_beats(grid, idx0, 0.0) if dur is not None else 0.0) + sh
    stop = song_beats(grid, idx0, dur) + sh if dur is not None else None
    offset, lead, end, tail = song_frame(min(q), max(q) + STEP, start, stop)
    q = shift(q, offset)
    n_bars = int(round(end / 4))
    voices = [(_events(q, UP, end), "up"), (_events(q, DOWN, end), "down")]
    p = stream.Part()
    p.insert(0, instrument.Percussion())
    for b in range(n_bars):
        m = stream.Measure(number=b + 1)
        if b == 0:
            m.insert(0, clef.PercussionClef())
            m.insert(0, meter.TimeSignature("4/4"))
            m.insert(0, m21tempo.MetronomeMark(number=round(tempo)))
        if b < lead or b >= n_bars - tail:  # 드럼이 없는 마디: 온쉼표 하나(여러 마디 쉼표로 묶인다)
            m.append(note.Rest(quarterLength=4.0))
            p.append(m)
            continue
        for vi, (evs, stem) in enumerate(voices):
            v = stream.Voice(id=str(vi + 1))
            for on, du, cs in evs:
                if b * 4 <= on < (b + 1) * 4:
                    v.insert(on - b * 4, _element(du, cs, stem))
            m.insert(0, v)
        p.append(m)
    p.makeBeams(inPlace=True)
    add_multirests(p, lead, tail)
    s = stream.Score()
    s.insert(0, metadata.Metadata(title=title, composer="Ladida Score"))
    s.insert(0, p)
    return s, {"hits": sum(len(v) for v in hits.values()), "measures": n_bars, "rest_bars_start": lead, "rest_bars_end": tail}


def add_drum_instruments(xml: str) -> str:
    """score-instrument·midi-instrument(채널 10, midi-unpitched = GM 번호 + 1)과 음마다 <instrument id>를 넣는다."""
    by_pos = {(s, o): c for c, (s, o, _h) in POS.items()}
    insts = "".join(f'<score-instrument id="D{c}"><instrument-name>{NAME[c]}</instrument-name></score-instrument>' for c in POS)
    midis = "".join(f'<midi-instrument id="D{c}"><midi-channel>10</midi-channel><midi-unpitched>{GM[c] + 1}</midi-unpitched></midi-instrument>'
                    for c in POS)
    xml = re.sub(r"<score-instrument .*?</score-instrument>", insts + midis, xml, count=1, flags=re.S)

    def note_fix(m: re.Match) -> str:
        body = m.group(0)
        u = re.search(r"<display-step>(\w)</display-step>\s*<display-octave>(\d)</display-octave>", body)
        if not u:
            return body
        c = by_pos.get((u.group(1), int(u.group(2))))
        if not c:
            return body
        return re.sub(r"(</duration>(?:\s*<tie [^>]*/>)*)", rf'\1<instrument id="D{c}" />', body, count=1)
    return re.sub(r"<note[ >].*?</note>", note_fix, xml, flags=re.S)


def write_drum_xml(score, path: Path) -> Path:
    score.write("musicxml", fp=str(path))
    path.write_text(add_drum_instruments(path.read_text(encoding="utf-8")), encoding="utf-8")
    return path
