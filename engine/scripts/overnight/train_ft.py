"""Kim Mel-RoFormer 미세조정: 합창이 아주 큰 믹스에서도 반주 유지 (연구소 2026-12-07 밤샘).

    cd engine && .venv/Scripts/python scripts/overnight/train_ft.py --run r1 --steps 9000

- 시작: 운영 Kim 가중치(읽기만). 저장: engine/models/research_ft/<run>/step_XXXXX.pt (커밋 안 함)
- 앞 4층과 band_split은 얼리고 뒤 2층 + mask estimator만 학습(8초 조각, 배치 1, 12GB 안).
- 데이터: ft_common.make_example (합창 모드 70% 보컬 +6~+20dB, 일반 모드 30% -6~+6dB)
- 손실: 모델 내장(L1 + 다해상도 STFT L1), 목표 = 보컬. 반주 = 믹스 - 보컬.
- 안전: 손실 NaN/폭주 3번 연속이면 마지막 체크포인트로 되돌린다. 30분 이내 간격 저장.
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
import ft_common as F  # noqa: E402

OUTROOT = F.ENGINE / "models" / "research_ft"


def own_loss(pred, V, over_w):
    """모델 내장 손실과 같은 꼴(L1 + 다해상도 STFT L1) + 보컬 과대추정(=반주를 지움) 벌점.
    over_w: |추정 보컬| > |정답 보컬| 인 칸의 초과분 L1 가중치(2048 창)."""
    pred = pred.float().reshape(V.shape)
    loss = torch.nn.functional.l1_loss(pred, V)
    x, y = pred.reshape(-1, pred.shape[-1]), V.reshape(-1, V.shape[-1])
    over = 0.0
    for w in (4096, 2048, 1024, 512, 256):
        win = torch.hann_window(w, device=V.device)
        nf = max(w, 2048)  # 내장 손실과 같게(n_fft = max(창, stft_n_fft))
        P = torch.stft(x, nf, 147, win_length=w, window=win, return_complex=True)
        T = torch.stft(y, nf, 147, win_length=w, window=win, return_complex=True)
        loss = loss + (P - T).abs().mean()  # 내장과 같게: 복소 L1 = |차이| 평균
        if w == 2048 and over_w > 0:
            over = torch.relu(P.abs() - T.abs()).mean()
    return loss + over_w * over


class Synth(torch.utils.data.IterableDataset):
    def __init__(self, n, seed, task="choir", choir_p=0.7):
        self.n, self.seed, self.task, self.choir_p = n, seed, task, choir_p

    def __iter__(self):
        wi = torch.utils.data.get_worker_info()
        rng = np.random.default_rng(self.seed + (wi.id if wi else 0) * 7919 + int(time.time()) % 100000)
        if self.task == "strings":
            tr = F.strings_tracks("train")
            while True:
                M, S = F.make_strings_example(tr, self.n, rng)
                yield torch.from_numpy(M), torch.from_numpy(S)
        pool = F.Pool("train")
        while True:
            M, X, V, mode, r = F.make_example(pool, self.n, rng, "choir" if rng.random() < self.choir_p else "normal")
            yield torch.from_numpy(M), torch.from_numpy(V)


def val_set(n, count=48, seed=1234, task="choir"):
    rng = np.random.default_rng(seed)
    out = []
    if task == "strings":
        tr = F.strings_tracks("val")
        for i in range(count):
            M, S = F.make_strings_example(tr, n, rng)
            out.append((M, M - S, S, "strings", 0.0))  # (믹스, 나머지, 현악): evaluate는 '나머지' SDR과 같은 식
        return out
    pool = F.Pool("val")
    for i in range(count):
        out.append(F.make_example(pool, n, rng, "choir" if i < count * 2 // 3 else "normal"))
    return out


@torch.no_grad()
def evaluate(model, vs):
    """합성 검증: 반주(=믹스-보컬 추정) SDR, 모드별 평균."""
    res = {"choir": [], "normal": [], "strings": []}
    model.eval()
    for M, X, V, mode, r in vs:
        with torch.autocast("cuda", dtype=torch.float16):
            v = model(torch.from_numpy(M[None]).cuda()).float().cpu().numpy()[0]
        if v.ndim == 3:
            v = v[0]
        inst = M - v
        sdr = 10 * np.log10(np.sum(X ** 2) / max(np.sum((inst - X) ** 2), 1e-12))
        res[mode].append(sdr)
    model.train()
    return {k: float(np.mean(v)) for k, v in res.items() if v}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="r1")
    ap.add_argument("--steps", type=int, default=9000)
    ap.add_argument("--lr", type=float, default=1e-5)
    ap.add_argument("--freeze", type=int, default=4)
    ap.add_argument("--chunk-s", type=float, default=8.0)
    ap.add_argument("--save-every", type=int, default=1000)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--resume", default="")
    ap.add_argument("--over-w", type=float, default=0.0, help="보컬 과대추정 벌점 가중치")
    ap.add_argument("--choir-p", type=float, default=0.7, help="합창 모드 비율")
    ap.add_argument("--task", default="choir", choices=["choir", "strings"])
    ap.add_argument("--stop-at", default="", help="HH:MM 이 시각이 되면 저장하고 끝낸다")
    a = ap.parse_args()
    out = OUTROOT / a.run
    out.mkdir(parents=True, exist_ok=True)
    n = int(a.chunk_s * F.SR)
    model = F.build_model()
    step0 = 0
    if a.resume:
        ck = torch.load(a.resume, map_location="cpu", weights_only=False)
        model.load_state_dict(ck["model"])
        step0 = ck["step"]
    F.freeze_front(model, a.freeze)
    model = model.cuda().train()
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=a.lr, weight_decay=0.0)
    if a.resume and "opt" in ck:
        opt.load_state_dict(ck["opt"])
    scaler = torch.amp.GradScaler("cuda")
    sched = lambda s: min(1.0, (s + 1) / 300) * (0.2 + 0.8 * 0.5 * (1 + math.cos(math.pi * min(s, a.steps) / a.steps)))
    dl = torch.utils.data.DataLoader(Synth(n, 42 + step0, a.task, a.choir_p), batch_size=1, num_workers=a.workers,
                                     persistent_workers=True, prefetch_factor=4)
    vs = val_set(n, task=a.task)
    log = open(out / "log.jsonl", "a", encoding="utf-8")
    base = evaluate(model, vs) if step0 == 0 else None
    if base:
        log.write(json.dumps({"step": 0, "val": base}) + "\n")
        log.flush()
        print("val step 0", base, flush=True)
    last_ck, bad, losses, t0 = None, 0, [], time.time()

    def save(step):
        nonlocal last_ck
        p = out / f"step_{step:05d}.pt"
        torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "step": step}, p)
        last_ck = p
        cks = sorted(out.glob("step_*.pt"))
        for old in cks[:-4]:
            old.unlink()

    it = iter(dl)
    step = step0
    while step < a.steps:
        M, V = next(it)
        M, V = M.cuda(non_blocking=True), V.cuda(non_blocking=True)
        for g in opt.param_groups:
            g["lr"] = a.lr * sched(step)
        if a.over_w > 0:
            with torch.autocast("cuda", dtype=torch.float16):
                pred = model(M)
            loss = own_loss(pred, V, a.over_w)
        else:
            with torch.autocast("cuda", dtype=torch.float16):
                loss = model(M, target=V)
                if isinstance(loss, tuple):
                    loss = loss[0]
        lv = float(loss.detach())
        med = float(np.median(losses[-200:])) if len(losses) > 50 else None
        if not math.isfinite(lv) or (med is not None and lv > 20 * med):
            bad += 1
            opt.zero_grad(set_to_none=True)
            print(f"step {step} 손실 이상 {lv} ({bad})", flush=True)
            if bad >= 3 and last_ck is not None:
                ck = torch.load(last_ck, map_location="cpu", weights_only=False)
                model.load_state_dict(ck["model"])
                opt.load_state_dict(ck["opt"])
                step = ck["step"]
                bad = 0
                print("마지막 체크포인트로 되돌림", last_ck, flush=True)
            continue
        bad = 0
        losses.append(lv)
        opt.zero_grad(set_to_none=True)
        scaler.scale(loss).backward()
        scaler.unscale_(opt)
        torch.nn.utils.clip_grad_norm_(params, 1.0)
        scaler.step(opt)
        scaler.update()
        step += 1
        if step % 100 == 0:
            print(f"step {step} loss {np.mean(losses[-100:]):.4f} lr {a.lr*sched(step):.2e} {(time.time()-t0)/max(step-step0,1):.2f}s/step", flush=True)
        stop = a.stop_at and time.strftime("%H:%M") >= a.stop_at
        if step % a.save_every == 0 or step == a.steps or stop:
            save(step)
            v = evaluate(model, vs)
            log.write(json.dumps({"step": step, "loss": float(np.mean(losses[-a.save_every:])), "val": v}) + "\n")
            log.flush()
            print("val", step, v, flush=True)
            if stop:
                print("정한 시각이라 멈춤", flush=True)
                break
    print("done", step, flush=True)


if __name__ == "__main__":
    main()
