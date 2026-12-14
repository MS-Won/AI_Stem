"""축가 완성본 굽기 (대표 결정 2026-12-14, 계획 docs/superpowers/plans/2026-12-14-wedding-mvp.md).

복구 MR과 보컬 트랙(원곡 − MR, 작업 결과 vocals.mp3)에서 본식용 MR(WAV·MP3), 한 키 낮은 예비본, 연습용 가이드 MR을 만든다.
- 편집: 남길 구간들을 같은 전력 교차 페이드로 잇고, 끝 페이드를 건다. 기본값은 자르지 않음.
- 가이드 MR = MR + g·보컬. 보컬만 작게 남긴다(새 모델 없음, 원곡 파일이 지워진 뒤에도 됨).
- 음량: −14 LUFS 쪽으로 맞추되 피크 0.89(약 −1 dBFS)에서 멈춘다. 엔진 MR의 '낮추기만' 규칙은
  축가 완성본에만 예외다(식장에서 조용한 곡이 안 들리는 문제, 품질팀 12-14).
- 엔진 규칙 '출력 길이 = 입력 길이'와 A1은 엔진 MR 규칙이다. 완성본 길이는 사용자가 고른 길이다.
"""
from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np

from mrengine.audio_io import SR, fit_length, load_audio, write_mp3, write_wav
from mrengine.keyshift import KEY_MAX, KEY_MIN, TEMPO_MAX, TEMPO_MIN, transform

FADE_OUT_CHOICES = (0.0, 3.0, 5.0, 8.0)
FADE_IN_CHOICES = (0.0, 1.0, 2.0, 3.0)  # 시작 페이드 인(Basic, 대표 결정 12-15)
TARGET_LUFS = -14.0
PEAK_CEILING = 0.89
DEFAULT_GUIDE_DB = -12.0

# 미리듣기: 30초 대신 전곡을 들려주되 'Ladida Wedding' 목소리를 일정 간격으로 넣는다(대표 결정 12-14).
# 소리 파일은 Windows 음성(Zira)으로 만든 임시본이다. 출시 전 대표 목소리나 상업 사용이 확실한 음성으로 바꾼다.
WATERMARK_FILE = Path(__file__).parent / "assets" / "watermark_ladida_wedding.wav"
WATERMARK_FIRST_S = 8.0
WATERMARK_EVERY_S = 20.0
WATERMARK_PEAK = 0.45


@dataclass
class Edit:
    keep: list[tuple[float, float]] = field(default_factory=list)  # 비면 곡 전체
    xfade_s: float = 0.06
    fade_out_s: float = 0.0
    fade_in_s: float = 0.0
    tempo_pct: int = 0  # 빠르기 ±10%(Advanced, 12-15). 음정은 그대로


def validate_edit(edit: Edit, duration_s: float) -> list[tuple[float, float]]:
    """검사한 남길 구간 목록을 돌려준다. 잘못되면 ValueError."""
    if edit.fade_out_s not in FADE_OUT_CHOICES:
        raise ValueError(f"끝 페이드: {edit.fade_out_s}")
    if edit.fade_in_s not in FADE_IN_CHOICES:
        raise ValueError(f"시작 페이드: {edit.fade_in_s}")
    t = edit.tempo_pct
    if isinstance(t, bool) or not isinstance(t, int) or not TEMPO_MIN <= t <= TEMPO_MAX:
        raise ValueError(f"빠르기: {t}")
    if not 0.0 <= edit.xfade_s <= 0.5:
        raise ValueError(f"교차 페이드: {edit.xfade_s}")
    keep = [(float(a), float(b)) for a, b in edit.keep] or [(0.0, duration_s)]
    prev_end = -1.0
    for a, b in keep:
        if not (0.0 <= a < b <= duration_s + 0.01):
            raise ValueError(f"구간이 곡 밖이거나 거꾸로: {a}~{b}")
        if a < prev_end:
            raise ValueError(f"구간이 겹침: {a}")
        if len(keep) > 1 and b - a < 2 * edit.xfade_s + 0.1:
            raise ValueError(f"구간이 너무 짧음: {a}~{b}")
        prev_end = b
    total = sum(b - a for a, b in keep)
    if (edit.fade_out_s or edit.fade_in_s) and total < edit.fade_out_s + edit.fade_in_s + 1.0:
        raise ValueError("끝 페이드보다 곡이 짧음")
    return keep


def apply_edit(x: np.ndarray, edit: Edit, duration_s: float) -> np.ndarray:
    keep = validate_edit(edit, duration_s)
    n = x.shape[1]
    segs = [x[:, int(a * SR): min(int(b * SR), n)] for a, b in keep]
    out = segs[0].copy()
    xf = int(edit.xfade_s * SR)
    if len(segs) > 1 and xf > 0:
        t = np.linspace(0.0, np.pi / 2, xf, dtype=np.float32)
        fo, fi = np.cos(t), np.sin(t)  # 같은 전력
    for s in segs[1:]:
        if xf > 0:
            out[:, -xf:] = out[:, -xf:] * fo + s[:, :xf] * fi
            out = np.concatenate([out, s[:, xf:]], axis=1)
        else:
            out = np.concatenate([out, s], axis=1)
    if edit.fade_out_s:
        k = min(int(edit.fade_out_s * SR), out.shape[1])
        out[:, -k:] *= np.linspace(1.0, 0.0, k, dtype=np.float32)
    if edit.fade_in_s:
        k = min(int(edit.fade_in_s * SR), out.shape[1])
        out[:, :k] *= np.linspace(0.0, 1.0, k, dtype=np.float32)
    return out.astype(np.float32, copy=False)


