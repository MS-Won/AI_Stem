"""채보 합치기 D(연구 12-20, docs/company/research/2026-12-19-piano-transcription.md 결과 4).

우리 피아노 분리기는 피아노 일부를 '그 밖'으로 보낸다(카레: 피아노 −48dB, 그 밖 −35dB). 그래서
A = 분리 피아노 채보, B = (피아노+그 밖) 채보를 함께 쓴다. Transkun은 피아노만 배운 모델이라 B에서도
다른 악기를 대부분 무시한다. B의 음 중
  - A에 같은 음이 50ms 안에 있거나(확인된 음),
  - 그 구간에서 분리 피아노가 (피아노+그 밖)보다 THR dB 이상 작으면(분리기가 피아노를 놓친 구간)
남긴다. 시험지 틀린 음 18%→7%, 카레 일치 0.29→0.73.
"""
from __future__ import annotations

from bisect import bisect_left
from collections import defaultdict

import numpy as np

HOP_S = 0.1
WIN_S = 3.0
THR_DB = -12.0
TOL_S = 0.05


def rms_db(x: np.ndarray, sr: int, hop_s: float = HOP_S, win_s: float = WIN_S) -> np.ndarray:
    """hop_s 간격, win_s 창의 RMS(dB). x는 모노."""
    x = np.asarray(x, dtype=np.float64)
    n = max(1, int(win_s * sr))
    hop = max(1, int(hop_s * sr))
    pad = np.pad(x, (n // 2, n - n // 2))
    c = np.cumsum(np.r_[0.0, pad ** 2])
    idx = np.arange(0, len(x), hop)
    return 10 * np.log10((c[idx + n] - c[idx]) / n + 1e-12)


def gate_db(piano: np.ndarray, po: np.ndarray, sr: int) -> np.ndarray:
    """분리 피아노가 (피아노+그 밖)보다 얼마나 작은지(dB). 0이면 같고, 음수일수록 분리기가 놓친 것."""
    m = min(len(piano), len(po))
    return rms_db(piano[:m], sr) - rms_db(po[:m], sr)


def merge_notes(sep: list, po: list, gate: np.ndarray, thr: float = THR_DB,
                hop_s: float = HOP_S, tol: float = TOL_S) -> list:
    if not len(gate):
        return []
    starts: dict[int, list[float]] = defaultdict(list)
    for x in sep:
        starts[x.pitch].append(x.start)
    for v in starts.values():
        v.sort()

    def confirmed(x) -> bool:
        s = starts.get(x.pitch)
        if not s:
            return False
        i = bisect_left(s, x.start - tol)
        return i < len(s) and abs(s[i] - x.start) < tol

    out = []
    for x in po:
        g = gate[min(max(int(x.start / hop_s), 0), len(gate) - 1)]
        if g < thr or confirmed(x):
            out.append(x)
    return out
