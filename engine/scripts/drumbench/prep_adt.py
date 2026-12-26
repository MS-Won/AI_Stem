"""드럼 채보 학습 데이터 만들기 (2026-12-26 연구). 모두 CC BY 4.0 / MIT 재료라 결과 가중치는 우리 것.
- Groove MIDI v1.0.0 train·validation split(CC BY 4.0): TD-11 실연 녹음 + 같은 연주 MIDI. test split은 시험지 전용이라 뺀다.
- 같은 MIDI를 MuseScore MS Basic.sf3(MIT) 드럼 세트 여러 개로 FluidSynth 렌더 → 음색 다양화(TD-11 한 세트만 배우지 않게).
- 반주(학습 때 드럼 트랙에 새어 든 소리 흉내): Slakh2100 조각의 드럼 아닌 트랙 합(CC BY 4.0). 시험지에 쓴 Slakh 곡은 뺀다.
출력(out/data/drums_adt, 22.05kHz 모노 int16):
  audio/<id>_td11.npy, audio/<id>_k<세트>.npy, labels/<id>.npy(float32 [시각, 분류, 세기]), acc/<곡>.npy, index.json
사용: out/venv_amt/Scripts/python scripts/drumbench/prep_adt.py <시험지 폴더> [세트 수/곡=2] [--shard i/n]
  (--shard: 곡을 n개로 나눠 i번째만 만든다. 병렬로 돌린 뒤 --shard 없이 한 번 더 돌리면 index.json을 쓴다)
"""
from __future__ import annotations
import csv
import io
import json
import random
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import librosa
import numpy as np
import pretty_midi
import soundfile as sf

ENGINE = Path(__file__).resolve().parents[2]
GROOVE = ENGINE / "out" / "data" / "drums" / "raw" / "groove-v1.0.0.zip"
SLAKH = ENGINE / "out" / "data" / "npy" / "slakh"
OUT = ENGINE / "out" / "data" / "drums_adt"
FLUIDSYNTH = ENGINE / "out" / "research" / "score_piano" / "dl_fluidsynth" / "fluidsynth-v2.6.4-win10-x64-cpp11" / "bin" / "fluidsynth.exe"
SOUNDFONT = Path(r"C:\Program Files\MuseScore 4\sound\MS Basic.sf3")
SR = 22050
KITS = [0, 1, 3, 5, 8, 10, 13, 16, 18, 24, 32, 34, 40]  # Standard·Room·Power·Electronic·Jazz·Brush
CLASSES = ["BD", "SD", "TT", "HH", "CY"]
GM_TO_CLASS = {35: 0, 36: 0, 37: 1, 38: 1, 39: 1, 40: 1, 41: 2, 43: 2, 45: 2, 47: 2, 48: 2, 50: 2, 58: 2,
               22: 3, 26: 3, 42: 3, 44: 3, 46: 3, 49: 4, 51: 4, 52: 4, 53: 4, 55: 4, 57: 4, 59: 4}
ROLAND_TO_GM = {22: 42, 26: 46, 58: 43, 59: 51}  # TD-11 전용 번호 → GM 드럼 세트에 있는 소리


def i16(x: np.ndarray) -> np.ndarray:
    return np.clip(np.round(x * 32767), -32768, 32767).astype(np.int16)


def save(f: Path, x: np.ndarray) -> None:
    """중간에 멈춰도 반쯤 쓴 파일이 남지 않게 임시 이름으로 쓰고 바꾼다."""
    t = f.with_name(f.stem + ".tmp.npy")
    np.save(t, x)
    t.replace(f)


GAP = 4.0  # 곡 사이 빈 시간(심벌 꼬리가 다음 곡에 새지 않게)
CHUNK_SEC = 1500  # FluidSynth 한 번에 소리 낼 길이(약 25분)


def kits_for(rid: str, per: int) -> list[int]:
    """곡마다 세트 고르기는 곡 번호로만 정한다(나눠 돌려도 같은 세트)."""
    return random.Random(int(rid) * 1000003 + 7).sample(KITS, per)


def render_many(kit: int, jobs: list[tuple[pretty_midi.PrettyMIDI, int, Path]]) -> None:
    """같은 세트의 여러 곡을 MIDI 하나로 이어 붙여 FluidSynth를 한 번만 부른다(사운드폰트 읽기에 매번 약 5초).
    곡마다 시작 시각을 알고 있으니 그 자리에서 잘라 저장한다."""
    out = pretty_midi.PrettyMIDI(initial_tempo=120)
    inst = pretty_midi.Instrument(program=kit, is_drum=True)
    offs, t = [], 0.5
    for pm, n, _ in jobs:
        offs.append(t)
        for i in pm.instruments:
            for x in i.notes:
                inst.notes.append(pretty_midi.Note(velocity=x.velocity, pitch=ROLAND_TO_GM.get(x.pitch, x.pitch),
                                                   start=t + x.start, end=t + x.start + 0.1))
        t += n / SR + GAP
    out.instruments.append(inst)
    with tempfile.TemporaryDirectory() as td:
        m, w = Path(td) / "a.mid", Path(td) / "a.wav"
        out.write(str(m))
        subprocess.run([str(FLUIDSYNTH), "-ni", "-q", "-g", "0.6", "-r", str(SR), "-F", str(w), str(SOUNDFONT), str(m)],
                       check=True, capture_output=True)
        y, sr = sf.read(w, dtype="float32", always_2d=True)
    y = y.mean(axis=1)
    for (_, n, dst), o in zip(jobs, offs):
        s0 = int(round(o * SR))
        seg = y[s0:s0 + n]
        save(dst, i16(np.pad(seg, (0, n - len(seg)))))


