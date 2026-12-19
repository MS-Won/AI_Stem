"""적응형 합치기: B(피아노+그 밖) 음 중 A(분리 피아노)에도 있는 음만 남기되, 분리기가 피아노를 통째로 놓친 구간(분리 피아노가 B 입력보다 THR dB 이상 작음)은 B를 그대로 믿는다.
사용: venv_amt/Scripts/python -I scripts/scorebench/merge_eval.py exam <시험지 폴더> | real <곡 폴더>... | write <곡 폴더>...
(곡 폴더: piano_tk.mid=A, piano_po.mid=B, piano_sw.mid=C 기준, piano_win.wav, po_win.wav → write는 piano_ab.mid=D)
"""
import subprocess, sys
from pathlib import Path
import numpy as np, pretty_midi, mir_eval
def dec(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "f32le", "-ac", "1", "-ar", "22050", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32)
def rms_db(x, hop=2205, win=3.0):  # 0.1초 간격, 3초 창
    n = int(win * 22050); pad = np.pad(x, (n // 2, n // 2)); c = np.cumsum(np.r_[0, pad ** 2])
    idx = np.arange(0, len(x), hop); return 10 * np.log10((c[idx + n] - c[idx]) / n + 1e-12)
def ld(p): return [x for i in pretty_midi.PrettyMIDI(str(p)).instruments for x in i.notes]
def arr(ns): return np.array([[x.start, max(x.end, x.start + .01)] for x in ns]).reshape(-1, 2), np.array([mir_eval.util.midi_to_hz(x.pitch) for x in ns])
def merge(sep, po, gate, thr):
    out = []
    for x in po:
        g = gate[min(int(x.start / 0.1), len(gate) - 1)]
        if g < thr or any(y.pitch == x.pitch and abs(y.start - x.start) < 0.05 for y in sep):
            out.append(x)
    return out
def prf(ref, est):
    p, r, f, _ = mir_eval.transcription.precision_recall_f1_overlap(*arr(ref), *arr(est), onset_tolerance=0.05, offset_ratio=None); return p, r, f
mode = sys.argv[1]
THRS = (-99, -15, -12, -9, -6)
if mode == "exam":
    res = {t: [] for t in THRS}; gates = []
    for d in sorted(Path(sys.argv[2]).glob("[0-9][0-9]")):
        g = rms_db(dec(d / "sep_piano.mp3")) - rms_db(dec(d / "sep_po.wav")); gates.append(g)
        t, sep, po = ld(d / "truth.mid"), ld(d / "est/sep__transkun.mid"), ld(d / "est/po__transkun.mid")
        for th in THRS: res[th].append(prf(t, merge(sep, po, g, th)))
    G = np.concatenate(gates); print("시험지 gate 분포(dB) 5/25/50%:", np.percentile(G, [5, 25, 50]).round(1))
    for th in THRS: print("thr", th, "P %.3f R %.3f F %.3f" % tuple(np.mean(res[th], 0)))
else:
    for s in sys.argv[2:]:
        d = Path(s); g = rms_db(dec(d / "piano_win.wav")) - rms_db(dec(d / "po_win.wav"))
        ref, sep, po = ld(d / "piano_sw.mid"), ld(d / "piano_tk.mid"), ld(d / "piano_po.mid")
        print(d.name, "gate 5/25/50%:", np.percentile(g, [5, 25, 50]).round(1), " | ".join(f"thr{th}: F {prf(ref, merge(sep, po, g, th))[2]:.2f}(n={len(merge(sep, po, g, th))})" for th in THRS))
        if len(sys.argv) > 2 and "--write" in s: pass
if mode == "write":
    for s in sys.argv[2:]:
        d = Path(s); g = rms_db(dec(d / "piano_win.wav")) - rms_db(dec(d / "po_win.wav"))
        ns = merge(ld(d / "piano_tk.mid"), ld(d / "piano_po.mid"), g, -12)
        pm = pretty_midi.PrettyMIDI(); inst = pretty_midi.Instrument(program=0, name="Piano"); inst.notes = ns; pm.instruments.append(inst)
        pm.write(str(d / "piano_ab.mid")); print(d.name, len(ns), "음, 통째로 놓친 구간 비율 %.0f%%" % (100 * np.mean(g < -12)))
