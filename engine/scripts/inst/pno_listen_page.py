"""피아노 분리기 청취 화면 (연구소 2026-12-24, pno3): 실제 곡 3개에서 분리기 A·B의 피아노와 그로 만든 악보를 나란히.

먼저 pno_score_eval.py로 두 분리기의 실제 곡 피아노(out/research/score_piano/pno2/<이름>/<곡>.wav)를 만든 뒤:
    cd engine && .venv/Scripts/python scripts/inst/pno_listen_page.py pno1 pno3_6k
    (오래 걸리면 이름 하나씩 --only로 악보만 먼저 만들고, 마지막에 이름 전부로 화면을 만든다)

곡마다 운영 Score와 똑같이 악보를 만든다(piano = 분리 피아노, other = 피아노+그 밖 − 피아노, 박은 반주 창).
출력 out/research/score_piano/listen/index.html (+ 이름/곡/score/*). 비교 기준 C 피아노는 측정 전용.
"""
from __future__ import annotations

import html
import json
import shutil
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ENGINE / "src"))
from mrengine.audio_io import load_audio, write_mp3  # noqa: E402
from mrengine.score import make_piano_score  # noqa: E402
from mrengine.score.render import musescore_path, render_musescore  # noqa: E402
from mrengine.score.transcribe import load_transkun  # noqa: E402

RES = ENGINE / "out" / "research" / "score_piano"
REAL = RES / "real2"
SRC = RES / "pno2"
OUT = RES / "listen"
SONGS = {"curry": "카레", "seasons": "Seasons of Love", "gethsemane": "겟세마네"}


def build(name: str, song: str, transcribe, render) -> dict:
    d = OUT / name / song
    d.mkdir(parents=True, exist_ok=True)
    piano = load_audio(SRC / name / f"{song}.wav")
    po = load_audio(REAL / song / "po_win.wav")
    m = min(piano.shape[1], po.shape[1])
    write_mp3(d / "piano.mp3", piano[:, :m])
    write_mp3(d / "other.mp3", po[:, :m] - piano[:, :m])
    shutil.copyfile(REAL / song / "mr_win.wav", d / "mr_restored.wav")
    return make_piano_score(d, transcribe, render)


def audio(label: str, src: str) -> str:
    return f'<div class="a"><span>{html.escape(label)}</span><audio controls preload="none" src="{src}"></audio></div>'


def main() -> int:
    only = "--only" in sys.argv
    names = [a for a in sys.argv[1:] if a != "--only"]
    mscore = musescore_path()
    assert mscore, "MuseScore 4가 없습니다"
    transcribe = load_transkun("cuda")
    render = lambda xml, dest, nm: render_musescore(xml, dest, nm, mscore)  # noqa: E731
    f = OUT / "info.json"
    info = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    for n in names:  # 이미 만든 악보는 다시 만들지 않는다(--only로 하나씩 나눠 돌릴 수 있게)
        for s in SONGS:
            if s not in info.get(n, {}):
                info.setdefault(n, {})[s] = build(n, s, transcribe, render)
                f.write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    if only:
        return 0
    rows = []
    for s, title in SONGS.items():
        cols = []
        for n in names:
            sc = OUT / n / s / "score"
            imgs = "".join(f'<a href="{n}/{s}/score/{p.name}" target="_blank"><img src="{n}/{s}/score/{p.name}"></a>'
                           for p in sorted(sc.glob("score_piano-*.png")))
            meta = info[n][s].get("score", info[n][s])
            cols.append(f'<div class="c"><h3>{html.escape(n)}</h3>'
                        + audio("분리된 피아노", f"{n}/{s}/piano.mp3")
                        + audio("악보대로 연주", f"{n}/{s}/score/score_piano.mp3")
                        + f'<p class="m">{html.escape(json.dumps(meta, ensure_ascii=False))}</p>{imgs}</div>')
        rows.append(f'<section><h2>{html.escape(title)}</h2>'
                    + audio("① 원곡", f"../real2/{s}/orig_win.mp3")
                    + audio("비교 기준 C 피아노(운영 불가, 측정 전용)", f"../real2/{s}/sw_piano.mp3")
                    + f'<div class="g">{"".join(cols)}</div></section>')
    page = f"""<!doctype html><html lang="ko"><meta charset="utf-8"><title>피아노 분리기 청취: {' vs '.join(names)}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:1400px;margin:24px auto;padding:0 16px;color:#222}}
section{{border-top:2px solid #ddd;padding:12px 0}}.g{{display:grid;grid-template-columns:repeat({len(names)},1fr);gap:16px}}
.a{{display:flex;align-items:center;gap:8px;margin:4px 0}}.a span{{min-width:220px;font-size:14px}}
img{{width:100%;border:1px solid #ccc;margin-top:6px}}.m{{font-size:12px;color:#666}}</style>
<h1>피아노 분리기 청취: {' vs '.join(html.escape(n) for n in names)}</h1>
<p>곡마다 원곡을 듣고, 분리된 피아노가 원곡 피아노를 빠짐없이 담았는지, 악보가 원곡과 가까운지 비교해 주세요.</p>
{''.join(rows)}</html>"""
    (OUT / "index.html").write_text(page, encoding="utf-8")
    print(OUT / "index.html")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
