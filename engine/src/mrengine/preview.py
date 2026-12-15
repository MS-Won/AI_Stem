"""조정 화면 미리듣기 파일: 저음질 모노 64kbps MP3(대표 결정 2026-12-16).

워터마크 소리는 보컬 제거 툴로 쉽게 지워져 뺐다. 대신 결제 전에 듣는 소리는 모두 이 품질로만 준다.
고음질(WAV·320kbps)은 완성본 받기에서만 준다.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

PREVIEW_KBPS = 64


def preview_name(name: str) -> str:
    stem = name.rsplit(".", 1)[0]
    if stem == "mr_restored":
        stem = "mr"
    return f"{stem}_preview.mp3"


def make_preview(src: Path, dst: Path) -> None:
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src),
         "-ac", "1", "-ar", "44100", "-b:a", f"{PREVIEW_KBPS}k", str(dst)],
        check=True, capture_output=True, timeout=600,
    )
