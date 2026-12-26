"""피아노 악보 위 코드 기호(12-26 대표: 기타 타브 대신 코드). 채보된 음만 쓴다(생성 모델 없음).

반 마디(2박)마다 음 높이 종류별로 울린 길이를 모아 장·단·7·m7·maj7·dim 템플릿과 맞춘다.
- 가장 낮은 음이 근음이면 가산, 조성 안의 화음이면 조금 가산.
- 7화음은 7음이 충분히 울릴 때만(잠깐 스친 7음으로 G → G7이 되지 않게).
- 소리가 거의 없으면 비우고, 앞과 같은 코드는 다시 적지 않는다(쉼 뒤에는 다시 적는다).
"""
from __future__ import annotations

import numpy as np

WINDOW = 2.0  # 4분음표 단위(반 마디)
MIN_WEIGHT = 0.75  # 창 안에서 울린 길이 합(4분음표)이 이보다 작으면 코드를 적지 않는다
SEVENTH_MIN = 0.10  # 7음이 창 전체 무게에서 이만큼은 돼야 7화음
MISSING = 0.04  # 화음 구성음 무게가 이보다 작으면 빠진 음
BASS_BONUS = 0.12
KEY_BONUS = 0.05

# kind(MusicXML/music21 이름): (근음에서 반음 간격, 화면 표시 접미사)
KINDS: dict[str, tuple[tuple[int, ...], str]] = {
    "major": ((0, 4, 7), ""),
    "minor": ((0, 3, 7), "m"),
    "dominant-seventh": ((0, 4, 7, 10), "7"),
    "minor-seventh": ((0, 3, 7, 10), "m7"),
    "major-seventh": ((0, 4, 7, 11), "maj7"),
    "diminished": ((0, 3, 6), "dim"),
}


def _key(k):
    import music21 as m21

    if isinstance(k, str):
        tonic, mode = k.split()
        return m21.key.Key(tonic, mode)
    return k


def _key_pcs(k) -> set[int]:
    """조의 음계 음(단조는 올린 6·7음 포함)."""
    import music21 as m21

    sc = (m21.scale.MinorScale if k.mode == "minor" else m21.scale.MajorScale)(k.tonic)
    ps = sc.getPitches()[:7]
    if k.mode == "minor":
        ps += [ps[5].transpose("A1"), ps[6].transpose("A1")]
    return {int(round(p.ps)) % 12 for p in ps}


def _window(events, start: float, end: float) -> tuple[np.ndarray, int | None]:
    w = np.zeros(12)
    low: tuple[float, int] | None = None  # (울린 길이, 음 높이) 중 가장 낮은 음
    for on, du, ps in events:
        ov = min(on + du, end) - max(on, start)
        if ov <= 0:
            continue
        for p in ps:
            w[p % 12] += ov
            if ov >= 0.25 and (low is None or p < low[1]):
                low = (ov, p)
    return w, (low[1] % 12 if low else None)


def _best(w: np.ndarray, bass: int | None, key_pcs: set[int]) -> tuple[int, str] | None:
    total = float(w.sum())
    if total < MIN_WEIGHT:
        return None
    wn = w / total
    best, best_s = None, -1e9
    for root in range(12):
        for kind, (ints, _suf) in KINDS.items():
            tones = [(root + i) % 12 for i in ints]
            if len(ints) == 4 and wn[tones[3]] < SEVENTH_MIN:
                continue
            inside = float(sum(wn[t] for t in tones))
            s = inside - 0.5 * (1.0 - inside)
            for idx, t in enumerate(tones[:3]):
                if wn[t] < MISSING:
                    s -= 0.08 if idx == 2 else 0.2  # 5음은 빠져도 흔하다
            if len(ints) == 4:
                s -= 0.04
            if kind == "diminished":
                s -= 0.05
            if bass == root:
                s += BASS_BONUS
            if all(t in key_pcs for t in tones[:3]):
                s += KEY_BONUS
            if s > best_s:
                best, best_s = (root, kind), s
    return best


def estimate_chords(events, key) -> list[tuple[float, str, str]]:
    """events = [(시작, 길이, [음 높이…])] (4분음표 단위, 두 손 모두). → [(위치, 근음 이름, kind)]. 근음 이름은
    조에 맞게 적는다(F장조 B♭ = "B-", c#단조 G♯ = "G#")."""
    from mrengine.score.notation import spelling

    if not events:
        return []
    k = _key(key)
    names, key_pcs = spelling(k), _key_pcs(k)
    end = max(on + du for on, du, _ps in events)
    out: list[tuple[float, str, str]] = []
    prev = None
    t = 0.0
    while t < end:
        w, bass = _window(events, t, t + WINDOW)
        got = _best(w, bass, key_pcs)
        if got is not None and got != prev:
            out.append((t, names[got[0]], got[1]))
        prev = got
        t += WINDOW
    return out


def chord_name(root: str, kind: str) -> str:
    """화면 표시용 이름(B- → B♭)."""
    return root.replace("-", "♭") + KINDS[kind][1]
