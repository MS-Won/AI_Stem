"""품질 분석 1단계: 처리 중에 수치만 뽑는다(설계 docs/superpowers/specs/2026-12-03-quality-data-analysis-design.md).

- 소리를 바꾸지 않는다. 결과 파일을 다 쓴 뒤 한 번만 계산한다.
- 대표 결정(2026-12-04): 분석 기록은 사용자와 끊는다. 파일 이름·경로·작업 번호를 결과에 넣지 않고,
  작업 기록과 짝짓기 어렵게 값을 거칠게 남긴다(길이 10초 단위, dB 소수 둘째, 비율 소수 넷째).
- analyze()는 절대 예외를 내지 않는다. 실패하면 예외 종류만 남긴다(메시지에 경로가 들어갈 수 있어서).
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
from scipy.signal import lfilter, welch

from mrengine.audio_io import SR
from mrengine.spectral import stft

SCHEMA_VERSION = 1

CLIP_LEVEL = 0.999        # 이 크기 이상인 샘플을 클리핑으로 센다
CUTOFF_DROP_DB = 50.0     # 2~8kHz 중앙값보다 이만큼 낮아지면 그 위는 '잘린' 것으로 본다
HOLLOW_REF_S = 3.0        # 보컬 구간 앞뒤로 이 길이의 반주 구간을 기준으로 삼는다
HOLLOW_MIN_S = 0.5        # 기준·구간이 이보다 짧으면 그 구간은 건너뛴다
A1_TOL_DB = 1.0           # MR 칸이 원곡 칸보다 이만큼 넘게 크면 A1 위반
A1_FLOOR = 1e-5           # 원곡 최대 크기 대비 이 아래 칸은 무음으로 보고 세지 않는다
A1_BLOCK_S = 60.0         # 메모리를 아끼려고 이 길이씩 나눠 STFT

_FORMATS = {"mov,mp4,m4a,3gp,3g2,mj2": "m4a"}


def _db(x: float) -> float:
    return float(20 * np.log10(x)) if x > 0 else float("-inf")


def _r(x, nd: int):
    if x is None:
        return None
    x = float(x)
    return round(x, nd) if np.isfinite(x) else None


# ── 파일 정보 ──
def probe_file(path: str | Path) -> dict:
    """ffprobe로 형식·코덱·비트레이트·샘플레이트·채널. 파일 이름과 경로는 넣지 않는다."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe", "-select_streams", "a:0",
         "-show_entries", "stream=codec_name,sample_rate,channels,bit_rate:format=format_name,bit_rate",
         "-of", "json", str(path)],
        capture_output=True, check=True,
    ).stdout
    info = json.loads(out.decode(errors="replace") or "{}")
    stream = (info.get("streams") or [{}])[0]
    fmt = info.get("format", {})
    br = stream.get("bit_rate") or fmt.get("bit_rate")
    name = fmt.get("format_name", "")
    return {
        "format": _FORMATS.get(name, name),
        "codec": stream.get("codec_name"),
        "bit_rate_kbps": round(int(br) / 1000) if br else None,
        "sample_rate": int(stream["sample_rate"]) if stream.get("sample_rate") else None,
        "channels": int(stream["channels"]) if stream.get("channels") else None,
    }


def cutoff_hz(mix: np.ndarray) -> float | None:
    """고음역 차단 주파수: 평균 스펙트럼이 2~8kHz 중앙값보다 CUTOFF_DROP_DB 넘게 낮지 않은 가장 높은 주파수.
    128k MP3·영상 추출은 16kHz 근처에서 잘린다."""
    mono = mix.mean(axis=0)
    if not np.any(mono):
        return None
    f, p = welch(mono, fs=SR, nperseg=4096)
    db = 10 * np.log10(p + 1e-30)
    db = np.convolve(np.pad(db, 4, mode="edge"), np.ones(9) / 9, mode="valid")  # 0 패딩은 끝을 들어 올린다
    ref = np.median(db[(f >= 2000) & (f <= 8000)])
    above = np.nonzero(db > ref - CUTOFF_DROP_DB)[0]
    return float(f[above[-1]]) if above.size else None


