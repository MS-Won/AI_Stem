"""재연주 실험 1단계: 곡 전체 MR을 악기별로 나누기 (연구소 2026-12-09, 연구 전용).

    cd engine && .venv/Scripts/python scripts/resynth/sep_full.py s00 s09

입력 = 운영 엔진이 이미 만든 복구 MR(out/listening/<sid>/A_mr.wav, 곡 enqueue 안 함).
- htdemucs(지금 Stem 4트랙 모델) → other → str5(현악 연구 모델) = strings
- htdemucs_6s(연구용, 운영 미사용) → piano, guitar
출력: out/research/resynth/<sid>/{mr,orig,strings,piano,guitar,ht_other,ht6_other,vocals_est}.wav
운영 모델 파일은 읽기만(체크섬 끔). GPU 상한 0.45.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "strings"))
import sc  # noqa: E402

OUT = sc.ENGINE / "out" / "research" / "resynth"


def main():
    sc.cap_gpu(0.45)
    from mrengine.audio_io import load_audio
    from round2_build import free, no_checksum_sep, sep_all_stems
    sids = sys.argv[1:]
    for sid in sids:
        d = OUT / sid
        mr = sc.read(sc.ENGINE / "out" / "listening" / sid / "A_mr.wav")
        orig = load_audio(sc.song_path(sid))
        n = min(mr.shape[1], orig.shape[1])
        sc.write(d / "mr.wav", mr[:, :n])
        sc.write(d / "orig.wav", orig[:, :n])
        sc.write(d / "vocals_est.wav", orig[:, :n] - mr[:, :n])
    for model, keys in (("htdemucs.yaml", {"other": "ht_other"}),
                        ("htdemucs_6s.yaml", {"piano": "piano", "guitar": "guitar", "other": "ht6_other", "bass": "bass"})):
        raw = no_checksum_sep(model, OUT / "_work")
        for sid in sids:
            mr = sc.read(OUT / sid / "mr.wav")
            st = sep_all_stems(raw, mr, OUT / "_work")
            for k, nm in keys.items():
                sc.write(OUT / sid / f"{nm}.wav", st[k])
            print(sid, model, {k: round(float(10 * np.log10(np.mean(v ** 2) + 1e-12)), 1) for k, v in st.items()}, flush=True)
        del raw
        free()
    from eval_strings import runner
    f, m = runner("ckpt:models/research_ft/str5/keep_14000.pt")
    for sid in sids:
        x = sc.read(OUT / sid / "ht_other.wav")
        y = f(x)
        sc.write(OUT / sid / "strings.wav", y)
        print(sid, "strings", round(float(10 * np.log10(np.mean(y ** 2) + 1e-12)), 1), flush=True)


if __name__ == "__main__":
    main()
