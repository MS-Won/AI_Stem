"""밤샘 미세조정 데이터 풀기 (연구소 2026-12-07). pyarrow가 있는 별도 venv로 돌린다(엔진 venv는 건드리지 않음).

    <venv>/python scripts/overnight/extract_data.py
입력(커밋 안 함, engine/out/data/):
  slakh_hf/*.parquet   tvergho/slakh = Slakh2100 test split 30초 조각(원본 Zenodo 4599666, CC BY 4.0), 44.1k 모노
  vocalset/*.parquet   Bill13579/vocalset-mirror = VocalSet(원본 Zenodo 1442513, CC BY 4.0), 44.1k 모노
출력: engine/out/data/npy/{slakh,vocalset}/*.npy (int16) + index.json
"""
import io
import json
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf

D = Path(__file__).resolve().parents[2] / "out" / "data"
O = D / "npy"


def i16(x):
    return np.clip(np.round(x * 32767), -32768, 32767).astype(np.int16)


def slakh():
    o = O / "slakh"
    o.mkdir(parents=True, exist_ok=True)
    idx = {}
    for p in sorted((D / "slakh_hf").glob("*.parquet")):
        t = pq.ParquetFile(p)
        for g in range(t.num_row_groups):
            for r in t.read_row_group(g).to_pylist():
                tr = r["audio_dir"].split("/")[-2]
                x, sr = sf.read(io.BytesIO(r["audio"]["bytes"]), dtype="float32")
                assert sr == 44100
                f = f"{tr}_{r['stem_name']}.npy"
                np.save(o / f, i16(x))
                ent = idx.setdefault(tr, {"stems": []})
                ent["stems"].append(dict(file=f, inst_class=r["inst_class"], program=r["midi_program_name"]))
                if "mix" not in ent and r.get("stem_mix"):
                    y, _ = sf.read(io.BytesIO(r["stem_mix"]["bytes"]), dtype="float32")
                    ent["mix_probe_len"] = len(y)
    (o / "index.json").write_text(json.dumps(idx, indent=1), encoding="utf-8")
    print("slakh tracks", len(idx), "stems", sum(len(v["stems"]) for v in idx.values()))


def vocalset():
    o = O / "vocalset"
    o.mkdir(parents=True, exist_ok=True)
    idx = []
    for p in sorted((D / "vocalset").glob("*.parquet")):
        t = pq.ParquetFile(p)
        for g in range(t.num_row_groups):
            for r in t.read_row_group(g).to_pylist():
                name = Path(r["audio"]["path"]).stem
                x, sr = sf.read(io.BytesIO(r["audio"]["bytes"]), dtype="float32")
                if x.ndim > 1:
                    x = x.mean(axis=1)
                assert sr == 44100
                np.save(o / f"{name}.npy", i16(x))
                idx.append(dict(file=f"{name}.npy", singer=name.split("_")[0], len=len(x)))
    (o / "index.json").write_text(json.dumps(idx, indent=1), encoding="utf-8")
    print("vocalset clips", len(idx), "singers", len({i["singer"] for i in idx}), "hours", sum(i["len"] for i in idx) / 44100 / 3600)


if __name__ == "__main__":
    slakh()
    vocalset()
