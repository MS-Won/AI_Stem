"""피아노 분리기(pno1·pno2 체크포인트)를 '악보가 얼마나 맞나'로 잰다 (연구소 2026-12-23, Score 피아노).

- 시험지 2판(exam2, 정답 MIDI 있음): sep_po.wav(= 분리기 입력과 같은 '피아노+그 밖') → 분리기 → Transkun
  → 정답과 음 시작 F1. A = 분리 피아노만 채보, D = Score 1차 합치기(분리 피아노 + '피아노+그 밖').
- 실제 곡(real2/<곡>/po_win.wav): 같은 과정 → 비교 기준 C(BS-Roformer-SW 피아노, 운영 금지·측정 전용)의
  채보와 일치도(F1). 분리된 피아노 크기(피아노/입력 dB)도 함께 — 카레처럼 피아노가 '그 밖'에 남는지.
- 실제 곡 분리 결과는 청취용 wav로 남긴다(out/research/score_piano/pno2/<이름>/).

사용: cd engine && .venv/Scripts/python scripts/inst/pno_score_eval.py pno1=models/stem_piano.pt pno2_8k=models/research_ft/pno2/keep_08000.pt
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import mir_eval
import numpy as np
import soundfile as sf
import torch

ENGINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ENGINE / "src"))
from mrengine.instruments import CFG, RoformerExtractor, _load_cfg  # noqa: E402
from mrengine.score.merge import gate_db, merge_notes  # noqa: E402
from mrengine.score.transcribe import load_transkun  # noqa: E402

SR = 44100
RES = ENGINE / "out" / "research" / "score_piano"
EXAM = RES / "exam2"
REAL = RES / "real2"
SONGS = ("curry", "seasons", "gethsemane")
OUT = RES / "pno2"


def load(p: Path) -> np.ndarray:
    x, sr = sf.read(str(p), dtype="float32", always_2d=True)
    assert sr == SR, (p, sr)
    return np.ascontiguousarray(x.T)


def extractor(path: Path) -> RoformerExtractor:
    from audio_separator.separator.uvr_lib_v5.roformer.mel_band_roformer import MelBandRoformer

    sd = torch.load(path, map_location="cpu", weights_only=False)
    sd = sd.get("model", sd)
    m = MelBandRoformer(**_load_cfg(CFG))
    m.load_state_dict({k: v.float() for k, v in sd.items()}, strict=True)
    return RoformerExtractor("piano", None, "cuda", _model=m)


def arr(notes):
    if not notes:
        return np.zeros((0, 2)), np.zeros(0)
    iv = np.array([[n.start, max(n.end, n.start + 0.01)] for n in notes])
    return iv, np.array([mir_eval.util.midi_to_hz(n.pitch) for n in notes])


def f1(ref, est):
    (ri, rh), (ei, eh) = arr(ref), arr(est)
    if len(rh) == 0 or len(eh) == 0:
        return 0.0, 0.0, 0.0
    p, r, f, _ = mir_eval.transcription.precision_recall_f1_overlap(ri, rh, ei, eh, onset_tolerance=0.05, offset_ratio=None)
    return p, r, f


def truth(mid: Path):
    import pretty_midi

    from mrengine.score.types import Note

    m = pretty_midi.PrettyMIDI(str(mid))
    return [Note(n.start, n.end, n.pitch, n.velocity) for i in m.instruments if not i.is_drum for n in i.notes]


def db(x):
    return 10 * np.log10(float(np.mean(x.astype(np.float64) ** 2)) + 1e-12)


def main() -> int:
    ckpts = [a.split("=", 1) for a in sys.argv[1:]]
    tk = load_transkun("cuda")
    cache = {}  # 분리기와 상관없는 채보(입력 '피아노+그 밖', 비교 기준 C)는 한 번만

    def po_notes(key, x):
        if key not in cache:
            cache[key] = tk(x)
        return cache[key]

    items = sorted(d for d in EXAM.iterdir() if (d / "truth.mid").exists() and (d / "sep_po.wav").exists())
    report = {}
    for name, path in ckpts:
        t0 = time.time()
        ex = extractor(ENGINE / path)
        rows = {"A": [], "D": []}
        for d in items:
            po = load(d / "sep_po.wav")
            pn = ex.extract(po)
            a = tk(pn)
            dm = merge_notes(a, po_notes(("exam", d.name), po), gate_db(pn.mean(0), po.mean(0), SR))
            ref = truth(d / "truth.mid")
            rows["A"].append(f1(ref, a))
            rows["D"].append(f1(ref, dm))
        res = {k: dict(zip(("P", "R", "F1"), np.round(np.mean(v, axis=0), 3).tolist())) for k, v in rows.items()}
        real = {}
        (OUT / name).mkdir(parents=True, exist_ok=True)
        for s in SONGS:
            po = load(REAL / s / "po_win.wav")
            pn = ex.extract(po)
            sf.write(str(OUT / name / f"{s}.wav"), pn.T, SR, subtype="PCM_16")
            ref = po_notes(("sw", s), load(REAL / s / "sw_piano.wav"))
            a = tk(pn)
            dm = merge_notes(a, po_notes(("real", s), po), gate_db(pn.mean(0), po.mean(0), SR))
            real[s] = {"A_F1": round(f1(ref, a)[2], 3), "D_F1": round(f1(ref, dm)[2], 3),
                       "piano_db": round(db(pn) - db(po), 1), "notes_A": len(a)}
        report[name] = {"exam": res, "real": real, "sec": round(time.time() - t0)}
        print(name, json.dumps(report[name], ensure_ascii=False), flush=True)
        del ex
        torch.cuda.empty_cache()
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / "eval.json"
    old = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    old.update(report)
    f.write_text(json.dumps(old, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