def _biquad_highshelf(fs: float):
    g, q, fc = 3.999843853973347, 0.7071752369554196, 1681.974450955533
    a = 10 ** (g / 40)
    w0 = 2 * np.pi * fc / fs
    alpha = np.sin(w0) / (2 * q)
    c, sa = np.cos(w0), 2 * np.sqrt(a) * alpha
    b = [a * ((a + 1) + (a - 1) * c + sa), -2 * a * ((a - 1) + (a + 1) * c), a * ((a + 1) + (a - 1) * c - sa)]
    den = [(a + 1) - (a - 1) * c + sa, 2 * ((a - 1) - (a + 1) * c), (a + 1) - (a - 1) * c - sa]
    return np.array(b) / den[0], np.array(den) / den[0]


def _biquad_highpass(fs: float):
    q, fc = 0.5003270373238773, 38.13547087602444
    w0 = 2 * np.pi * fc / fs
    alpha = np.sin(w0) / (2 * q)
    c = np.cos(w0)
    b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]
    den = [1 + alpha, -2 * c, 1 - alpha]
    return np.array(b) / den[0], np.array(den) / den[0]


def integrated_lufs(mix: np.ndarray) -> float | None:
    """ITU-R BS.1770 통합 음량(K 가중, 400ms 블록, 절대 -70·상대 -10 게이트). 좌우 채널 가중치는 1."""
    x = mix.astype(np.float64)
    for b, a in (_biquad_highshelf(SR), _biquad_highpass(SR)):
        x = lfilter(b, a, x, axis=1)
    block, step = int(0.4 * SR), int(0.1 * SR)
    if x.shape[1] < block:
        return None
    sq = np.concatenate([np.zeros((x.shape[0], 1)), np.cumsum(x**2, axis=1)], axis=1)
    starts = np.arange(0, x.shape[1] - block + 1, step)
    z = ((sq[:, starts + block] - sq[:, starts]) / block).sum(axis=0)  # 블록별 채널 합
    with np.errstate(divide="ignore"):
        loud = -0.691 + 10 * np.log10(z)
    z = z[loud > -70]
    if z.size == 0:
        return None
    rel = -0.691 + 10 * np.log10(z.mean()) - 10
    z = z[-0.691 + 10 * np.log10(z) > rel]
    return float(-0.691 + 10 * np.log10(z.mean()))


def signal_info(mix: np.ndarray) -> dict:
    peak = float(np.max(np.abs(mix))) if mix.size else 0.0
    return {
        "cutoff_hz": cutoff_hz(mix),
        "lufs": integrated_lufs(mix),
        "peak_dbfs": _db(peak) if peak > 0 else None,
        "clip_ratio": float(np.mean(np.abs(mix) >= CLIP_LEVEL)) if mix.size else 0.0,
    }


# ── 품질 점수 ──
def _vocal_mask(sections: list[dict], n: int) -> np.ndarray:
    m = np.zeros(n, bool)
    for s in sections:
        m[int(s["start_s"] * SR) : int(s["end_s"] * SR)] = True
    return m


def _rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(x, dtype=np.float64)))) if x.size else 0.0


def hollow_drop_db(mr: np.ndarray, sections: list[dict]) -> tuple[float | None, float | None]:
    """보컬 구간의 MR 음량이 앞뒤 HOLLOW_REF_S초 반주 구간(다른 보컬 구간 제외)보다 낮은 정도(dB).
    중앙값과 최댓값. 대표 피드백 '갑자기 작아지고 먹먹해짐'을 잰다."""
    n = mr.shape[1]
    vocal = _vocal_mask(sections, n)
    ref_n, min_n = int(HOLLOW_REF_S * SR), int(HOLLOW_MIN_S * SR)
    drops = []
    for s in sections:
        a, b = int(s["start_s"] * SR), min(int(s["end_s"] * SR), n)
        if b - a < min_n:
            continue
        idx = np.r_[max(0, a - ref_n) : a, b : min(n, b + ref_n)]
        idx = idx[~vocal[idx]]
        if idx.size < min_n:
            continue
        ref, seg = _rms(mr[:, idx]), _rms(mr[:, a:b])
        if ref <= 0:
            continue
        drops.append(min(60.0, _db(ref) - _db(seg)) if seg > 0 else 60.0)
    if not drops:
        return None, None
    return float(np.median(drops)), float(np.max(drops))


