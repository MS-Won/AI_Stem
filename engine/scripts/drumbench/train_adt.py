"""우리 드럼 채보 모델 학습 (2026-12-26 연구). 데이터: prep_adt.py 결과(out/data/drums_adt, CC BY 4.0 / MIT 재료).
학습 조각 4초: TD-11 실연 또는 다른 드럼 세트 렌더 + 무작위 EQ·잔향·찌그러짐 + 반주를 작게(분리 뒤 새어 든 소리 흉내) 또는 크게(원곡).
검증: Groove validation split(TD-11 + 렌더 1개, 반주 잔여 섞음)으로 분류별 문턱을 고르고 평균 F1이 가장 좋은 지점을 best.pt로 저장.
사용: out/venv_amt/Scripts/python scripts/drumbench/train_adt.py <실행 폴더> [스텝=15000]
"""
from __future__ import annotations
import json
import math
import os
import random
import sys
import time
from pathlib import Path

import mir_eval
import numpy as np
import scipy.signal as ss
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from adt_model import CLASSES, CRNN, FPS, HOP, SR, pick_peaks, probs  # noqa: E402

ENGINE = Path(__file__).resolve().parents[2]
DATA = Path(os.environ.get("ADT_DATA", ENGINE / "out" / "data" / "drums_adt"))
CROP = 4 * SR
BATCH = 24


def rms(x):
    return float(np.sqrt(np.mean(x ** 2)) + 1e-9)


class Data:
    def __init__(self, split: str, seed: int):
        idx = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
        self.items = [e for e in idx["items"] if e["split"] == split]
        self.acc = [np.load(DATA / "acc" / f, mmap_mode="r") for f in idx["acc"]]
        self.labels = {e["id"]: np.load(DATA / "labels" / f"{e['id']}.npy") for e in self.items}
        self.w = np.array([e["sec"] for e in self.items])
        self.w = self.w / self.w.sum()
        self.rng = np.random.default_rng(seed)
        self.audio = {}

    def wav(self, f: str):
        if f not in self.audio:
            self.audio[f] = np.load(DATA / "audio" / f, mmap_mode="r")
        return self.audio[f]

    def augment(self, y: np.ndarray, rng) -> np.ndarray:
        y = y * rng.uniform(0.3, 1.5)
        if rng.random() < 0.5:
            sos = ss.butter(2, rng.uniform(40, 400), "highpass", fs=SR, output="sos")
            y = y + rng.uniform(-0.8, 0.8) * ss.sosfilt(sos, y)
        if rng.random() < 0.5:
            sos = ss.butter(2, rng.uniform(1500, 9000), "lowpass", fs=SR, output="sos")
            y = y + rng.uniform(-0.6, 0.8) * ss.sosfilt(sos, y)
        if rng.random() < 0.4:
            rt = rng.uniform(0.15, 1.2)
            n = int(rt * SR)
            ir = rng.standard_normal(n) * np.exp(-6.9 * np.arange(n) / n)
            wet = ss.fftconvolve(y, ir / np.sqrt(np.sum(ir ** 2)))[: len(y)]
            y = y + rng.uniform(0.05, 0.4) * wet
        if rng.random() < 0.3:
            d = rng.uniform(1.0, 4.0)
            y = np.tanh(d * y / (np.max(np.abs(y)) + 1e-9)) / d
        return y

    def add_acc(self, y: np.ndarray, rng) -> np.ndarray:
        u = rng.random()
        if u < 0.1:
            return y
        a = self.acc[rng.integers(len(self.acc))]
        s = rng.integers(0, max(1, len(a) - len(y)))
        a = np.asarray(a[s: s + len(y)], np.float32) / 32768
        if len(a) < len(y):
            a = np.pad(a, (0, len(y) - len(a)))
        db = rng.uniform(8, 30) if u < 0.85 else rng.uniform(-6, 6)  # 드럼이 반주보다 db만큼 크다
        return y + a * (rms(y) / rms(a)) / 10 ** (db / 20)

    def sample(self):
        rng = self.rng
        xs, ts = [], []
        T = CROP // HOP + 1
        for _ in range(BATCH):
            e = self.items[rng.choice(len(self.items), p=self.w)]
            f = e["files"][0] if rng.random() < 0.35 else e["files"][1 + rng.integers(len(e["files"]) - 1)]
            a = self.wav(f)
            s = int(rng.integers(0, max(1, len(a) - CROP)))
            y = np.asarray(a[s: s + CROP], np.float32) / 32768
            if len(y) < CROP:
                y = np.pad(y, (0, CROP - len(y)))
            y = self.add_acc(self.augment(y, rng), rng)
            y = y / (np.max(np.abs(y)) + 1e-9) * rng.uniform(0.3, 0.95)
            t = np.zeros((T, len(CLASSES)), np.float32)
            lab = self.labels[e["id"]]
            sel = lab[(lab[:, 0] >= s / SR) & (lab[:, 0] < (s + CROP) / SR)]
            for tm, c, _v in sel:
                fr = int(round((tm - s / SR) * FPS))
                for d, val in ((0, 1.0), (-1, 0.5), (1, 0.5)):
                    if 0 <= fr + d < T:
                        t[fr + d, int(c)] = max(t[fr + d, int(c)], val)
            xs.append(y)
            ts.append(t)
        return torch.tensor(np.stack(xs)), torch.tensor(np.stack(ts))


