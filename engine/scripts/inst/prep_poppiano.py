"""팝 피아노 정답 만들기 (pno2, 연구소 2026-12-23).

우리 피아노 분리기(pno1)는 클래식 실연(Musopen) + Slakh 합성 피아노로만 배워서, 실제 팝·합창곡의 반주 피아노
(카레·겟세마네)를 '그 밖'에 남긴다. 그래서 팝 반주 모양의 피아노 정답을 만든다.

- 악보: POP909(MIT) PIANO 트랙 + BRIDGE(70%) + 가끔 MELODY(20%), **실제 페달(CC64) 그대로**(25%는 페달 없이).
- 소리: Salamander Grand Piano V3 44.1kHz/16bit (Alexander Holm, CC BY 3.0 — 라이선스 원문: 저장소 LICENSE와
  archive.org 메타데이터, docs/company/legal/2026-12-09-piano-guitar-license.md). sfz의 음역·세기 구간을 읽어 직접 렌더.
- 다양화(곡마다): 조옮김 ±3, 빠르기 ±8%, 사람 손 타이밍(±8ms), 세기 곡선, 댐퍼 길이, 건반 놓는 소리, 음색(EQ·포화·압축), 스테레오 폭.
- 시험지(score_piano/exam·exam2)에 쓴 24곡은 뺀다(평가 오염 방지). 검증용 20곡은 따로.
출력: out/data/poppiano_npy/<곡>.npy int16 (2, L), 곡마다 75초 창 1개 + index.json {"train": [...], "val": [...]}

사용: cd engine && .venv/Scripts/python scripts/inst/prep_poppiano.py [곡 수 상한]
"""
from __future__ import annotations

import json
import math
import re
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import soundfile as sf

ENGINE = Path(__file__).resolve().parents[2]
SAL = ENGINE / "out" / "data" / "salamander" / "dl" / "SalamanderGrandPianoV3_44.1khz16bit"
POP = ENGINE / "out" / "research" / "score_piano" / "dl_pop909" / "POP909-Dataset-master" / "POP909"
OUT = ENGINE / "out" / "data" / "poppiano_npy"
EXAMS = [ENGINE / "out" / "research" / "score_piano" / e for e in ("exam", "exam2")]
SR = 44100
WIN_S = 75.0
MAX_S = 9.0  # 지속음 샘플은 9초까지만(그 뒤는 거의 들리지 않음)
VAL_N = 20

_S = None  # 프로세스마다 한 번 읽는 샘플 {"sus": [(lo,hi,lv,hv,key,arr)], "rel": {key: arr}}


def parse_sfz(path: Path):
    sus, rel = [], {}
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(r"\s*<region>\s*sample=(\S+)\s*(.*)", line)
        if not m:
            continue
        name = m.group(1).replace("\\", "/").split("/")[-1]
        kv = dict(re.findall(r"(\w+)=(\S+)", m.group(2)))
        lo, hi = int(kv.get("lokey", 0)), int(kv.get("hikey", 127))
        if name.startswith("rel"):
            rel[lo] = name
        elif name.startswith(("harm", "pedal")):
            continue
        else:
            sus.append((lo, hi, int(kv.get("lovel", 1)), int(kv.get("hivel", 127)), int(kv.get("pitch_keycenter", 60)), name))
    return sus, rel


def _load(name: str, max_s: float | None) -> np.ndarray:
    x, sr = sf.read(str(SAL / "44.1khz16bit" / name), dtype="int16", always_2d=True)
    assert sr == SR
    if max_s:
        x = x[: int(max_s * SR)]
    return np.ascontiguousarray(x.T)


def samples():
    global _S
    if _S is None:
        sus, rel = parse_sfz(SAL / "SalamanderGrandPianoV3.sfz")
        _S = {"sus": [(lo, hi, lv, hv, key, _load(n, MAX_S)) for lo, hi, lv, hv, key, n in sus],
              "rel": {k: _load(n, None) for k, n in rel.items()}}
    return _S


