"""mix ≈ g_mr * shift(mr) + g_v * voice 로 맞춰 보기(지연은 mix-voice 잔여와 mr의 상관으로)."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import songs, db, load_audio

def lag_of(a, b, max_lag):
    n = min(len(a), len(b))
    m = 1 << int(np.ceil(np.log2(2 * n)))
    c = np.fft.irfft(np.fft.rfft(a[:n], m) * np.conj(np.fft.rfft(b[:n], m)), m)
    c = np.concatenate([c[-max_lag:], c[: max_lag + 1]])
    k = int(np.argmax(np.abs(c)))
    return k - max_lag, float(c[k] / (np.linalg.norm(a[:n]) * np.linalg.norm(b[:n]) + 1e-9))

def shift(x, L, n):
    y = np.zeros((x.shape[0], n), np.float32)
    if L >= 0:
        m = min(n - L, x.shape[1]); y[:, L:L + m] = x[:, :m]
    else:
        m = min(n, x.shape[1] + L); y[:, :m] = x[:, -L:-L + m]
    return y

if __name__ == "__main__":
  for name, fs in songs():
      x = {k: load_audio(str(p)) for k, p in fs.items()}
      n = x["mix"].shape[1]
      r = (x["mix"] - shift(x["voice"], 0, n)).mean(0)
      L, cc = lag_of(r, x["mr"].mean(0), 10 * 44100)
      mr = shift(x["mr"], L, n); v = shift(x["voice"], 0, n)
      A = np.stack([mr.ravel(), v.ravel()], 1)
      g, *_ = np.linalg.lstsq(A, x["mix"].ravel(), rcond=None)
      res = x["mix"] - g[0] * mr - g[1] * v
      print(f"{name}: mr 지연 {L} ({L/44100:+.3f}s, 상관 {cc:.2f}) 이득 mr {g[0]:.2f} voice {g[1]:.2f} | 잔여 {db(res)-db(x['mix']):.1f}dB")
