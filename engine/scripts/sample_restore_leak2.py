"""누출 2차 측정: Kim(지금 엔진 MR을 만든 모델이라 MR 속 보컬을 못 찾는 치우침)과 다른 모델 htdemucs의 vocals 스템으로.
    .venv/Scripts/python scripts/sample_restore_leak2.py            # 모든 case
case/metrics.json에 leak_demucs_now / leak_demucs_restored (보컬 있는 프레임에서 원곡 대비 dB, 대역별)를 더한다."""
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sample_restore as S  # noqa: E402
from sample_restore_prep import ENGINE, OUT  # noqa: E402

_SEP = None


def demucs_vocals(x: np.ndarray) -> np.ndarray:
    global _SEP
    import soundfile as sf
    from audio_separator.separator import Separator
    from mrengine.audio_io import fit_length
    w = OUT / "_work_leak2"
    w.mkdir(parents=True, exist_ok=True)
    if _SEP is None:
        _SEP = Separator(model_file_dir=str(ENGINE / "models"), output_dir=str(w), output_format="WAV",
                         normalization_threshold=1.0, sample_rate=S.SR, log_level=30)
        _SEP._model_checksums = {}  # 운영 모델을 지우지 않게
        _SEP.load_model("htdemucs.yaml")
    inp = w / "input.wav"
    p = max(1.0, float(np.abs(x).max()) / 0.9)
    sf.write(str(inp), (x / p).T, S.SR, subtype="FLOAT")
    v = None
    for o in _SEP.separate(str(inp)):
        pth = Path(o) if Path(o).is_absolute() else w / o
        if re.search(r"_\(vocals\)_", pth.name, re.I):
            y, _ = sf.read(str(pth), dtype="float32", always_2d=True)
            v = fit_length(y.T * p, x.shape[1])
        pth.unlink(missing_ok=True)
    inp.unlink(missing_ok=True)
    return v


def leak(v, mix, voc_case):
    vr = S.vocal_ratio_db(voc_case, mix) if voc_case is not None else None
    fr, fm = S.frame_rms(v), S.frame_rms(mix)
    n = min(len(fr), len(fm))
    m = (vr[:n] > -20) if vr is not None else np.ones(n, bool)
    if m.sum() < 5:
        m = np.ones(n, bool)
    out = {"all": round(float(20 * np.log10(np.sqrt(np.mean(fr[:n][m] ** 2)) / np.sqrt(np.mean(fm[:n][m] ** 2)) + 1e-12)), 1)}
    for b in ("bass", "mid", "up"):
        out[b] = round(S.band_energy_db(v, *S.BANDS[b]) - S.band_energy_db(mix, *S.BANDS[b]), 1)
    return out


def main():
    for mf in sorted(OUT.glob("*/*/metrics.json")):
        d = mf.parent
        m = json.loads(mf.read_text(encoding="utf-8"))
        if "leak_demucs_restored" in m and "--force" not in sys.argv:
            continue
        mix = np.load(d / "mix.npy")
        sid = d.parent.name
        c0 = max(0, int((m["t0"] - 1.0) * S.SR))
        voc = S.load_cached(sid, "vocals")[:, c0:c0 + mix.shape[1]]
        m["leak_demucs_now"] = leak(demucs_vocals(np.load(d / "now.npy")), mix, voc)
        m["leak_demucs_restored"] = leak(demucs_vocals(np.load(d / "restored.npy")), mix, voc)
        mf.write_text(json.dumps(m, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
        print("LEAK2", d.relative_to(OUT), m["leak_demucs_now"], "->", m["leak_demucs_restored"],
              "| kim", m.get("leak_now", {}).get("all"), "->", m.get("leak_restored", {}).get("all"), flush=True)


if __name__ == "__main__":
    main()
