"""축가 쇼츠 v2: 웨딩 홈 디자인(흑백 사진·분홍 포인트·Oswald/Do Hyeon) + 움직이는 파형.
사용: python make_short2.py <shorts_dir> <out_dir> <name> <title> <key> <mr_label> <start>
"""
import subprocess, sys, html
from pathlib import Path
import numpy as np
import soundfile as sf

d = Path(sys.argv[1]).resolve(); out_dir = Path(sys.argv[2]); name = sys.argv[3]; title = sys.argv[4]
key = int(sys.argv[5]); mr_label = sys.argv[6]; start = float(sys.argv[7])
HERO = Path(r"D:\00 My Project\06 Stem\web\public\wedding\hero.jpg")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
orig = d / f"{name}.mp3"; mr = d / name / "mr_restored.wav"
w = d / f"{name}_v2"; w.mkdir(exist_ok=True)
SEG = 8.0; END = 3.5
PINK = "#FF3D7F"

def ff(*a):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *a], check=True)

# ---- 오디오
ff("-ss", str(start), "-t", str(SEG), "-i", str(orig), "-ar", "44100", "-ac", "2", str(w / "a1.wav"))
af = f"rubberband=pitch={2 ** (key / 12):.6f}," if key else ""
ff("-ss", str(start), "-t", str(SEG), "-i", str(mr), "-af", f"{af}aresample=44100", "-ac", "2", str(w / "a2.wav"))
def rms(p):
    y, _ = sf.read(str(p), always_2d=True); return float(np.sqrt((y ** 2).mean()) + 1e-9)
g = min(4.0, rms(w / "a1.wav") / rms(w / "a2.wav"))
y, sr = sf.read(str(w / "a2.wav"), always_2d=True); sf.write(str(w / "a2.wav"), np.clip(y * g, -0.98, 0.98), sr)
for a in ("a1", "a2"):
    ff("-i", str(w / f"{a}.wav"), "-af", f"afade=t=in:d=0.15,afade=t=out:st={SEG-0.3}:d=0.3", str(w / f"{a}f.wav"))
ff("-f", "lavfi", "-t", str(END), "-i", "anullsrc=r=44100:cl=stereo", str(w / "a3.wav"))

# ---- 글자 레이어(크롬으로 투명 PNG)
CSS = """@import url('https://fonts.googleapis.com/css2?family=Oswald:wght@500;700&family=Do+Hyeon&family=Montserrat:wght@600;700&display=swap');
*{margin:0;box-sizing:border-box}html,body{width:1080px;height:1920px;background:transparent;overflow:hidden}
body{position:relative;color:#fff;background:linear-gradient(180deg,rgba(0,0,0,.78) 0%,rgba(0,0,0,.62) 42%,rgba(0,0,0,.12) 54%,rgba(0,0,0,.72) 63%,rgba(0,0,0,.78) 86%,rgba(0,0,0,.88) 100%);font-family:'Do Hyeon',sans-serif}
.top{position:absolute;top:150px;left:0;right:0;text-align:center}
.brand{font:700 44px/1 'Montserrat';letter-spacing:.32em;padding-left:.32em}
.brand b{color:%PINK%}
.rule{width:64px;height:3px;background:%PINK%;margin:30px auto 0}
.sub{margin-top:26px;font:600 26px/1 'Montserrat';letter-spacing:.3em;color:#bbb;padding-left:.3em}
.mid{position:absolute;top:470px;left:70px;right:70px;text-align:center}
.step{font:500 34px/1 'Oswald';letter-spacing:.2em;color:%PINK%}
.title{margin-top:34px;font-size:104px;line-height:1.1}
.chip{display:inline-block;margin-top:56px;padding:22px 46px;border-radius:999px;font-size:62px;line-height:1}
.chip.o{border:3px solid #fff}
.chip.m{background:%PINK%;color:#1A1A1A}
.note{margin-top:30px;font-size:40px;color:#d7dbde}
.bot{position:absolute;bottom:170px;left:0;right:0;text-align:center}
.url{font:600 40px/1 'Montserrat';letter-spacing:.06em}
.url span{color:%PINK%}
.big{font-size:118px;line-height:1.15}
.big em{font-style:normal;color:%PINK%}
.btn{display:inline-block;margin-top:70px;padding:30px 64px;background:%PINK%;color:#1A1A1A;font:700 46px/1 'Montserrat';letter-spacing:.04em}
.free{margin-top:36px;font-size:44px;color:#d7dbde}
""".replace("%PINK%", PINK)
TOP = '<div class="top"><div class="brand">LADIDA <b>WEDDING</b></div><div class="rule"></div><div class="sub">축가 MR 만들기</div></div>'
BOT = '<div class="bot"><div class="url">ladidalab.com<span>/wedding</span></div></div>'
t = html.escape(title)
pages = {
    "o1": f'{TOP}<div class="mid"><div class="step">01 · ORIGINAL</div><div class="title">{t}</div><div class="chip o">원곡</div><div class="note">보컬이 있는 원곡</div></div>{BOT}',
    "o2": f'{TOP}<div class="mid"><div class="step">02 · MR</div><div class="title">{t}</div><div class="chip m">{html.escape(mr_label)}</div><div class="note">보컬 제거 · 축가 MR</div></div>{BOT}',
    "o3": f'{TOP}<div class="mid" style="top:640px"><div class="big">축가 MR,<br><em>1분</em>이면 끝</div><div class="btn">ladidalab.com/wedding</div><div class="free">보컬 제거 · 키 조절 · 자르기 · 페이드<br>지금 Beta 무료</div></div>',
}
for k, body in pages.items():
    p = w / f"{k}.html"
    p.write_text(f"<!doctype html><meta charset=utf-8><style>{CSS}</style>{body}", encoding="utf-8")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--default-background-color=00000000",
                    "--window-size=1080,1920", "--virtual-time-budget=4000", f"--screenshot={w / (k + '.png')}", p.as_uri()],
                   check=True, capture_output=True)

