"""실제 곡 드럼 악보 청취 자료 (2026-12-26 연구). 분리된 드럼 트랙 → 우리 모델 채보 → 드럼 악보(PNG·PDF·MusicXML) + 악보대로 연주한 소리.
먼저 곡마다 채보: out/venv_amt/Scripts/python scripts/drumbench/transcribe.py <드럼.mp3> own --file <출력 폴더>/<이름>/hits.json --ckpt <best.pt>
그다음 악보: .venv/Scripts/python scripts/drumbench/real_songs.py <출력 폴더> 이름=드럼.mp3 [이름=드럼.mp3 ...]
"""
from __future__ import annotations
import html
import json
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ENGINE / "src"), str(Path(__file__).resolve().parent)]


def main() -> int:
    import librosa
    from mrengine.score.notation import beat_grid
    from mrengine.score.render import musescore_path, render_musescore
    import drum_notation as D

    out = Path(sys.argv[1])
    rows = []
    for arg in sys.argv[2:]:
        name, src = arg.split("=", 1)
        d = out / name
        hits = json.loads((d / "hits.json").read_text(encoding="utf-8"))
        # 박은 같은 폴더의 복구 MR(곡 전체)에서 찾는다: 드럼 트랙만으로는 드럼이 없는 앞부분에 박이 없다(12-27)
        mix = Path(src).with_name("mr_restored.mp3")
        y, sr = librosa.load(str(mix if mix.exists() else src), sr=22050, mono=True)
        tempo, grid, idx0 = beat_grid(y, sr)
        s, info = D.build_drum_score(hits, grid, idx0, tempo, dur=len(y) / sr)
        D.write_drum_xml(s, d / "drums.musicxml")
        r = render_musescore(d / "drums.musicxml", d, "drums", musescore_path())
        info.update(tempo=round(tempo), pages=len(r["pages"]))
        (d / "info.json").write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
        rows.append((name, Path(src), r, info))
        print(name, info, flush=True)
    parts = ["<!doctype html><meta charset=utf-8><title>드럼 악보 시안</title>",
             "<style>body{font-family:sans-serif;max-width:1100px;margin:auto;padding:16px}img{width:100%;border:1px solid #ddd}"
             "audio{width:100%}h2{margin-top:40px}</style><h1>드럼 악보 시안 (AI 초안)</h1>"
             "<p>곡마다: ① 분리된 드럼 트랙 ② 악보대로 연주한 소리 ③ 악보. ①과 ②를 번갈아 들으며 같은 리듬인지 봐 주세요.</p>"]
    for name, src, r, info in rows:
        rel = lambda p: html.escape(Path(p).relative_to(out).as_posix())  # noqa: E731
        parts.append(f"<h2>{html.escape(name)} — {info['tempo']} BPM, 타격 {info['hits']}개, {info['measures']}마디"
                     f" (앞 쉼표 {info['rest_bars_start']}마디)</h2>")
        parts.append(f"<p>① 분리된 드럼</p><audio controls src='{html.escape(src.resolve().as_uri())}'></audio>")
        if r["mp3"]:
            parts.append(f"<p>② 악보대로 연주</p><audio controls src='{rel(r['mp3'])}'></audio>")
        for pg in r["pages"]:
            parts.append(f"<img src='{rel(pg)}'>")
    (out / "index.html").write_text("\n".join(parts), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
