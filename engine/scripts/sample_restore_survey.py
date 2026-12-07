"""갈래별 대상 구간 찾기: 보컬 있는 구간에서 '지금 MR의 htdemucs 스템'이 '원곡의 htdemucs 스템'보다 얼마나 작은지.
    .venv/Scripts/python scripts/sample_restore_survey.py s02 s07 ...
스템·대역: drums 전대역, bass 120~250Hz, other 250~6000Hz. 2초 창(0.5초 간격) 중 가장 깎인 곳 3개를 보여 준다.
원곡 htdemucs 스템에도 합창이 조금 섞일 수 있어 '깎임'은 상한값으로 읽는다."""
import sys
from pathlib import Path
import numpy as np
from scipy.signal import stft
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sample_restore as S  # noqa: E402

SPEC = {"drums": (20, 16000), "bass": (120, 250), "other": (250, 6000)}
HOP = 2048


def series(x, lo, hi):
    f, _, z = stft(x.mean(0), fs=S.SR, nperseg=4096, noverlap=4096 - HOP)
    k = (f >= lo) & (f < hi)
    return (np.abs(z[k]) ** 2).sum(0)


for sid in sys.argv[1:]:
    st = S.load_song(sid)
    vr = S.vocal_ratio_db(st["voc"], st["mix"], hop=HOP)
    for stem, (lo, hi) in SPEC.items():
        a = series(st["mix_demucs"][stem], lo, hi)
        b = series(st["mr_demucs"][stem], lo, hi)
        n = min(len(a), len(b), len(vr))
        a, b, v = a[:n], b[:n], vr[:n]
        w = int(2.0 * S.SR / HOP)
        A = np.convolve(a, np.ones(w), "valid")
        B = np.convolve(b, np.ones(w), "valid")
        V = np.convolve((v > -10).astype(float), np.ones(w), "valid") / w
        lvl = 10 * np.log10(A / np.median(A) + 1e-12)
        d = 10 * np.log10(B / (A + 1e-20) + 1e-12)
        ok = (V > 0.7) & (lvl > -6)
        clean = (np.convolve((v < -20).astype(float), np.ones(w), "valid") / w > 0.9) & (lvl > -6)
        dd = np.where(ok, d, 0)
        picks = []
        for i in np.argsort(dd):
            if dd[i] > -2 or len(picks) >= 3:
                break
            if all(abs(i - j) > w * 3 for j in picks):
                picks.append(i)
        tt = lambda i: "%d:%04.1f" % divmod(i * HOP / S.SR, 60)  # noqa: E731
        print(f"{sid} {stem:6s} 보컬창 중앙 {np.median(d[ok]) if ok.any() else 0:+.1f}dB (보컬창 {ok.mean():.2f}, 깨끗 {clean.mean():.2f}) "
              + " ".join(f"{tt(i)} {dd[i]:+.1f}" for i in picks))
