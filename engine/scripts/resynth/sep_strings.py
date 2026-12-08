"""11번(원곡 현악으로 빈 구간 채우기) 준비 + 비용 측정 (연구소 2026-12-09, 연구 전용).

    cd engine && .venv/Scripts/python scripts/resynth/sep_strings.py s16 s20 s02 s10 s15

곡마다 MR(운영 엔진 결과 A_mr.wav, enqueue 안 함)과 원곡에 각각
htdemucs(지금 Stem 모델) → other → str5(현악 연구 모델)를 돌린다.
단계별 GPU 시간(동기화한 벽시계)과 VRAM 최대(torch max_memory_allocated / reserved)를 cost.json에 남긴다.
원곡 str5는 htdemucs 없이 바로 돌린 것도 시간만 잰다(줄이는 방법 후보).
출력: out/research/resynth/<sid>/{mr,orig,vocals_est,ht_other,strings,orig_ht_other,orig_strings}.wav, cost.json
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "strings"))
import sc  # noqa: E402

OUT = sc.ENGINE / "out" / "research" / "resynth"


def main():
    import torch
    sc.cap_gpu(0.45)
    from mrengine.audio_io import load_audio
    from round2_build import free, no_checksum_sep, sep_all_stems
    sids = sys.argv[1:]
    cost = {sid: {} for sid in sids}
    for sid in sids:
        d = OUT / sid
        mr = sc.read(sc.ENGINE / "out" / "listening" / sid / "A_mr.wav")
        orig = load_audio(sc.song_path(sid))
        n = min(mr.shape[1], orig.shape[1])
        sc.write(d / "mr.wav", mr[:, :n])
        sc.write(d / "orig.wav", orig[:, :n])
        sc.write(d / "vocals_est.wav", orig[:, :n] - mr[:, :n])
        cost[sid]["dur_s"] = round(n / sc.SR, 1)

    def stage(name, sid, fn):
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
        t = time.perf_counter()
        r = fn()
        torch.cuda.synchronize()
        cost[sid][name] = {"sec": round(time.perf_counter() - t, 2),
                           "vram_alloc_gb": round(torch.cuda.max_memory_allocated() / 1e9, 2),
                           "vram_reserved_gb": round(torch.cuda.max_memory_reserved() / 1e9, 2)}
        print(sid, name, cost[sid][name], flush=True)
        return r

    t = time.perf_counter()
    raw = no_checksum_sep("htdemucs.yaml", OUT / "_work")
    load_ht = round(time.perf_counter() - t, 2)
    for sid in sids:
        d = OUT / sid
        cost[sid]["load_htdemucs_sec"] = load_ht
        for src, key in (("mr", "ht_other"), ("orig", "orig_ht_other")):
            x = sc.read(d / f"{src}.wav")
            st = stage(f"htdemucs_{src}", sid, lambda: sep_all_stems(raw, x, OUT / "_work"))
            sc.write(d / f"{key}.wav", st["other"])
    del raw
    free()
    from eval_strings import runner
    t = time.perf_counter()
    f, m = runner("ckpt:models/research_ft/str5/keep_14000.pt")
    load_s5 = round(time.perf_counter() - t, 2)
    for sid in sids:
        d = OUT / sid
        cost[sid]["load_str5_sec"] = load_s5
        for src, key in (("ht_other", "strings"), ("orig_ht_other", "orig_strings")):
            x = sc.read(d / f"{src}.wav")
            y = stage(f"str5_{src}", sid, lambda: f(x))
            sc.write(d / f"{key}.wav", y)
        x = sc.read(d / "orig.wav")
        stage("str5_orig_direct(시간만)", sid, lambda: f(x))
        (d / "cost.json").write_text(json.dumps(cost[sid], ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
