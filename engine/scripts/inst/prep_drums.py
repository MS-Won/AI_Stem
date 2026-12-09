"""실연 드럼 데이터 풀기 (연구소 2026-12-09, MR fullness 과제 mr1).

    cd engine && .venv/Scripts/python scripts/inst/prep_drums.py

- Groove MIDI Dataset v1.0.0 (Magenta, groove-v1.0.0.zip): 드러머 10명이 Roland TD-11 전자 드럼으로 연주한 실연(약 13.6시간),
  오디오(wav)는 연주를 그대로 TD-11 소리로 녹음한 것. 라이선스: 데이터셋 페이지 원문
  "The dataset is made available by Google LLC under a Creative Commons Attribution 4.0 International (CC BY 4.0) License." (2026-12-09 확인)
  → 학습 가능, 출처 표기 필요.
- 검증 = 원 데이터의 split 'test' 곡(info.csv), 나머지 학습.
출력: out/data/drums_npy/groove/<name>.npy (int16, (2, n), 44.1k) + drums_npy/index.json [{file, split, sec}]
"""
from __future__ import annotations

import csv
import io
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path

import numpy as np

ENGINE = Path(__file__).resolve().parents[2]
RAW = ENGINE / "out" / "data" / "drums" / "raw" / "groove-v1.0.0.zip"
OUT = ENGINE / "out" / "data" / "drums_npy"
SR = 44100


def main():
    z = zipfile.ZipFile(RAW)
    info = [n for n in z.namelist() if n.endswith("info.csv")][0]
    rows = list(csv.DictReader(io.StringIO(z.read(info).decode("utf-8"))))
    root = info.rsplit("/", 1)[0]
    (OUT / "groove").mkdir(parents=True, exist_ok=True)
    idx = []
    for r in rows:
        af = r.get("audio_filename") or ""
        if not af:
            continue
        dur = float(r.get("duration") or 0)
        if dur < 5:
            continue
        name = Path(af).stem.replace(" ", "_")
        f = OUT / "groove" / f"{name}.npy"
        if not f.exists():
            with tempfile.TemporaryDirectory() as td:
                p = Path(td) / "a.wav"
                p.write_bytes(z.read(f"{root}/{af}"))
                o = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "s16le", "-ac", "2", "-ar", str(SR), "-"],
                                   capture_output=True, check=True).stdout
            np.save(f, np.frombuffer(o, np.int16).reshape(-1, 2).T.copy())
        idx.append({"file": f"groove/{name}.npy", "split": "val" if r["split"] == "test" else "train", "sec": dur,
                    "style": r.get("style", "")})
    (OUT / "index.json").write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")
    from collections import Counter
    print(len(idx), Counter(e["split"] for e in idx), round(sum(e["sec"] for e in idx) / 3600, 1), "h", flush=True)


if __name__ == "__main__":
    main()
