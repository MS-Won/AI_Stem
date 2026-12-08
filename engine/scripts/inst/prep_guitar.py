"""기타 학습 데이터 풀기 (연구소 2026-12-09). 데이터는 engine/out/data/ (커밋 안 함).

    cd engine && .venv/Scripts/python scripts/inst/prep_guitar.py

라이선스(Zenodo 레코드 메타데이터 license.id 원문 확인, 2026-12-09): 모두 cc-by-4.0 → 학습 가능, 출처 표기 필요.
- GuitarSet (Zenodo 3371780) audio_mono-mic: 어쿠스틱 기타 실연 360곡(반주·솔로), 연주자 6명. 검증 = 연주자 05.
- Guitar-TECHS (Zenodo 14963133): 일렉 기타 3명. 앰프 마이크(micamp) + 다이렉트(directinput). 검증 = P3_music 10~12.
  다이렉트(DI)는 학습 때 idata에서 우리가 만든 간단한 앰프 흉내(드라이브·캐비닛 EQ)를 걸어 음색을 늘린다.
- EGFxSet (Zenodo 7044411): 스트랫 단음 × 이펙트. 단음을 이어 붙여 60초 '프레이즈'로 만든다(곡 모양 재료가 아니므로 비중 작게).
쓰지 않는 것: IDMT-SMT-Guitar(NC-ND), EGDB(원 라이선스 불명), SynthTab(NC).
출력: out/data/guitar_npy/<set>/<name>.npy (int16, (2, n), 44.1k) + guitar_npy/index.json [{set, file, split}]
"""
from __future__ import annotations

import json
import subprocess
import tempfile
import zipfile
from pathlib import Path

import numpy as np

ENGINE = Path(__file__).resolve().parents[2]
RAW = ENGINE / "out" / "data" / "guitar" / "raw"
OUT = ENGINE / "out" / "data" / "guitar_npy"
SR = 44100


def decode_bytes(b: bytes, suffix=".wav") -> np.ndarray:
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / f"a{suffix}"
        p.write_bytes(b)
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "s16le", "-ac", "2", "-ar", str(SR), "-"],
                           capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.int16).reshape(-1, 2).T.copy()


def wav_entries(zp: Path):
    z = zipfile.ZipFile(zp)
    return z, [i for i in z.infolist() if i.filename.lower().endswith(".wav") and "__MACOSX" not in i.filename]


def save(sub, name, x):
    d = OUT / sub
    d.mkdir(parents=True, exist_ok=True)
    np.save(d / f"{name}.npy", x)


def main():
    idx = []
    done = {}
    old = OUT / "index.json"
    if old.exists():
        for e in json.loads(old.read_text(encoding="utf-8")):
            done[e["file"]] = e
    # GuitarSet
    zp = RAW / "guitarset" / "audio_mono-mic.zip"
    if zp.exists():
        z, es = wav_entries(zp)
        for e in es:
            nm = Path(e.filename).stem
            f = f"gset/{nm}.npy"
            if not (OUT / f).exists():
                save("gset", nm, decode_bytes(z.read(e)))
            idx.append({"set": "gset", "file": f, "split": "val" if nm.startswith("05_") else "train"})
        print("gset", len(es), flush=True)
    # Guitar-TECHS
    for zp in sorted((RAW / "techs").glob("*.zip")):
        try:
            z, es = wav_entries(zp)
        except zipfile.BadZipFile:
            print("아직 받는 중", zp.name, flush=True)
            continue
        for e in es:
            p = Path(e.filename)
            kind = "techs_mic" if "micamp" in e.filename.lower() else ("techs_di" if "directinput" in e.filename.lower() else None)
            if kind is None:
                continue
            nm = f"{zp.stem}_{p.stem}"
            f = f"{kind}/{nm}.npy"
            if not (OUT / f).exists():
                x = decode_bytes(z.read(e))
                if x.shape[1] < SR:
                    continue
                save(kind, nm, x)
            val = zp.stem == "P3_music" and p.stem.split("_")[-1] in ("10", "11", "12")
            idx.append({"set": kind, "file": f, "split": "val" if val else "train"})
        print(zp.name, len(es), flush=True)
    # EGFxSet: 단음 이어 붙이기
    rng = np.random.default_rng(0)
    for zp in sorted((RAW / "egfx").glob("*.zip")):
        try:
            z, es = wav_entries(zp)
        except zipfile.BadZipFile:
            print("아직 받는 중", zp.name, flush=True)
            continue
        fx = zp.stem
        if (OUT / "egfx" / f"{fx}_00.npy").exists():
            idx += [{"set": "egfx", "file": f"egfx/{p.name}", "split": "train"} for p in sorted((OUT / "egfx").glob(f"{fx}_*.npy"))]
            continue
        notes = []
        for e in es:
            x = decode_bytes(z.read(e)).astype(np.float32)
            notes.append(x[:, : int(2.5 * SR)])
        rng.shuffle(notes)
        k = 0
        for i in range(0, len(notes), 40):
            buf = np.zeros((2, 62 * SR), np.float32)
            pos = 0
            for x in notes[i:i + 40]:
                if pos >= 60 * SR:
                    break
                L = min(x.shape[1], buf.shape[1] - pos)
                buf[:, pos:pos + L] += x[:, :L]
                pos += int(rng.uniform(0.15, 1.2) * SR)
            buf = buf[:, :pos]
            g = 0.5 * 32767 / max(np.abs(buf).max(), 1e-6)
            save("egfx", f"{fx}_{k:02d}", (buf * g).astype(np.int16))
            idx.append({"set": "egfx", "file": f"egfx/{fx}_{k:02d}.npy", "split": "train"})
            k += 1
        print(zp.name, len(es), "notes ->", k, flush=True)
    (OUT / "index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=0), encoding="utf-8")
    from collections import Counter
    print(Counter((e["set"], e["split"]) for e in idx), flush=True)


if __name__ == "__main__":
    main()
