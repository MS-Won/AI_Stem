"""입력 차이 확인 (연구소 2026-12-08).

질문: 실제 곡에서 피아노를 현악으로 뽑는 것이, 모델 입력이 htdemucs '그 밖'(가공된 소리)이라서인가?
방법: 검증곡 피아노(D.958, 잔향) + 작은 현악(K421) 또는 현악 없음 → (가) 그대로 / (나) htdemucs 통과 후 '그 밖'
      두 입력을 같은 현악 모델에 넣고, 현악 없음일 때 새는 양과 현악 있을 때 SDR을 비교.

    cd engine && .venv/Scripts/python scripts/strings/probe_demucs.py ckpt:models/research_ft/str5/keep_08000.pt
"""
from __future__ import annotations

import sys

import numpy as np
import torch

import sc
import sdata as D
from eval_strings import leak, runner, sdr

N = 10 * sc.SR


def main():
    sc.cap_gpu(0.4)
    P = D.Pools("val")
    q = [D._ld(p) for p in P.quartet]
    pn = [D._ld(p) for p in P.piano]
    rng = np.random.default_rng(31)
    ex = []
    for i in range(8):
        Pn = D.reverb(D.seg(pn[i % len(pn)], N, rng), np.random.default_rng(i), 1.8)
        Pn = Pn / D.rms(Pn)
        if i % 2 == 0:
            S = np.zeros_like(Pn)
        else:
            S = D.seg(q[i % len(q)], N, rng)
            S = S / D.rms(S) * np.float32(10 ** (-12 / 20))
        M = Pn + S
        g = 0.5 / np.abs(M).max()
        ex.append((M * g, S * g))
    from round2_build import free, no_checksum_sep, sep_all_stems
    raw = no_checksum_sep("htdemucs.yaml", sc.OUT / "probe_work")
    dem = []
    for M, S in ex:
        st = sep_all_stems(raw, np.ascontiguousarray(M), sc.OUT / "probe_work")
        dem.append(st["other"])
    free()
    for nm in sys.argv[1:]:
        f, m = runner(nm)
        for i, ((M, S), O) in enumerate(zip(ex, dem)):
            a, b = f(M), f(O)
            if i % 2 == 0:
                print(nm, i, "현악없음 새는양 raw %.1f / demucs %.1f dB" % (leak(M, a), leak(O, b)), flush=True)
            else:
                print(nm, i, "현악-12dB SDR raw %.1f / demucs %.1f, 출력-정답 크기 raw %+.1f / demucs %+.1f dB" % (
                    sdr(S, a), sdr(S, b), 10 * np.log10(np.mean(a ** 2) / np.mean(S ** 2)), 10 * np.log10(np.mean(b ** 2) / np.mean(S ** 2))), flush=True)
        del m, f
        torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
