"""separation-r2 클립별 숫자(참고용): 대역 유지(원곡 대비), 남은 보컬(Kim 재분리), 저역 급변 (연구소 2026-12-07).
    cd engine && .venv/Scripts/python scripts/round2_measure.py
완성 MR(finalize 전)에서 클립 ±5초를 잘라 잰다. 정답표 out/listening/2026-12-07-separation-r2_key.json 을 읽는다.
"""
import json
import sys
from pathlib import Path

import numpy as np

ENGINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ENGINE / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mrengine.audio_io import SR  # noqa: E402
from mrengine.spectral import stft  # noqa: E402
from round2_build import FULLDIR, KIM, LISTEN, ROUND, mix_of, no_checksum_sep  # noqa: E402
from separation_cut import BANDS, band_power, db, windowed  # noqa: E402
from sepbench2 import lowband_jumps  # noqa: E402


def main():
    from mrengine.separate import MODEL_DIR, AudioSeparatorBackend
    kim = AudioSeparatorBackend(KIM, MODEL_DIR, FULLDIR / "_work_m", _sep=no_checksum_sep(KIM, FULLDIR / "_work_m"))
    key = json.loads((LISTEN / f"{ROUND}_key.json").read_text(encoding="utf-8"))
    out = {}
    for k in key:
        sid, a, b = k["song"], k["start_s"], k["end_s"]
        cand = k["X"] if k["X"] != "NOW" else k["Y"]
        mix = mix_of(sid)
        s, e = int(max(0, a - 5) * SR), int(min(mix.shape[1] / SR, b + 5) * SR)
        m = mix[:, s:e]
        vk = np.load(LISTEN / sid / "stems_cache" / KIM / "vocals.npy", mmap_mode="r")[:, s:e]
        Wm = {bb: windowed(v) for bb, v in band_power(stft(m)).items()}
        Wv = sum(windowed(v) for v in band_power(stft(np.asarray(vk))).values())
        am = sum(Wm.values())
        t = np.arange(len(am)) * 0.1 + 0.2 + (s / SR)
        inside = (t >= a) & (t <= b)
        hv = inside & (db(Wv, am) > -10)
        row = {}
        for c in ["NOW", cand]:
            mr = np.load(FULLDIR / sid / f"{c}_final.npy", mmap_mode="r")[:, s:e]
            mr = np.asarray(mr)
            Wr = {bb: windowed(v) for bb, v in band_power(stft(mr)).items()}
            rv = kim.separate(mr).vocals
            Wrv = sum(windowed(v) for v in band_power(stft(rv)).values())
            row[c] = {"leak": float(db(Wrv[hv].sum(), am[hv].sum())),
                      **{f"ret_{bb}": float(db(Wr[bb][hv].sum(), Wm[bb][hv].sum())) for bb in ["bass", "mid", "up"]},
                      "jumps": lowband_jumps(mr, a - s / SR, b - s / SR), "jumps_mix": lowband_jumps(m, a - s / SR, b - s / SR)}
        out[k["clip"]] = {"song": sid, "cand": cand, **row}
        r0, r1 = row["NOW"], row[cand]
        print(f"{k['clip']} {sid} {cand:<4} | 유지 bass/mid/up NOW {r0['ret_bass']:5.1f} {r0['ret_mid']:5.1f} {r0['ret_up']:5.1f}  후보 {r1['ret_bass']:5.1f} {r1['ret_mid']:5.1f} {r1['ret_up']:5.1f}"
              f" | 남은 보컬 NOW {r0['leak']:6.1f} 후보 {r1['leak']:6.1f} | 저역 급변 NOW {r0['jumps']} 후보 {r1['jumps']} 원곡 {r0['jumps_mix']} | 보컬창 {hv.sum()/max(inside.sum(),1)*100:.0f}%", flush=True)
    (FULLDIR / "round2_measure.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