def f1_counts(ref, est):
    if len(ref) == 0 or len(est) == 0:
        return 0, len(ref), len(est)
    return len(mir_eval.util.match_events(np.array(ref), np.array(est), 0.05)), len(ref), len(est)


def validate(model, vd: Data, cache: list):
    """검증 곡 확률을 구하고 분류별 문턱(0.2~0.7)을 고른다."""
    model.eval()
    if not cache:
        rng = np.random.default_rng(123)
        for e in vd.items[:60]:
            for f in e["files"][:2]:
                y = np.asarray(vd.wav(f), np.float32) / 32768
                y = vd.add_acc(y, rng)
                cache.append((y / (np.max(np.abs(y)) + 1e-9) * 0.8, vd.labels[e["id"]]))
    P = [(probs(model, y), lab) for y, lab in cache]
    best_thr, f1s = [], []
    for c, name in enumerate(CLASSES):
        best = (0.0, 0.4)
        for thr in (0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.6, 0.7):
            tp = nr = ne = 0
            for p, lab in P:
                est = pick_peaks(p[:, c:c + 1].repeat(len(CLASSES), 1), thr)[CLASSES[0]]
                ref = np.unique(np.round(lab[lab[:, 1] == c, 0], 3))
                a, b, d = f1_counts(ref, est)
                tp += a; nr += b; ne += d
            pr = tp / ne if ne else 0
            rc = tp / nr if nr else 0
            f = 2 * pr * rc / (pr + rc) if pr + rc else 0
            if f > best[0]:
                best = (f, thr)
        f1s.append(round(best[0], 3))
        best_thr.append(best[1])
    model.train()
    return f1s, best_thr


def main() -> int:
    run = Path(sys.argv[1])
    steps = int(sys.argv[2]) if len(sys.argv) > 2 else 15000
    run.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(0)
    td, vd = Data("train", 1), Data("val", 2)
    model = CRNN().cuda()
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: 0.01 + 0.99 * 0.5 * (1 + math.cos(math.pi * min(1, s / steps))))
    lossf = torch.nn.BCEWithLogitsLoss(pos_weight=torch.full((len(CLASSES),), 3.0, device="cuda"))
    cache: list = []
    best, t0, run_loss = -1.0, time.time(), 0.0
    log = (run / "log.jsonl").open("a", encoding="utf-8")
    for step in range(1, steps + 1):
        x, t = td.sample()
        x, t = x.cuda(), t.cuda()
        logit = model(x)
        n = min(logit.shape[1], t.shape[1])
        loss = lossf(logit[:, :n], t[:, :n])
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
        opt.step()
        sched.step()
        run_loss += loss.item()
        if step % 1000 == 0 or step == steps:
            f1s, thr = validate(model, vd, cache)
            mean = float(np.mean(f1s))
            rec = {"step": step, "loss": round(run_loss / 1000, 4), "val_f1": f1s, "mean": round(mean, 3), "thr": thr,
                   "sec_per_step": round((time.time() - t0) / step, 3)}
            run_loss = 0.0
            print(json.dumps(rec), flush=True)
            log.write(json.dumps(rec) + "\n")
            log.flush()
            st = {"model": model.state_dict(), "thr": thr, "step": step, "val_f1": f1s}
            torch.save(st, run / "last.pt")
            if mean > best:
                best = mean
                torch.save(st, run / "best.pt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