def a1_violation_ratio(mix: np.ndarray, mr: np.ndarray) -> float | None:
    """최종 MR에서 원곡보다 A1_TOL_DB 넘게 큰 시간·주파수 칸의 비율(무음 칸 제외). 감시만 한다."""
    peak = float(np.max(np.abs(mix))) if mix.size else 0.0
    if peak <= 0:
        return None
    tol = 10 ** (A1_TOL_DB / 20)
    block = int(A1_BLOCK_S * SR)
    floor = A1_FLOOR * peak  # scipy STFT 크기는 사인 진폭의 절반쯤이라 샘플 피크와 같은 눈금으로 본다
    viol = active = 0
    for c in range(mix.shape[0]):
        for start in range(0, mix.shape[1], block):
            m = np.abs(stft(mix[c : c + 1, start : start + block]))
            r = np.abs(stft(mr[c : c + 1, start : start + block]))
            act = (m > floor) | (r > floor)
            active += int(act.sum())
            viol += int((act & (r > m * tol)).sum())
    return viol / active if active else None


def quality(mix: np.ndarray, restored: np.ndarray, report: dict) -> dict:
    sections = report.get("sections", [])
    spans = report.get("residual_spans", [])
    duration = float(report.get("duration_s") or mix.shape[1] / SR)
    vocal_s = sum(s["end_s"] - s["start_s"] for s in sections)
    choir = [(s, a) for s, a in zip(sections, report.get("restore_amount", [])) if s["kind"] == "choir"]
    choir_s = sum(s["end_s"] - s["start_s"] for s in sections if s["kind"] == "choir")
    span_s = sum(s["end_s"] - s["start_s"] for s in spans)
    med, mx = hollow_drop_db(restored, sections)
    amounts = [a for _, a in choir]
    return {
        "leftover_vocal_ratio": span_s / vocal_s if vocal_s > 0 else None,
        "leftover_vocal_db": float(np.mean([s["level_db"] for s in spans])) if spans else None,
        "hollow_drop_db_median": med,
        "hollow_drop_db_max": mx,
        "restore_amount_mean": float(np.mean(amounts)) if amounts else None,
        "restore_amount_max": float(np.max(amounts)) if amounts else None,
        "a1_violation_ratio": a1_violation_ratio(mix, restored),
        "choir_ratio": choir_s / duration if duration > 0 else 0.0,
    }


def _coarse_quality(q: dict) -> dict:
    return {k: _r(v, 4 if "ratio" in k else 2) for k, v in q.items()}


def analyze(input_path: str | Path, mix: np.ndarray, restored: np.ndarray, report: dict) -> dict:
    """파일 정보(4.1)와 품질 점수(4.2). 예외를 내지 않는다."""
    file_info: dict = {"duration_10s": int(round(float(report.get("duration_s") or 0) / 10) * 10)}
    try:
        file_info.update(probe_file(input_path))
    except Exception as e:
        file_info["probe_error"] = type(e).__name__
    try:
        si = signal_info(mix)
        file_info.update({
            "cutoff_hz": _r(si["cutoff_hz"], 0),
            "lufs": _r(si["lufs"], 2),
            "peak_dbfs": _r(si["peak_dbfs"], 2),
            "clip_ratio": _r(si["clip_ratio"], 4),
        })
    except Exception as e:
        file_info["signal_error"] = type(e).__name__
    try:
        q = _coarse_quality(quality(mix, restored, report))
    except Exception as e:
        q = {"error": type(e).__name__}
    return {"schema_version": SCHEMA_VERSION, "file_info": file_info, "quality": q}