# ---- 배경: 흑백 사진 + 어두운 막
ff("-i", str(HERO), "-vf", "scale=-2:1920,crop=1080:1920,format=gray,eq=contrast=1.05,format=rgb24,colorchannelmixer=rr=.27:gg=.27:bb=.27",
   "-frames:v", "1", str(w / "bg.png"))

WAVE_Y = 1240
WW, WH, NB = 940, 330, 56
def wave_raw(audio, played, dur):
    """막대 파형: 재생된 부분은 색, 남은 부분은 회색 + 재생 위치 선."""
    y, sr = sf.read(str(audio), always_2d=True); m = y.mean(1)
    hop = len(m) // NB
    r = np.sqrt((m[: hop * NB].reshape(NB, hop) ** 2).mean(1)); r = r / (r.max() + 1e-9)
    hs = np.maximum(0.06, r ** 0.8) * (WH - 10)
    bw = WW / NB; gap = 6
    nf = int(round(dur * 30)); raw = w / f"{audio.stem}.raw"
    with raw.open("wb") as f:
        for k in range(nf):
            fr = np.zeros((WH, WW, 4), np.uint8); pos = k / nf * WW
            for i, h in enumerate(hs):
                x0 = int(i * bw + gap / 2); x1 = int((i + 1) * bw - gap / 2)
                y0 = int((WH - h) / 2); y1 = int((WH + h) / 2)
                fr[y0:y1, x0:x1] = played if x1 <= pos else (120, 120, 120, 150)
            px = min(WW - 3, int(pos)); fr[:, px:px + 3] = (255, 255, 255, 255)
            f.write(fr.tobytes())
    return raw

def seg(i, dur, audio, color):
    if color:
        raw = wave_raw(audio, color, dur)
        vf = f"[0:v]format=rgba[bg];[bg][2:v]overlay=0:0[b];[b][3:v]overlay=70:{WAVE_Y},format=yuv420p[v]"
        extra = ["-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{WW}x{WH}", "-r", "30", "-i", str(raw)]
    else:
        vf = "[0:v]format=rgba[bg];[bg][2:v]overlay=0:0,format=yuv420p[v]"; extra = []
    ff("-loop", "1", "-t", str(dur), "-r", "30", "-i", str(w / "bg.png"), "-i", str(audio), "-i", str(w / f"o{i}.png"), *extra,
       "-filter_complex", vf, "-map", "[v]", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
       "-c:a", "aac", "-b:a", "192k", "-t", str(dur), str(w / f"s{i}.mp4"))

seg(1, SEG, w / "a1f.wav", (255, 255, 255, 255))
seg(2, SEG, w / "a2f.wav", (255, 61, 127, 255))
seg(3, END, w / "a3.wav", None)
(w / "list.txt").write_text("".join(f"file 's{i}.mp4'\n" for i in (1, 2, 3)))
out_dir.mkdir(parents=True, exist_ok=True)
ff("-f", "concat", "-safe", "0", "-i", str(w / "list.txt"), "-c", "copy", str(out_dir / f"short_{name}.mp4"))
print("done", out_dir / f"short_{name}.mp4")