def guide_mix(mr: np.ndarray, vocals: np.ndarray, vocal_db: float = DEFAULT_GUIDE_DB) -> np.ndarray:
    g = 10 ** (vocal_db / 20)
    return (mr + g * vocals).astype(np.float32)


def load_watermark() -> np.ndarray:
    return load_audio(WATERMARK_FILE)


def add_watermark(x: np.ndarray, mark: np.ndarray) -> np.ndarray:
    """곡 전체에 걸쳐 일정 간격으로 워터마크 소리를 얹는다. 피크는 PEAK_CEILING 아래로."""
    m = mark.mean(axis=0) if mark.ndim == 2 else mark
    peak = float(np.abs(m).max()) or 1.0
    m = (m / peak * WATERMARK_PEAK).astype(np.float32)
    y = x.astype(np.float32, copy=True)
    n = y.shape[1]
    t = WATERMARK_FIRST_S
    while int(t * SR) < n:
        a = int(t * SR)
        b = min(a + m.shape[0], n)
        y[:, a:b] += m[: b - a]
        t += WATERMARK_EVERY_S
    top = float(np.abs(y).max())
    if top > PEAK_CEILING:
        y *= PEAK_CEILING / top
    return y


def spare_key(key: int) -> int | None:
    k = key - 1
    return k if KEY_MIN <= k <= KEY_MAX else None


def _k(n: int) -> str:
    return "k0" if n == 0 else f"k{'p' if n > 0 else 'm'}{abs(n)}"


def _t(tempo_pct: int) -> str:
    return "" if tempo_pct == 0 else f"_t{'p' if tempo_pct > 0 else 'm'}{abs(tempo_pct)}"


def output_names(key: int, tempo_pct: int = 0) -> dict[str, str]:
    t = _t(tempo_pct)
    names = {
        "mr_wav": f"wedding_mr_{_k(key)}{t}.wav",
        "mr_mp3": f"wedding_mr_{_k(key)}{t}.mp3",
        "guide_mp3": f"wedding_guide_{_k(key)}{t}.mp3",
        "preview_mp3": f"wedding_preview_{_k(key)}{t}.mp3",
    }
    s = spare_key(key)
    if s is not None:
        names["spare_mp3"] = f"wedding_mr_spare_{_k(s)}{t}.mp3"
    return names


_LUFS_RE = re.compile(r"I:\s+(-?\d+(?:\.\d+)?) LUFS")


def measure_lufs(path: Path) -> float:
    """ffmpeg ebur128 통합 음량(LUFS)."""
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    found = _LUFS_RE.findall(r.stderr)
    if not found:
        raise RuntimeError("음량 측정 실패")
    return float(found[-1])


def loudness_gain(lufs: float, peak: float, target: float = TARGET_LUFS, ceiling: float = PEAK_CEILING) -> float:
    g = 10 ** ((target - lufs) / 20)
    if peak > 0 and peak * g > ceiling:
        g = ceiling / peak
    return g


def _normalize(x: np.ndarray, work: Path, name: str) -> np.ndarray:
    tmp = work / f"{name}_measure.wav"
    write_wav(tmp, x)
    g = loudness_gain(measure_lufs(tmp), float(np.abs(x).max()))
    return (x * g).astype(np.float32)


ShiftFn = Callable[[Path, Path, int], None]


def render_package(
    mr_path: Path,
    vocals_path: Path,
    out_dir: Path,
    *,
    edit: Edit,
    key: int = 0,
    guide_db: float = DEFAULT_GUIDE_DB,
    shift: ShiftFn | None = None,
) -> dict[str, Path]:
    """완성본 파일들을 out_dir에 쓰고 {종류: 경로}를 돌려준다. 경로는 ASCII여야 한다."""
    if not (KEY_MIN <= key <= KEY_MAX) or isinstance(key, bool):
        raise ValueError(f"키: {key}")
    out_dir = Path(out_dir)
    work = out_dir / "_work"
    work.mkdir(parents=True, exist_ok=True)
    try:
        mr = load_audio(mr_path)
        vocals = fit_length(load_audio(vocals_path), mr.shape[1])
        if vocals.shape[0] != mr.shape[0]:
            vocals = np.broadcast_to(vocals.mean(axis=0, keepdims=True), mr.shape).copy()
        duration = mr.shape[1] / SR
        main = _normalize(apply_edit(mr, edit, duration), work, "main")
        guide = _normalize(apply_edit(guide_mix(mr, vocals, guide_db), edit, duration), work, "guide")

        tempo = edit.tempo_pct

        def conv(src: Path, dst: Path, n: int) -> None:
            if shift is not None:
                shift(src, dst, n)  # 테스트용 가짜 변환(키만)
            else:
                transform(src, dst, n, tempo)

        names = output_names(key, tempo)
        out = {k: out_dir / v for k, v in names.items()}
        main_wav, guide_wav = work / "main.wav", work / "guide.wav"
        write_wav(main_wav, main)
        write_wav(guide_wav, guide)
        if key == 0 and tempo == 0:
            shutil.copyfile(main_wav, out["mr_wav"])
            write_mp3(out["mr_mp3"], main)
            write_mp3(out["guide_mp3"], guide)
        else:
            conv(main_wav, out["mr_wav"], key)
            conv(main_wav, out["mr_mp3"], key)
            conv(guide_wav, out["guide_mp3"], key)
        # 미리듣기: 고른 키·길이 그대로의 전곡 + 워터마크(결제 전 들어 보기용)
        final = load_audio(out["mr_wav"])
        write_mp3(out["preview_mp3"], add_watermark(final, load_watermark()))
        if "spare_mp3" in out:
            conv(main_wav, out["spare_mp3"], spare_key(key))
        return out
    finally:
        shutil.rmtree(work, ignore_errors=True)
