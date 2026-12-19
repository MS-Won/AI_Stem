"""3단계 측정: 채보 MIDI를 악보 격자(16분음표)에 맞췄을 때 잃는 만큼.

est MIDI → 박 격자에 맞춰 양자화 → 다시 초로 되돌려 정답과 비교(시작 ±50ms·±100ms).
격자 두 가지: est = 피아노 소리에서 librosa로 찾은 박, true = POP909 정답 박(beat_midi.txt).
(시험지 반주는 다른 곡에서 가져와 빠르기가 피아노와 다르다 → 섞인 곡 mix.wav로 박을 찾으면 안 된다. 12-19 확인)
true 격자 점수와 est 격자 점수의 차이가 '박 찾기'에서 잃는 만큼이다.

사용: venv_bp/Scripts/python scripts/scorebench/notate_eval.py <시험지 폴더> <POP909 폴더> <est 이름(예: sep__transkun)> [박 찾을 파일, 기본 piano.wav]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import librosa
import mir_eval
import numpy as np
import pretty_midi

LEAD = 1.0
STEP = 0.25


def load_notes(path: Path):
    m = pretty_midi.PrettyMIDI(str(path))
    return [(n.start, n.end, n.pitch) for i in m.instruments if not i.is_drum for n in i.notes]


def extend(beats: np.ndarray) -> np.ndarray:
    period = float(np.median(np.diff(beats)))
    pre = beats[0] - period * np.arange(1, int(beats[0] / period) + 3)[::-1]
    post = beats[-1] + period * np.arange(1, 64)
    return np.concatenate([pre, beats, post])


def est_grid(mix: Path) -> np.ndarray:
    y, sr = librosa.load(str(mix), sr=22050, mono=True)
    _, beats = librosa.beat.beat_track(y=y, sr=sr, units="time", tightness=100)
    return extend(np.asarray(beats, dtype=float))


def true_grid(pop_song: Path, w0: float) -> np.ndarray:
    t = np.loadtxt(pop_song / "beat_midi.txt")[:, 0] - w0 + LEAD
    return extend(t[(t > -5) & (t < 60)])


def quantize(notes, grid):
    idx = np.arange(len(grid), dtype=float)
    out = []
    for s, e, p in notes:
        bs, be = np.interp(s, grid, idx), np.interp(e, grid, idx)
        qs = round(bs / STEP) * STEP
        qe = max(qs + STEP, round(be / STEP) * STEP)
        out.append((max(0.0, float(np.interp(qs, idx, grid))), max(0.01, float(np.interp(qe, idx, grid))), p))
    return out


def f1(ref, est, tol):
    ri = np.array([[s, max(e, s + .01)] for s, e, _ in ref])
    rp = mir_eval.util.midi_to_hz(np.array([p for *_, p in ref]))
    if not est:
        return 0.0
    ei = np.array([[s, max(e, s + .01)] for s, e, _ in est])
    ep = mir_eval.util.midi_to_hz(np.array([p for *_, p in est]))
    return mir_eval.transcription.precision_recall_f1_overlap(ri, rp, ei, ep, onset_tolerance=tol, offset_ratio=None)[2]


def main() -> int:
    exam, pop, name = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    beat_src = sys.argv[4] if len(sys.argv) > 4 else "piano.wav"
    rows = []
    for d in sorted(p for p in exam.iterdir() if p.is_dir() and (p / "est" / f"{name}.mid").exists()):
        meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
        ref = load_notes(d / "truth.mid")
        est = load_notes(d / "est" / f"{name}.mid")
        tg = true_grid(pop / meta["pop909"], meta["window_start"])
        eg = est_grid(d / beat_src)
        true_bpm = 60 / float(np.median(np.diff(tg)))
        est_bpm = 60 / float(np.median(np.diff(eg)))
        row = {"item": d.name, "true_bpm": round(true_bpm, 1), "est_bpm": round(est_bpm, 1)}
        for label, notes in (("raw", est), ("q_true", quantize(est, tg)), ("q_est", quantize(est, eg))):
            row[f"{label}_50"] = round(f1(ref, notes, 0.05), 3)
            row[f"{label}_100"] = round(f1(ref, notes, 0.10), 3)
        rows.append(row)
        print(row, flush=True)
    keys = [k for k in rows[0] if k.endswith(("_50", "_100"))]
    mean = {k: round(float(np.mean([r[k] for r in rows])), 3) for k in keys}
    tempo_ok = sum(abs(r["est_bpm"] - r["true_bpm"]) / r["true_bpm"] < 0.04 for r in rows)
    print("평균", mean, f"빠르기 맞음 {tempo_ok}/{len(rows)}")
    (exam / f"notate_{name}__{Path(beat_src).stem}.json").write_text(json.dumps({"mean": mean, "tempo_ok": tempo_ok, "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
