"""외부 공개 현악 모델 시험 (연구소 2026-12-08). 라이선스 불명 → 비교(참고)용만.

    cd engine && .venv/Scripts/python scripts/strings/ext_models.py gilliaan|mega53 [--scan s00,s15,...]

- gilliaan: HF oulianov/BS-Roformer-BowedStrings-Duality (= MVSep 'Bowed Strings' BS-Roformer by gilliaan, 라이선스 표기 없음)
- mega53: ZFTurbo MSST 릴리스 v1.0.21 MVSep Mega 53 stems (저장소 MIT, 가중치 별도 표기 없음, 학습 데이터 비공개)
입력: s09·s16은 어젯밤과 같은 htdemucs 'other' 30초. --scan은 곡 전체 복구 MR(A_mr.wav)에서 현악 비율을 10초 창으로 잰다.
"""
from __future__ import annotations

import argparse
import json
import time

import numpy as np
import torch

import sc

EXT = sc.OUT / "ext"
MODELS = {
    "gilliaan": (EXT / "gilliaan" / "cfg.yaml", EXT / "gilliaan" / "model.ckpt", ["strings"]),
    "mega53": (EXT / "mega53" / "mega53.yaml", EXT / "mega53" / "mega53.ckpt", ["strings", "bowed_strings", "violin", "cello", "piano"]),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--scan", default="")
    ap.add_argument("--chunk", type=int, default=0)
    ap.add_argument("--frac", type=float, default=0.45)
    a = ap.parse_args()
    sc.cap_gpu(a.frac)
    cfg, ck, want = MODELS[a.model]
    m, inst, chunk = sc.load_bsr(cfg, ck)
    chunk = a.chunk or chunk
    m = m.cuda()
    log = {}
    torch.cuda.reset_peak_memory_stats()
    for sid in sc.ALL_CLIPS:
        x = sc.other_input(sid)
        t = time.time()
        y = sc.sep_chunked(m, x, chunk, len(inst))
        dt = time.time() - t
        e = lambda v: round(float(10 * np.log10(np.mean(v ** 2) + 1e-12)), 1)
        log[sid] = {"other_db": e(x), "sec": round(dt, 1)}
        for k in want:
            i = inst.index(k)
            sc.write(EXT / "out" / sid / f"{a.model}_{k}.wav", y[i])
            log[sid][k + "_db"] = e(y[i])
        print(sid, log[sid], flush=True)
    log["peak_gb"] = round(torch.cuda.max_memory_allocated() / 2**30, 2)
    if a.scan:
        si = inst.index("strings")
        for sid in a.scan.split(","):
            p = sc.ENGINE / "out" / "listening" / sid / "A_mr.wav"
            x = sc.read(p)
            y = sc.sep_chunked(m, x, chunk, len(inst))[si]
            w = 10 * sc.SR
            rows = []
            for s in range(0, x.shape[1] - w, w):
                ex = float(np.mean(x[:, s:s + w] ** 2)) + 1e-12
                ey = float(np.mean(y[:, s:s + w] ** 2)) + 1e-12
                rows.append((s // sc.SR, round(10 * np.log10(ey / ex), 1), round(10 * np.log10(ey), 1)))
            log.setdefault("scan", {})[sid] = rows
            top = sorted(rows, key=lambda r: -r[1])[:6]
            print(sid, "현악 비율 상위(시작초, 비율dB, 절대dB):", top, flush=True)
    (EXT / "out").mkdir(parents=True, exist_ok=True)
    (EXT / "out" / f"{a.model}_log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
