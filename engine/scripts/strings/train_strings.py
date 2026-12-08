"""현악 분리 학습 2판 (연구소 2026-12-08). 운영 워커와 GPU를 나눠 쓴다(메모리 상한).

    cd engine && .venv/Scripts/python scripts/strings/train_strings.py --run str2 --init models/research_ft/str1/step_03000.pt

- 시작 가중치: 어젯밤 str1(= Kim Mel-RoFormer(MIT)에서 현악으로 미세조정) 또는 Kim 원본.
- 데이터: sdata.make (진짜 현악·피아노 섞음, Slakh 정답 정정, 목소리 누출 대비)
- 손실: 모델 내장(L1 + 다해상도 STFT). 목표 = 현악.
- 안전: 상한 --frac(기본 0.5 = 6GB), NaN/폭주 3번 연속이면 마지막 체크포인트로, --save-every 스텝(약 20~30분)마다 저장.
저장: engine/models/research_ft/<run>/step_XXXXX.pt (커밋 안 함, 운영 모델 파일은 안 건드림)
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sdata as D  # noqa: E402
import ft_common as F  # noqa: E402

OUTROOT = F.ENGINE / "models" / "research_ft"


class Synth(torch.utils.data.IterableDataset):
    def __init__(self, n, seed, orch_p=0.0, o_rev=0.0, pdom=0.0, wind=0.0):
        self.n, self.seed, self.orch_p, self.o_rev, self.pdom, self.wind = n, seed, orch_p, o_rev, pdom, wind

    def __iter__(self):
        wi = torch.utils.data.get_worker_info()
        rng = np.random.default_rng(self.seed + (wi.id if wi else 0) * 7919 + int(time.time()) % 100000)
        D.ORCH_P, D.O_REVERB_P, D.PIANO_DOM_P, D.WIND_P = self.orch_p, self.o_rev, self.pdom, self.wind  # 워커 프로세스(Windows spawn)에도 전달
        P = D.Pools("train")
        while True:
            M, S, _ = D.make(P, self.n, rng)
            yield torch.from_numpy(M), torch.from_numpy(S)


def val_set(n, count=32, seed=1234):
    rng = np.random.default_rng(seed)
    P = D.Pools("val")
    return [D.make(P, n, rng)[:2] for _ in range(count)]


@torch.no_grad()
def evaluate(model, vs):
    sd = []
    model.eval()
    for M, S in vs:
        if D.rms(S) < 1e-4:
            continue
        with torch.autocast("cuda", dtype=torch.float16):
            s = model(torch.from_numpy(M[None]).cuda()).float().cpu().numpy()[0]
        if s.ndim == 3:
            s = s[0]
        sd.append(10 * np.log10(np.sum(S ** 2) / max(np.sum((s - S) ** 2), 1e-12)))
    model.train()
    return {"sdr": float(np.mean(sd)), "sdr_med": float(np.median(sd))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="str2")
    ap.add_argument("--init", default="")
    ap.add_argument("--resume", default="")
    ap.add_argument("--steps", type=int, default=12000)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--freeze", type=int, default=4)
    ap.add_argument("--chunk-s", type=float, default=4.0)
    ap.add_argument("--save-every", type=int, default=1500)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--frac", type=float, default=0.5)
    ap.add_argument("--stop-at", default="")
    ap.add_argument("--opt", default="adamw", choices=["adamw", "adafactor"])
    ap.add_argument("--orch-p", type=float, default=0.0, help="Musopen 오케스트라 스팟 마이크 비율(str3)")
    ap.add_argument("--o-reverb-p", type=float, default=0.0, help="나머지(피아노 등)에 긴 잔향을 거는 비율(str4)")
    ap.add_argument("--piano-dom-p", type=float, default=0.0, help="피아노 주인 + 작은 현악 비율(str5)")
    ap.add_argument("--wind-p", type=float, default=0.0, help="나머지에 관악 단독(str5)")
    ap.add_argument("--probe", type=int, default=0, help="N 스텝만 돌려 메모리·속도만 잼")
    a = ap.parse_args()
    torch.cuda.set_per_process_memory_fraction(a.frac, 0)
    D.ORCH_P = a.orch_p
    D.O_REVERB_P = a.o_reverb_p
    D.PIANO_DOM_P = a.piano_dom_p
    D.WIND_P = a.wind_p
    out = OUTROOT / a.run
    out.mkdir(parents=True, exist_ok=True)
    n = int(a.chunk_s * F.SR)
    model = F.build_model()
    step0 = 0
    ck = None
    if a.init:
        model.load_state_dict(torch.load(a.init, map_location="cpu", weights_only=False)["model"])
    if a.resume:
        ck = torch.load(a.resume, map_location="cpu", weights_only=False)
        model.load_state_dict(ck["model"])
        step0 = ck["step"]
    F.freeze_front(model, a.freeze)
    model = model.cuda().train()
    params = [p for p in model.parameters() if p.requires_grad]
    if a.opt == "adafactor":  # 상태 메모리가 작다(마스크 추정기 2억 개 매개변수 → AdamW는 상태만 1.6GB)
        opt = torch.optim.Adafactor(params, lr=a.lr, weight_decay=0.0)
    else:
        opt = torch.optim.AdamW(params, lr=a.lr, weight_decay=0.0)
    if ck is not None and "opt" in ck:
        opt.load_state_dict(ck["opt"])
    scaler = torch.amp.GradScaler("cuda")
    sched = lambda s: min(1.0, (s + 1) / 300) * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * min(s, a.steps) / a.steps)))
    dl = torch.utils.data.DataLoader(Synth(n, 42 + step0, a.orch_p, a.o_reverb_p, a.piano_dom_p, a.wind_p), batch_size=1, num_workers=a.workers,
                                     persistent_workers=True, prefetch_factor=4)
    vs = None if a.probe else val_set(10 * F.SR)
    log = open(out / "log.jsonl", "a", encoding="utf-8")
    if vs is not None and step0 == 0:
        v = evaluate(model, vs)
        log.write(json.dumps({"step": 0, "val": v}) + "\n")
        log.flush()
        print("val step 0", v, flush=True)
    last_ck, bad, losses, t0 = (Path(a.resume) if a.resume else None), 0, [], time.time()

    def save(step):
        nonlocal last_ck
        p = out / f"step_{step:05d}.pt"
        torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "step": step}, p)
        last_ck = p
        for old in sorted(out.glob("step_*.pt"))[:-3]:
            old.unlink()

    it = iter(dl)
    step = step0
    torch.cuda.reset_peak_memory_stats()
    while step < a.steps:
        M, S = next(it)
        M, S = M.cuda(non_blocking=True), S.cuda(non_blocking=True)
        for g in opt.param_groups:
            g["lr"] = a.lr * sched(step)
        with torch.autocast("cuda", dtype=torch.float16):
            loss = model(M, target=S)
            if isinstance(loss, tuple):
                loss = loss[0]
        lv = float(loss.detach())
        med = float(np.median(losses[-200:])) if len(losses) > 50 else None
        if not math.isfinite(lv) or (med is not None and lv > 20 * med):
            bad += 1
            opt.zero_grad(set_to_none=True)
            print(f"step {step} 손실 이상 {lv} ({bad})", flush=True)
            if bad >= 3 and last_ck is not None:
                c = torch.load(last_ck, map_location="cpu", weights_only=False)
                model.load_state_dict(c["model"])
                opt.load_state_dict(c["opt"])
                step = c["step"]
                bad = 0
                print("마지막 체크포인트로 되돌림", last_ck, flush=True)
            continue
        bad = 0
        losses.append(lv)
        opt.zero_grad(set_to_none=True)
        scaler.scale(loss).backward()
        scaler.unscale_(opt)
        gn = torch.nn.utils.clip_grad_norm_(params, 1.0)
        if not torch.isfinite(gn):
            opt.zero_grad(set_to_none=True)
            scaler.update()
            continue
        scaler.step(opt)
        scaler.update()
        step += 1
        if a.probe and step - step0 >= a.probe:
            print(f"PROBE peak {torch.cuda.max_memory_allocated()/2**30:.2f}GB {(time.time()-t0)/a.probe:.2f}s/step", flush=True)
            return
        if step % 100 == 0:
            print(f"step {step} loss {np.mean(losses[-100:]):.4f} lr {a.lr*sched(step):.2e} {(time.time()-t0)/max(step-step0,1):.2f}s/step "
                  f"peak {torch.cuda.max_memory_allocated()/2**30:.2f}GB", flush=True)
        stop = a.stop_at and time.strftime("%H:%M") >= a.stop_at
        if step % a.save_every == 0 or step == a.steps or stop:
            save(step)
            v = evaluate(model, vs)
            log.write(json.dumps({"step": step, "loss": float(np.mean(losses[-a.save_every:])), "val": v,
                                  "time": time.strftime("%H:%M")}) + "\n")
            log.flush()
            print("val", step, v, flush=True)
            if stop:
                print("정한 시각이라 멈춤", flush=True)
                break
    print("done", step, flush=True)


if __name__ == "__main__":
    main()
