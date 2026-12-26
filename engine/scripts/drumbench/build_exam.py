"""드럼 악보 시험지 만들기 (2026-12-26 연구, docs/company/research/2026-12-26-drum-transcription.md).
정답을 아는 드럼 = Groove MIDI Dataset v1.0.0 test split(CC BY 4.0, Roland TD-11 실연 녹음 + 같은 연주 MIDI).
반주 = Slakh2100 test 조각의 드럼이 아닌 트랙 합(CC BY 4.0, 베이스·피아노·기타·현악·금관 등).
문항마다: mix.wav(분리 단계 입력), drums.wav(깨끗한 드럼), truth.mid(정답 타격), meta.json,
_upload/scorebench_<i>.wav(run_sep.py가 올리는 파일 = mix.wav).
사용: out/venv_amt/Scripts/python scripts/drumbench/build_exam.py <출력 폴더> [문항 수]
"""
from __future__ import annotations
import csv
import io
import json
import random
import sys
import zipfile
from pathlib import Path

import librosa
import numpy as np
import pretty_midi
import soundfile as sf

ENGINE = Path(__file__).resolve().parents[2]
GROOVE = ENGINE / "out" / "data" / "drums" / "raw" / "groove-v1.0.0.zip"
SLAKH = ENGINE / "out" / "data" / "npy" / "slakh"
SR = 44100
LEAD = 1.0
LENGTH = 25.0
TOTAL = LEAD + LENGTH + 1.0


def load_groove(z: zipfile.ZipFile, root: str, af: str) -> np.ndarray:
    x, sr = sf.read(io.BytesIO(z.read(f"{root}/{af}")), dtype="float32", always_2d=True)
    x = x.T
    if sr != SR:
        x = librosa.resample(x, orig_sr=sr, target_sr=SR)
    if x.shape[0] == 1:
        x = np.repeat(x, 2, axis=0)
    return x[:2]


def accompaniment(rng: random.Random, idx: dict, n: int) -> tuple[np.ndarray, str, list[str]]:
    """드럼이 아닌 트랙이 3개 이상인 Slakh 조각 하나를 골라 합친다(모노 → 좌우 살짝 다르게)."""
    names = sorted(idx)
    while True:
        tr = rng.choice(names)
        stems = [s for s in idx[tr]["stems"] if "drum" not in s["inst_class"].lower() and "percussive" not in s["inst_class"].lower()]
        if len(stems) < 3:
            continue
        L = np.zeros(n, np.float32)
        R = np.zeros(n, np.float32)
        for s in stems:
            y = np.load(SLAKH / s["file"]).astype(np.float32) / 32768
            y = y[:n] if len(y) >= n else np.pad(y, (0, n - len(y)))
            pan = rng.uniform(-0.6, 0.6)
            L += y * np.sqrt((1 - pan) / 2)
            R += y * np.sqrt((1 + pan) / 2)
        acc = np.stack([L, R])
        if np.sqrt(np.mean(acc ** 2)) > 1e-3:
            return acc, tr, [s["program"] for s in stems]


def rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(x ** 2)) + 1e-9)


def main() -> int:
    out = Path(sys.argv[1])
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 24
    rng = random.Random(20261226)
    z = zipfile.ZipFile(GROOVE)
    info = [n for n in z.namelist() if n.endswith("info.csv")][0]
    root = info.rsplit("/", 1)[0]
    rows = list(csv.DictReader(io.StringIO(z.read(info).decode("utf-8"))))
    cand = [r for r in rows if r["split"] == "test" and r["beat_type"] == "beat" and r["audio_filename"]
            and float(r["duration"]) >= LENGTH + 4]
    rng.shuffle(cand)
    # 장르가 고르게: 장르별로 돌아가며 뽑는다
    by_style: dict[str, list] = {}
    for r in cand:
        by_style.setdefault(r["style"].split("/")[0], []).append(r)
    pick = []
    while len(pick) < count and any(by_style.values()):
        for st in sorted(by_style):
            if by_style[st] and len(pick) < count:
                pick.append(by_style[st].pop())
    sl_idx = json.loads((SLAKH / "index.json").read_text(encoding="utf-8"))
    (out / "_upload").mkdir(parents=True, exist_ok=True)
    n_total = int(TOTAL * SR)
    for k, r in enumerate(pick):
        d = out / f"{k:02d}"
        d.mkdir(parents=True, exist_ok=True)
        drums = load_groove(z, root, r["audio_filename"])
        pm = pretty_midi.PrettyMIDI(io.BytesIO(z.read(f"{root}/{r['midi_filename']}")))
        notes = [n for inst in pm.instruments for n in inst.notes]
        dur = drums.shape[1] / SR
        start = rng.uniform(1.0, max(1.0, dur - LENGTH - 1.0))
        seg = drums[:, int(start * SR): int((start + LENGTH) * SR)]
        clean = np.zeros((2, n_total), np.float32)
        clean[:, int(LEAD * SR): int(LEAD * SR) + seg.shape[1]] = seg
        acc, tr, progs = accompaniment(rng, sl_idx, n_total)
        db = rng.uniform(-6.0, 0.0)  # 드럼 크기 / 반주 크기
        acc = acc * (rms(clean) / rms(acc)) / (10 ** (db / 20))
        mix = clean + acc
        peak = float(np.max(np.abs(mix)))
        g = 10 ** (-1 / 20) / peak
        mix, clean = mix * g, clean * g
        sf.write(d / "mix.wav", mix.T, SR, subtype="PCM_16")
        sf.write(d / "drums.wav", clean.T, SR, subtype="PCM_16")
        sf.write(out / "_upload" / f"scorebench_{d.name}.wav", mix.T, SR, subtype="PCM_16")
        t = pretty_midi.PrettyMIDI(initial_tempo=float(r["bpm"]))
        inst = pretty_midi.Instrument(program=0, is_drum=True, name="truth")
        for n in notes:
            if start <= n.start < start + LENGTH:
                s = n.start - start + LEAD
                inst.notes.append(pretty_midi.Note(velocity=n.velocity, pitch=n.pitch, start=s, end=s + 0.05))
        t.instruments.append(inst)
        t.write(str(d / "truth.mid"))
        meta = {"groove": r["midi_filename"], "style": r["style"], "bpm": float(r["bpm"]), "window_start": round(start, 2),
                "hits": len(inst.notes), "slakh": tr, "acc_programs": progs, "drums_vs_acc_db": round(db, 2)}
        (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
        print(d.name, r["style"], r["bpm"], len(inst.notes), "hits", tr, round(db, 1), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
