"""MusicXML → PDF·쪽 그림(PNG)·악보 연주 MP3. MuseScore 4를 별도 프로그램으로 실행한다(대표 PC에 설치).

경로는 MRENGINE_MSCORE 환경변수, 없으면 기본 설치 위치. 없으면 악보를 건너뛴다(작업은 그대로 완료).
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Callable

DEFAULT_MSCORE = Path(r"C:\Program Files\MuseScore 4\bin\MuseScore4.exe")
MAX_PAGES = 12
PNG_DPI = 150  # A4 폭 약 1240px: 휴대폰·PC 화면에 충분, 쪽당 수백 KB 이하
TIMEOUT_S = 300


def musescore_path() -> Path | None:
    p = Path(os.environ.get("MRENGINE_MSCORE", str(DEFAULT_MSCORE)))
    return p if p.exists() else None


def render_musescore(xml: Path, dest: Path, name: str, mscore: Path,
                     run: Callable = subprocess.run, max_pages: int = MAX_PAGES) -> dict:
    """{"pdf": Path, "mp3": Path | None, "pages": [Path]}. PDF가 안 나오면 RuntimeError."""
    dest.mkdir(parents=True, exist_ok=True)
    jobs = [(f"{name}.pdf", []), (f"{name}.png", ["-r", str(PNG_DPI)]), (f"{name}.mp3", [])]
    for out, extra in jobs:
        try:
            run([str(mscore), *extra, "-o", str(dest / out), str(xml)], check=False, timeout=TIMEOUT_S,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            pass  # 아래에서 파일이 있는지로 판단한다
    pdf = dest / f"{name}.pdf"
    if not pdf.exists():
        raise RuntimeError("MuseScore가 PDF를 만들지 못했습니다")
    pages = []
    i = 1
    while (p := dest / f"{name}-{i}.png").exists():
        if i <= max_pages:
            pages.append(p)
        else:
            p.unlink()
        i += 1
    mp3 = dest / f"{name}.mp3"
    return {"pdf": pdf, "mp3": mp3 if mp3.exists() else None, "pages": pages}
