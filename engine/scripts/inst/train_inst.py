"""악기 하나(피아노·기타·현악) 분리 학습 (연구소 2026-12-09). 현악 train_strings.py와 같은 틀, 데이터만 idata.py.

    cd engine && .venv/Scripts/python scripts/inst/train_inst.py --task piano --run pno1 --init models/research_ft/str5/keep_14000.pt --opt adafactor

- 시작 가중치: str5(Kim Mel-RoFormer(MIT) → 현악 미세조정, 반주 입력에 익숙함) 또는 Kim 원본.
- 데이터: idata.make (상업 사용 가능 데이터만, 혼동 상대 = 12-09 청취 판정 r1의 약점)
- 안전: GPU 상한 --frac, NaN/폭주 3번이면 마지막 체크포인트로, --save-every마다 저장(최근 3개 + keep_).
저장: engine/models/research_ft/<run>/ (커밋 안 함)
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
import idata as D  # noqa: E402
import ft_common as F  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "overnight"))
from train_ft import own_loss  # noqa: E402

OUTROOT = F.ENGINE / "models" / "research_ft"
REAL_P = 0.5


class Synth(torch.utils.data.IterableDataset):
    def __init__(self, n, seed, task, lead_p=0.2, none_p=0.22, choir_p=0.2):
        self.n, self.seed, self.task, self.lead_p, self.none_p, self.choir_p = n, seed, task, lead_p, none_p, choir_p

    def __iter__(self):
        wi = torch.utils.data.get_worker_info()
        rng = np.random.default_rng(self.seed + (wi.id if wi else 0) * 7919 + int(time.time()) % 100000)
        D.LEAD_P, D.NONE_P, D.CHOIR_P = self.lead_p, self.none_p, self.choir_p  # 워커 프로세스(Windows spawn)에도 전달
        if self.task == "mr":  # MR fullness(mr1): 목표 = 보컬, 반주에 실연 녹음
            import mdata as MD
            P, mk = MD.MPools("train"), MD.make
        elif self.task == "mr2":  # 합창 MR(mr2, 12-11): 동호회 실제 합창 REAL_P + mr1 합성 나머지
            import cdata as CD
            import mdata as MD
            P, C = MD.MPools("train"), CD.CPools()
            mk = lambda P_, n_, r_: CD.make_real(C, n_, r_) if r_.random() < REAL_P else MD.make(P_, n_, r_)  # noqa: E731
        else:
            P, mk = D.pools("train", self.task), D.make
        while True:
            M, S = mk(P, self.n, rng)
            yield torch.from_numpy(M), torch.from_numpy(S)


def val_set(n, task, count=32, seed=1234):
    rng = np.random.default_rng(seed)
    if task in ("mr", "mr2"):  # mr2 검증도 합성만(실제 시험곡은 bench로 따로)
        import mdata as MD
        P = MD.MPools("val")
        return [MD.make(P, n, rng) for _ in range(count)]
    P = D.pools("val", task)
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
    ap.add_argument("--run", default="pno1")
    ap.add_argument("--init", default="")
    ap.add_argument("--resume", default="")
    ap.add_argument("--steps", type=int, default=12000)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--freeze", type=int, default=4)
    ap.add_argument("--chunk-s", type=float, default=4.0)
    ap.add_argument("--save-every", type=int, default=1500)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--frac", type=float, default=0.5)
    ap.add_argument("--stop-at", default="")
    ap.add_argument("--opt", default="adamw", choices=["adamw", "adafactor"])
    ap.add_argument("--task", default="piano")
    ap.add_argument("--lead-p", type=float, default=0.2, help="리드 보컬 혼동 상대 비율(str6에서 올림)")
    ap.add_argument("--none-p", type=float, default=0.22, help="목표 악기 없는 예 비율")
    ap.add_argument("--choir-p", type=float, default=0.2, help="합창 혼동 상대 비율(gtr1 8000부터 0.35)")
    ap.add_argument("--keep-every", type=int, default=4000)
    ap.add_argument("--over-w", type=float, default=0.0, help="보컬 과대추정(=반주 지움) 벌점(12-07 r2 방식, mr에서 씀)")
    ap.add_argument("--probe", type=int, default=0, help="N 스텝만 돌려 메모리·속도만 잼")
    a = ap.parse_args()
    torch.cuda.set_per_process_memory_fraction(a.frac, 0)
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
    dl = torch.utils.data.DataLoader(Synth(n, 42 + step0, a.task, a.lead_p, a.none_p, a.choir_p), batch_size=1, num_workers=a.workers,
                                     persistent_workers=True, prefetch_factor=4)
    vs = None if a.probe else val_set(10 * F.SR, a.task)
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
        if step % a.keep_every == 0:
            import shutil
            shutil.copy(p, out / f"keep_{step:05d}.pt")
        for old in sorted(out.glob("step_*.pt"))[:-2]:
            old.unlink()

    it = iter(dl)
    step = step0
    torch.cuda.reset_peak_memory_stats()
    while step < a.steps:
        M, S = next(it)
        M, S = M.cuda(non_blocking=True), S.cuda(non_blocking=True)
        for g in opt.param_groups:
            g["lr"] = a.lr * sched(step)
        if a.over_w > 0:
            with torch.autocast("cuda", dtype=torch.float16):
                pred = model(M)
            loss = own_loss(pred, S, a.over_w)
        else:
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