def main() -> int:
    exam = Path(sys.argv[1])
    per = int(sys.argv[2]) if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else 2
    shard = tuple(map(int, sys.argv[sys.argv.index("--shard") + 1].split("/"))) if "--shard" in sys.argv else None
    for sub in ("audio", "labels", "acc"):
        (OUT / sub).mkdir(parents=True, exist_ok=True)
    z = zipfile.ZipFile(GROOVE)
    info = [n for n in z.namelist() if n.endswith("info.csv")][0]
    root = info.rsplit("/", 1)[0]
    rows = list(csv.DictReader(io.StringIO(z.read(info).decode("utf-8"))))
    idx = []
    todo: dict[int, list] = {}
    for k, r in enumerate(rows):
        if r["split"] == "test" or not r["audio_filename"] or float(r["duration"]) < 4:
            continue
        rid = f"{k:04d}"
        if shard and k % shard[1] != shard[0]:
            continue
        lab = OUT / "labels" / f"{rid}.npy"
        pm = pretty_midi.PrettyMIDI(io.BytesIO(z.read(f"{root}/{r['midi_filename']}")))
        files = []
        td11 = OUT / "audio" / f"{rid}_td11.npy"
        if not td11.exists() or not lab.exists():
            x, sr = sf.read(io.BytesIO(z.read(f"{root}/{r['audio_filename']}")), dtype="float32", always_2d=True)
            y = librosa.resample(x.mean(axis=1), orig_sr=sr, target_sr=SR)
            save(td11, i16(y))
            hits = sorted((n.start, GM_TO_CLASS[n.pitch], n.velocity / 127) for i in pm.instruments for n in i.notes
                          if n.pitch in GM_TO_CLASS)
            save(lab, np.array(hits, np.float32).reshape(-1, 3))
        n = len(np.load(td11, mmap_mode="r"))
        files.append(td11.name)
        # 이미 있는 세트 소리는 그대로 쓰고(예전 실행분 포함), 모자라면 곡 번호로 정한 세트를 더 만든다
        have = sorted(f.name for f in (OUT / "audio").glob(f"{rid}_k*.npy") if ".tmp" not in f.name)
        for f in (OUT / "audio").glob(f"{rid}_k*.tmp.npy"):
            f.unlink()
        files += have
        for kit in kits_for(rid, per):
            if len(files) - 1 >= per:
                break
            f = OUT / "audio" / f"{rid}_k{kit}.npy"
            if f.name not in have:
                todo.setdefault(kit, []).append((pm, n, f))
                files.append(f.name)
        idx.append({"id": rid, "split": "val" if r["split"] == "validation" else "train", "sec": n / SR,
                    "style": r["style"], "beat_type": r["beat_type"], "files": files})
        if len(idx) % 100 == 0:
            print(len(idx), "곡 준비", flush=True)
    for kit, jobs in sorted(todo.items()):
        chunk, sec = [], 0.0
        for j in jobs:
            chunk.append(j)
            sec += j[1] / SR + GAP
            if sec >= CHUNK_SEC:
                render_many(kit, chunk)
                chunk, sec = [], 0.0
        if chunk:
            render_many(kit, chunk)
        print("세트", kit, len(jobs), "곡 소리 냄", flush=True)
    if shard:
        print("shard", shard, "끝", len(idx), "곡", flush=True)
        return 0
    # 반주: 시험지 Slakh 곡 제외
    used = {json.loads((d / "meta.json").read_text(encoding="utf-8"))["slakh"] for d in exam.iterdir() if (d / "meta.json").exists()}
    sl = json.loads((SLAKH / "index.json").read_text(encoding="utf-8"))
    acc = []
    for tr, ent in sorted(sl.items()):
        if tr in used:
            continue
        stems = [s for s in ent["stems"] if "drum" not in s["inst_class"].lower() and "percussive" not in s["inst_class"].lower()]
        if len(stems) < 2:
            continue
        f = OUT / "acc" / f"{tr}.npy"
        if not f.exists():
            ys = [np.load(SLAKH / s["file"]).astype(np.float32) / 32768 for s in stems]
            m = min(len(y) for y in ys)
            y = librosa.resample(sum(y[:m] for y in ys), orig_sr=44100, target_sr=SR)
            y = y / (np.max(np.abs(y)) + 1e-9) * 0.9
            save(f, i16(y))
        acc.append(f.name)
    (OUT / "index.json").write_text(json.dumps({"items": idx, "acc": acc, "sr": SR, "classes": CLASSES}, ensure_ascii=False), encoding="utf-8")
    from collections import Counter
    print("곡", len(idx), Counter(e["split"] for e in idx), round(sum(e["sec"] for e in idx) / 3600, 1), "h/버전,",
          "반주", len(acc), "(시험지 곡", len(used), "제외)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
