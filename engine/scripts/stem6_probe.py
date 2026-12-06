"""'그 밖' 트랙에서 피아노·현악을 따로 뽑을 수 있는지 가능성 조사 (연구소 2026-12-07, 구현 X).

    cd engine && .venv/Scripts/python scripts/stem6_probe.py

지금 Stem 기능의 입력(복구 MR = out/listening/<sid>/a_final.npy)에서 곡마다 30초를 잘라
  htdemucs(지금 Stem 모델) / htdemucs_6s(piano·guitar 추가) / BS-Roformer-SW(6트랙)
로 나누고, 스템별 에너지 비율과 처리 시간·GPU 메모리를 잰다. 청취 파일은 out/research/stem6/<sid>/.
운영 모델 파일은 읽기만 한다(체크섬 확인 끔).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

ENGINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ENGINE / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mrengine.audio_io import SR, write_wav  # noqa: E402
from round2_build import free, no_checksum_sep, sep_all_stems  # noqa: E402

OUT = ENGINE / "out" / "research" / "stem6"
SONGS = {"s09": (10.0, 40.0), "s16": (190.0, 220.0)}  # 겟세마네 0:10~0:40, Nella fantasia 3:10~3:40 (htdemucs_6s로 훑어 피아노와 그 밖이 비슷한 크기로 섞인 곳)
MODELS = ["htdemucs.yaml", "htdemucs_6s.yaml", "BS-Roformer-SW.ckpt"]


def main():
    import torch
    log = {}
    clips = {}
    for sid, (a, b) in SONGS.items():
        x = np.load(ENGINE / "out" / "listening" / sid / "a_final.npy", mmap_mode="r")
        clips[sid] = np.ascontiguousarray(x[:, int(a * SR):int(b * SR)], dtype=np.float32)
        (OUT / sid).mkdir(parents=True, exist_ok=True)
        write_wav(OUT / sid / "00_input_MR.wav", np.clip(clips[sid], -1, 1))
    for m in MODELS:
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        raw = no_checksum_sep(m, OUT / "_work")
        tt = 0.0
        for sid, c in clips.items():
            t = time.time()
            st = sep_all_stems(raw, c, OUT / "_work")
            tt += time.time() - t
            tot = sum(float(np.sum(v ** 2)) for v in st.values())
            share = {k: round(10 * np.log10(max(float(np.sum(v ** 2)), 1e-20) / tot), 1) for k, v in st.items()}
            log.setdefault(sid, {})[m] = share
            tag = m.split(".")[0]
            for k, v in st.items():
                write_wav(OUT / sid / f"{tag}_{k}.wav", np.clip(v, -1, 1))
        log.setdefault("_perf", {})[m] = dict(sec_proc=round(tt, 1), sec_audio=round(sum(c.shape[1] for c in clips.values()) / SR, 1),
                                              torch_peak_gb=round(torch.cuda.max_memory_allocated() / 2**30, 2))
        print(m, log["_perf"][m], flush=True)
        del raw
        free()
    (OUT / "log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(log, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