def pick(pitch: int, vel: int):
    best = None
    for lo, hi, lv, hv, key, arr in samples()["sus"]:
        if lv <= vel <= hv:
            d = 0 if lo <= pitch <= hi else min(abs(pitch - lo), abs(pitch - hi))
            if best is None or d < best[0]:
                best = (d, key, arr)
    return best[1], best[2]


def play(arr: np.ndarray, ratio: float, n: int) -> np.ndarray:
    """int16 (2, L) 샘플을 ratio배 빠르기로 n 샘플 재생(선형 보간) → float32 (2, n)."""
    pos = np.arange(n, dtype=np.float64) * ratio
    pos = pos[pos < arr.shape[1] - 1]
    out = np.zeros((2, n), np.float32)
    if len(pos) == 0:
        return out
    i = pos.astype(np.int64)
    f = (pos - i).astype(np.float32)
    a = arr[:, i].astype(np.float32)
    b = arr[:, i + 1].astype(np.float32)
    out[:, : len(pos)] = (a + (b - a) * f) / 32767
    return out


def pedal_spans(inst) -> list[tuple[float, float]]:
    spans, down = [], None
    for c in sorted((c for c in inst.control_changes if c.number == 64), key=lambda c: c.time):
        if c.value >= 64 and down is None:
            down = c.time
        elif c.value < 64 and down is not None:
            spans.append((down, c.time))
            down = None
    if down is not None:
        spans.append((down, down + 4.0))
    return spans


def release_time(end: float, spans) -> float:
    for a, b in spans:
        if a <= end < b:
            return b
    return end


def shelf(x: np.ndarray, rng) -> np.ndarray:
    out = x
    for kind in ("low", "high"):
        g = 10 ** (rng.uniform(-5, 7 if kind == "high" else 5) / 20)
        fc = rng.uniform(150, 400) if kind == "low" else rng.uniform(2500, 8000)
        a = math.exp(-2 * math.pi * fc / SR)
        from scipy.signal import lfilter

        lp = lfilter([1 - a], [1, -a], out, axis=-1).astype(np.float32)
        out = (out + (g - 1) * lp) if kind == "low" else (lp + g * (out - lp))
    return out.astype(np.float32)


def compress(x: np.ndarray, rng) -> np.ndarray:
    """간단한 압축(팝 피아노): 50ms RMS 기준 문턱 위를 비율만큼 누른다."""
    from scipy.ndimage import uniform_filter1d

    env = np.sqrt(uniform_filter1d((x ** 2).mean(0), int(0.05 * SR)) + 1e-9)
    thr = np.percentile(env, rng.uniform(40, 70))
    ratio = rng.uniform(2, 5)
    g = np.where(env > thr, (thr / env) ** (1 - 1 / ratio), 1.0).astype(np.float32)
    return x * g


