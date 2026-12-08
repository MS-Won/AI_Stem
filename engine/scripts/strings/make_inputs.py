"""청취 구간 입력 만들기 (연구소 2026-12-08).

    cd engine && .venv/Scripts/python scripts/strings/make_inputs.py

- 모든 곡: 원곡 구간 orig.wav (inputs/<sid>/)
- 새 곡(s00, s20): 복구 MR(out/listening/<sid>/A_mr.wav) 구간 → htdemucs(지금 Stem 모델) → htdemucs_other.wav
운영 모델 파일은 읽기만(체크섬 확인 끔).
"""
from __future__ import annotations

import numpy as np

import sc
from mrengine.audio_io import load_audio  # noqa: E402


def main():
    for sid, (a, b) in sc.ALL_CLIPS.items():
        x = load_audio(sc.song_path(sid))
        sc.write(sc.INP / sid / "orig.wav", x[:, int(a * sc.SR):int(b * sc.SR)])
    from round2_build import free, no_checksum_sep, sep_all_stems
    raw = no_checksum_sep("htdemucs.yaml", sc.INP / "_work")
    for sid, (a, b) in sc.NEW_CLIPS.items():
        mr = sc.read(sc.ENGINE / "out" / "listening" / sid / "A_mr.wav")
        c = np.ascontiguousarray(mr[:, int(a * sc.SR):int(b * sc.SR)])
        sc.write(sc.INP / sid / "mr.wav", c)
        st = sep_all_stems(raw, c, sc.INP / "_work")
        for k, v in st.items():
            sc.write(sc.INP / sid / f"htdemucs_{k}.wav", v)
        print(sid, {k: round(float(10 * np.log10(np.mean(v ** 2) + 1e-12)), 1) for k, v in st.items()}, flush=True)
    free()


if __name__ == "__main__":
    main()
