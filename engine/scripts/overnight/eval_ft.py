"""미세조정 전후 비교: 1·2일째 정답 시험대(sepbench2 b**)와 실제 곡 클립(r02, r07) (연구소 2026-12-07).

    cd engine && .venv/Scripts/python scripts/overnight/eval_ft.py --ckpts models/research_ft/r1/step_06000.pt ...

후보: KIM(원본, 같은 조각 추론), FT@step, 그리고 운영 구성처럼 HQ4와 평균한 NOW(원본 Kim+HQ4) / FT+HQ4.
반주 = 믹스 - 보컬 추정. 실제 클립 누출은 원본 Kim(audio-separator) 재분리(sepbench2.score_real).
결과: out/research/ft_eval/<tag>.json, 청취 WAV는 --wav 일 때 out/research/ft_eval/listen/<cid>/.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / "src"))
import ft_common as F  # noqa: E402
from sepbench2 import CLIPS, inst_of, load_stems, score_bench, score_real, summarize_bench  # noqa: E402

OUT = F.ENGINE / "out" / "research" / "ft_eval"
BENCH = ["b02", "b15", "b16", "b07", "b07v12", "b07v19"]
REAL = ["r02", "r07"]


def vocals_for(model, cid, cache):
    if cid not in cache:
        M = np.load(CLIPS / cid / "M.npy")
        cache[cid] = F.separate_vocals(model, M)
    return cache[cid]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpts", nargs="*", default=[])
    ap.add_argument("--tag", default="eval")
    ap.add_argument("--wav", action="store_true")
    ap.add_argument("--no-real", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    models = {"KIM": None}
    for c in a.ckpts:
        models["FT@" + Path(c).parent.name + "/" + Path(c).stem] = c
    cands: dict[str, dict[str, np.ndarray]] = {}
    for name, ck in models.items():
        m = F.build_model()
        if ck:
            m.load_state_dict(torch.load(ck, map_location="cpu", weights_only=False)["model"])
        m = m.cuda()
        cache = {}
        for cid in BENCH + ([] if a.no_real else REAL):
            M = np.load(CLIPS / cid / "M.npy")
            inst = M - vocals_for(m, cid, cache)
            hq = inst_of(load_stems("UVR-MDX-NET-Inst_HQ_4.onnx", cid))[:, : M.shape[1]]
            cands.setdefault(name, {})[cid] = inst
            cands.setdefault(name + "+HQ4", {})[cid] = (inst + hq) / 2
        del m
        torch.cuda.empty_cache()
    res_b, res_r = {}, {}
    for name, per in cands.items():
        for cid, mr in per.items():
            if cid.startswith("b"):
                res_b.setdefault(name, {})[cid] = score_bench(mr, cid)
            else:
                tag = "ft_" + a.tag + "_" + name.replace("@", "_").replace("/", "_").replace("+", "p") + "_" + cid
                res_r.setdefault(name, {})[cid] = score_real(mr, cid, tag)
    summ = summarize_bench(res_b)
    (OUT / f"{a.tag}.json").write_text(json.dumps(dict(bench=res_b, real=res_r, summary=summ), indent=1), encoding="utf-8")
    print("후보 | 어려운조건 유지 bass/mid/up | 투영누출 mid/up | 쉬운 b07 mid | b02 mid/up | r02 평가창 mid/up, 누출 | r07 bass, 급변")
    for k, s in summ.items():
        b02 = res_b[k]["b02"]
        r2 = res_r.get(k, {}).get("r02", {})
        r7 = res_r.get(k, {}).get("r07", {})
        print(f"{k:<34} | {s['hard_bass']:5.1f} {s['hard_mid']:5.1f} {s['hard_up']:5.1f} | {s['leakP_mid']:6.1f} {s['leakP_up']:6.1f} | {s['easy_mid']:5.1f} | "
              f"{b02['mid']['ret']:5.1f} {b02['up']['ret']:5.1f} | {r2.get('evret_mid', np.nan):5.1f} {r2.get('evret_up', np.nan):5.1f} {r2.get('leak_all', np.nan):6.1f} | "
              f"{r7.get('evret_bass', np.nan):5.1f} {r7.get('lowjumps', -1)}", flush=True)
    if a.wav:
        from mrengine.audio_io import write_wav
        for cid in ["b02", "r02"]:
            d = OUT / "listen" / cid
            d.mkdir(parents=True, exist_ok=True)
            write_wav(d / "00_mix.wav", np.load(CLIPS / cid / "M.npy"))
            if (CLIPS / cid / "X.npy").exists():
                write_wav(d / "00_truth_accomp.wav", np.load(CLIPS / cid / "X.npy"))
            for i, (name, per) in enumerate(cands.items(), 1):
                if cid in per:
                    nm = name.replace("@", "_").replace("/", "_").replace("+", "_")
                    write_wav(d / f"{i:02d}_{nm}.wav", np.clip(per[cid], -1, 1))


if __name__ == "__main__":
    main()
