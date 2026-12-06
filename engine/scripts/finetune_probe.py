"""Kim Mel-Band RoFormer 미세조정 메모리·속도 시험 (연구소 2026-12-07, 갈래 C 타당성, 학습 아님).

    cd engine && .venv/Scripts/python scripts/finetune_probe.py --chunk-s 3 --steps 20

운영 워커와 GPU를 같이 쓴다(워커 안 끔). 가중치는 engine/models/의 Kim을 '읽기만' 한다(torch.load, 저장 안 함).
무작위 입력으로 학습 한 스텝(순전파 + 손실 + 역전파 + AdamW 갱신)의 시간과 torch 최대 메모리를 잰다.
조건: 배치 1, fp16 autocast, --ckpt면 그래디언트 체크포인팅(구현의 use_torch_checkpoint).
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import torch
import yaml

ENGINE = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunk-s", type=float, default=3.0)
    ap.add_argument("--steps", type=int, default=20)
    ap.add_argument("--ckpt", action="store_true", help="그래디언트 체크포인팅(use_torch_checkpoint)")
    ap.add_argument("--freeze", type=int, default=0, help="앞쪽 transformer 층 몇 개를 얼릴지")
    ap.add_argument("--mem-frac", type=float, default=0.4, help="이 프로세스 GPU 메모리 상한(운영 워커 보호, 12GB의 40% = 4.8GB)")
    a = ap.parse_args()
    torch.cuda.set_per_process_memory_fraction(a.mem_frac)
    from audio_separator.separator.uvr_lib_v5.roformer.mel_band_roformer import MelBandRoformer

    class Loader(yaml.SafeLoader):
        pass
    Loader.add_constructor("tag:yaml.org,2002:python/tuple", lambda l, n: tuple(l.construct_sequence(n)))
    cfg = yaml.load((ENGINE / "models" / "vocals_mel_band_roformer.yaml").read_text(), Loader=Loader)["model"]
    model = MelBandRoformer(**cfg, use_torch_checkpoint=a.ckpt)
    sd = torch.load(ENGINE / "models" / "vocals_mel_band_roformer.ckpt", map_location="cpu", weights_only=False)
    model.load_state_dict(sd.get("state_dict", sd) if isinstance(sd, dict) else sd, strict=False)
    nparam = sum(p.numel() for p in model.parameters())
    if a.freeze:
        for p in model.band_split.parameters():  # 앞단도 얼려야 얼린 층의 활성값을 저장하지 않는다
            p.requires_grad = False
        for i, layer in enumerate(model.layers):
            if i < a.freeze:
                for p in layer.parameters():
                    p.requires_grad = False
    model = model.cuda().train()
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=1e-5)
    scaler = torch.amp.GradScaler("cuda")
    n = int(a.chunk_s * 44100)
    torch.cuda.reset_peak_memory_stats()
    times = []
    try:
        run(model, opt, scaler, n, a, times)
    except torch.OutOfMemoryError:
        print(f"OOM (상한 {a.mem_frac*12:.1f}GB) chunk {a.chunk_s}s ckpt {a.ckpt} freeze {a.freeze}", flush=True)
        return
    st = sorted(times[2:]) or times
    print(f"params {nparam/1e6:.0f}M, chunk {a.chunk_s}s, ckpt {a.ckpt}, freeze {a.freeze}: step median {st[len(st)//2]:.2f}s, "
          f"peak {torch.cuda.max_memory_allocated()/2**30:.2f}GB", flush=True)


def run(model, opt, scaler, n, a, times):
    for i in range(a.steps):
        mix = torch.randn(1, 2, n, device="cuda") * 0.1
        tgt = torch.randn(1, 2, n, device="cuda") * 0.05
        torch.cuda.synchronize()
        t = time.time()
        with torch.autocast("cuda", dtype=torch.float16):
            loss = model(mix, target=tgt)
            if isinstance(loss, tuple):
                loss = loss[0]
        opt.zero_grad(set_to_none=True)
        scaler.scale(loss).backward()
        scaler.step(opt)
        scaler.update()
        torch.cuda.synchronize()
        times.append(time.time() - t)


if __name__ == "__main__":
    main()