def render(song: str, seed: int) -> str | None:
    import pretty_midi

    rng = np.random.default_rng(seed)
    m = pretty_midi.PrettyMIDI(str(POP / song / f"{song}.mid"))
    tracks = {i.name.upper(): i for i in m.instruments}
    if "PIANO" not in tracks:
        return None
    use = ["PIANO"] + (["BRIDGE"] if rng.random() < 0.7 else []) + (["MELODY"] if rng.random() < 0.2 else [])
    spans = pedal_spans(tracks["PIANO"]) if rng.random() < 0.75 else []
    notes = [n for k in use if k in tracks for n in tracks[k].notes]
    end = max((n.end for n in notes), default=0)
    if end < 20:
        return None
    w0 = rng.uniform(0, max(0.0, end - WIN_S))
    stretch = rng.uniform(0.92, 1.08)
    shift = int(rng.integers(-3, 4))
    vs, vb = rng.uniform(0.7, 1.25), rng.uniform(-12, 12)
    tau = rng.uniform(0.12, 0.45)
    n_out = int(WIN_S * stretch * SR) + SR * 2
    y = np.zeros((2, n_out), np.float32)
    rel = samples()["rel"]
    count = 0
    log = []  # (시작, 끝(페달 포함), 음) — 렌더 확인용
    for nt in notes:
        if not (w0 <= nt.start < w0 + WIN_S):
            continue
        p = min(108, max(21, nt.pitch + shift))
        v = int(np.clip(nt.velocity * vs + vb + rng.normal(0, 4), 8, 127))
        st = (nt.start - w0) * stretch + rng.normal(0, 0.008)
        off = (release_time(nt.end, spans) - w0) * stretch
        hold = max(0.04, off - st)
        key, arr = pick(p, v)
        ratio = 2 ** ((p - key) / 12)
        tail = int(tau * 5 * SR)
        n = min(int(hold * SR) + tail, int(MAX_S / ratio * SR))
        s0 = max(0, int(st * SR))
        if s0 >= n_out or n <= 0:
            continue
        n = min(n, n_out - s0)
        z = play(arr, ratio, n)
        h = int(hold * SR)
        if h < n:
            z[:, h:] *= np.exp(-np.arange(n - h, dtype=np.float32) / (tau * SR))
        amp = 0.27 + 0.73 * (v / 127) ** 2
        y[:, s0:s0 + n] += z * amp
        if not spans and rng.random() < 0.6 and p in rel and s0 + h < n_out:  # 건반 놓는 소리(페달 없을 때)
            r = rel[p].astype(np.float32) / 32767
            k = min(r.shape[1], n_out - (s0 + h))
            y[:, s0 + h:s0 + h + k] += r[:, :k] * amp * 10 ** (-rng.uniform(16, 28) / 20)
        count += 1
        log.append((s0 / SR, (s0 + h) / SR, p))
    if count < 40:
        return None
    y = shelf(y, rng)
    if rng.random() < 0.5:
        y = compress(y, rng)
    if rng.random() < 0.25:
        d = rng.uniform(1.5, 4)
        y = np.tanh(y / (np.abs(y).max() + 1e-6) * d) / np.tanh(d)
    w = rng.uniform(0, 0.7)  # 스테레오 폭 줄이기(팝 믹스의 좁은 피아노)
    mid = y.mean(0, keepdims=True)
    y = (1 - w) * y + w * mid
    y = y / (np.abs(y).max() + 1e-6) * 0.9
    np.save(OUT / f"{song}.npy", (y * 32767).astype(np.int16))
    np.save(OUT / f"{song}.notes.npy", np.array(log, np.float32))
    return song


def exam_songs() -> set[str]:
    out = set()
    for e in EXAMS:
        for f in e.glob("*/meta.json"):
            out.add(json.loads(f.read_text(encoding="utf-8"))["pop909"])
    return out


def main() -> int:
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 10_000
    OUT.mkdir(parents=True, exist_ok=True)
    held = exam_songs()
    songs = sorted(d.name for d in POP.iterdir() if d.is_dir() and d.name not in held)[:limit]
    rng = np.random.default_rng(23)
    val = set(rng.choice(songs, size=min(VAL_N, len(songs) // 10), replace=False).tolist())
    with Pool(4) as pool:
        done = [s for s in pool.starmap(render, [(s, 1000 + i) for i, s in enumerate(songs)]) if s]
    idx = {"train": [f"{s}.npy" for s in done if s not in val], "val": [f"{s}.npy" for s in done if s in val],
           "held_out_exam": sorted(held), "source": "POP909 (MIT) + Salamander Grand Piano V3 (CC BY 3.0, Alexander Holm)"}
    (OUT / "index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"렌더 {len(done)}곡 (학습 {len(idx['train'])}, 검증 {len(idx['val'])}), 시험지 곡 {len(held)}개 뺌")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
