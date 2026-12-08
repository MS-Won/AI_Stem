"""현악 학습·평가 데이터 풀기 (연구소 2026-12-08). 데이터·결과는 engine/out/data/ (커밋 안 함).

    cd engine && .venv/Scripts/python scripts/strings/prep_data.py musopen|ensembleset|phenicx

학습 가능(상업 OK)
- musopen: Musopen Kickstarter DVD(lossless) 중 현악 4중주 10곡(=현악만 있는 실연 녹음)과 슈베르트 피아노 소나타(=피아노만).
  archive.org musopen-lossless-dvd, Public Domain Mark 1.0 ("purchase and release music to the public domain").
- ensembleset: EnsembleSet Mix_1 (Cadenza CAD2, Zenodo 14335552, CC BY 4.0). Spitfire BBC SO로 렌더한 실내악 스템.
- piano2: Musopen Chopin 전곡(archive.org musopen-chopin, CC0 1.0) + Goldberg 변주곡(Kickstarter DVD, PD Mark). 피아노 '나머지'.
- musopen_orch: Musopen 오케스트라 세션 스팟 마이크(Figaro = CC0, Magic Flute 서곡 = Public Domain Mark). 같은 시각의 현악/관악.
평가만(비상업)
- phenicx: PHENICX-Anechoic(Aalto 무향실 오케스트라 파트별 녹음) Readme: CC BY-NC-SA 3.0, 음원 권리는 Aalto → 학습에 안 씀.
출력: out/data/strings_npy/<set>/<name>.npy (int16, (2, n), 44.1k) + index.json
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ENGINE = Path(__file__).resolve().parents[2]
DATA = ENGINE / "out" / "data"
OUT = DATA / "strings_npy"
SR = 44100


def decode(p: Path, mono_ok=False) -> np.ndarray:
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "s16le", "-ac", "2", "-ar", str(SR), "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.int16).reshape(-1, 2).T.copy()


def save(sub, name, x: np.ndarray):
    d = OUT / sub
    d.mkdir(parents=True, exist_ok=True)
    np.save(d / f"{name}.npy", x)


def musopen():
    L = json.loads((DATA / "musopen" / "list.json").read_text(encoding="utf-8"))
    idx = []
    for i, x in enumerate(L):
        n = x["name"]
        if "Goldberg" in n or "/._" in n:
            continue
        kind = "q" if "String Quartets" in n else "p"
        f = DATA / "musopen" / "m4a" / f"{i:03d}_{kind}.m4a"
        if not f.exists() or f.stat().st_size < 100000:
            print("없음/실패", i, n, flush=True)
            continue
        name = f"{kind}{i:03d}"
        if not (OUT / "musopen" / f"{name}.npy").exists():
            save("musopen", name, decode(f))
        piece = n.split("/")[-2]
        # 검증용으로 뺄 곡: 4중주 = Mozart K421, 피아노 = 소나타 D. 958
        val = ("K421" in n) or ("D. 958" in n)
        idx.append({"file": f"{name}.npy", "kind": "strings" if kind == "q" else "piano", "piece": piece,
                    "title": n.split("/")[-1], "split": "val" if val else "train"})
    (OUT / "musopen" / "index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=0), encoding="utf-8")
    print("musopen", len(idx), flush=True)


STR_NAMES = ("violin", "viola", "cello", "contrabass", "double", "bass")


def ensembleset():
    import zipfile
    meta = json.loads((DATA / "ensembleset" / "EnsembleSet.json").read_text(encoding="utf-8"))
    z = zipfile.ZipFile(DATA / "ensembleset" / "EnsembleSet_Mix_1.zip")
    names = {Path(n).as_posix(): n for n in z.namelist()}
    tmp = DATA / "ensembleset" / "_tmp"
    tmp.mkdir(exist_ok=True)
    idx = []
    for k, m in meta.items():
        stems = []
        for sp in m["stems_path"]:
            hit = [n for n in names if n.endswith(sp)]
            if not hit:
                continue
            inst = Path(sp).stem
            name = f"{k}__{inst}".replace(" ", "_")
            if not (OUT / "ensembleset" / f"{name}.npy").exists():
                t = tmp / "a.flac"
                t.write_bytes(z.read(names[hit[0]]))
                save("ensembleset", name, decode(t))
            low = inst.lower()
            stems.append({"file": f"{name}.npy", "inst": inst, "strings": any(s in low for s in STR_NAMES)})
        if stems:
            idx.append({"track": k, "set": m.get("set"), "stems": stems})
            print(k, m.get("set"), [s["inst"] for s in stems], flush=True)
    (OUT / "ensembleset" / "index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=0), encoding="utf-8")


def phenicx():
    root = DATA / "phenicx" / "PHENICX-Anechoic" / "audio"
    idx = []
    for piece in sorted(p for p in root.iterdir() if p.is_dir()):
        S = O = None
        for w in sorted(piece.glob("*.wav")):
            x = decode(w).astype(np.float32)
            isstr = any(s in w.stem.lower() for s in ("violin", "viola", "cello", "doublebass"))
            if isstr:
                S = x if S is None else _add(S, x)
            else:
                O = x if O is None else _add(O, x)
        g = 0.5 * 32767 / max(np.abs(S).max(), np.abs(O).max(), np.abs(S + O[:, :S.shape[1]] if O.shape[1] >= S.shape[1] else S).max())
        save("phenicx", f"{piece.name}_strings", (S * g).astype(np.int16))
        save("phenicx", f"{piece.name}_other", (O * g).astype(np.int16))
        idx.append(piece.name)
        print(piece.name, S.shape, O.shape, flush=True)
    (OUT / "phenicx" / "index.json").write_text(json.dumps(idx), encoding="utf-8")


def _add(a, b):
    n = max(a.shape[1], b.shape[1])
    out = np.zeros((2, n), np.float32)
    out[:, :a.shape[1]] += a
    out[:, :b.shape[1]] += b
    return out


ORCH_STR = ("1st_violin", "2nd_violin", "viola", "celli", "db_")
# 무대 배치(대략): 1st vn 왼쪽, 2nd vn 왼쪽 안, viola 오른쪽 안, celli 오른쪽, DB 오른쪽 끝, 관악은 가운데 뒤
ORCH_PAN = {"1st_violin": 0.15, "2nd_violin": 0.35, "viola": 0.6, "celli": 0.75, "db_": 0.85}


def musopen_orch():
    """Musopen 오케스트라 세션 스팟 마이크(Figaro CC0, Magic Flute PD Mark) → 테이크별 현악/관악 스테레오.
    스팟 마이크라 다른 파트 소리가 조금 섞인다(블리드). 96k 24bit 모노 → 44.1k."""
    import math
    import re
    L = json.loads((DATA / "musopen_orch" / "list.json").read_text(encoding="utf-8"))
    takes = {}
    for x in L:
        f = DATA / "musopen_orch" / "wav" / f"{x['set']}__{x['name'].replace(' ', '_')}"
        if not f.exists() or f.stat().st_size < x["size"]:
            continue
        takes.setdefault((x["set"], x["size"]), []).append(f)
    idx = []
    for (st, size), fs in sorted(takes.items()):
        S = O = None
        for f in fs:
            r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                               capture_output=True, check=True)
            x = np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32767
            nm = f.name.split("__", 1)[1].lower()
            key = next((k for k in ORCH_STR if nm.startswith(k)), None)
            if nm.endswith("_l.wav"):
                th = 0.1
            elif nm.endswith("_r.wav"):
                th = 0.9
            else:
                th = ORCH_PAN.get(key, 0.5)
            y = np.stack([x * math.cos(th * math.pi / 2), x * math.sin(th * math.pi / 2)])
            if key:
                S = y if S is None else _add(S, y)
            else:
                O = y if O is None else _add(O, y)
        n = min(S.shape[1], O.shape[1])
        g = 0.5 * 32767 / max(np.abs(S).max(), np.abs(O).max())
        name = f"{st}_{size}"
        save("musopen_orch", f"{name}_strings", (S[:, :n] * g).astype(np.int16))
        save("musopen_orch", f"{name}_other", (O[:, :n] * g).astype(np.int16))
        idx.append({"name": name, "sec": n / SR, "n_files": len(fs)})
        print(name, round(n / SR), len(fs), flush=True)
    (OUT / "musopen_orch" / "index.json").write_text(json.dumps(idx), encoding="utf-8")


def piano2():
    """Musopen Chopin 전곡(CC0) + Goldberg(Kickstarter DVD, PD Mark) 피아노 → 학습용 '나머지'."""
    meta = json.loads((DATA / "musopen_piano" / "meta.json").read_text(encoding="utf-8"))
    out = []
    for i, m in enumerate(meta):
        if not m["ok"]:
            continue
        name = f"{m['set']}_{i:03d}"
        if not (OUT / "piano2" / f"{name}.npy").exists():
            save("piano2", name, decode(DATA / "musopen_piano" / m["file"]))
        out.append(f"{name}.npy")
    (OUT / "piano2" / "index.json").write_text(json.dumps(out), encoding="utf-8")
    print("piano2", len(out), flush=True)


if __name__ == "__main__":
    {"musopen": musopen, "ensembleset": ensembleset, "phenicx": phenicx, "musopen_orch": musopen_orch, "piano2": piano2}[sys.argv[1]]()
