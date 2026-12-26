"""전체 흐름: 분리 -> 앙상블 -> 구간 검출 -> 합창 복구 -> 음량 복구 -> 잔여 스캔 -> 저장."""
from __future__ import annotations

from typing import Callable
import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from mrengine import loudness as loudness_mod
from mrengine.analyze import analyze
from mrengine import residual as residual_mod
from mrengine import restore as restore_mod
from mrengine import sections as sections_mod
from mrengine import separate as separate_mod
from mrengine.audio_io import SR, load_audio, write_mp3, write_wav
from mrengine.ensemble import EnsembleMethod, ensemble
from mrengine.loudness import finalize, restore_section_loudness
from mrengine.residual import scan_and_reduce
from mrengine.restore import restore_choir
from mrengine.sections import detect_vocal_sections
from mrengine.crowd import CrowdRemover, remove_crowd
from mrengine.separate import Separator, Stems
from mrengine.stems import EXTRA_STEMS, STEM_NAMES, InstrumentsFailed, StemSplitter, split_restored
from mrengine.spectral import frame_times


@dataclass
class PipelineConfig:
    strength: float = 0.5
    ensemble_method: EnsembleMethod = "avg"
    max_gain_db: float = 1.5  # 12-10 합창 시험지(정답 MR)로 6 → 1.5 (대표 확정)
    residual_threshold_db: float = -30.0
    write_mp3: bool = True
    residual: bool = True  # False면 잔여 보컬 스캔(재분리, 가장 느림)을 건너뛴다. Phase 0 조합 탐색용
    crowd: bool = True  # 관객 제거기를 받았을 때 MR에서 박수·환호를 걷어 낸다(12-13)


def separate_all(mix: np.ndarray, separators: list[Separator]) -> list[Stems]:
    """분리기마다 한 번씩 분리한다. 결과를 캐시해 run_pipeline(stems=...)에 재사용할 수 있다."""
    return [s.separate(mix) for s in separators]


def finalize_pair(baseline: np.ndarray, restored: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """두 MR을 같은 배율로 피크 처리한다. 따로 정규화하면 음량 보정으로 피크가 커진 restored만 통째로
    작아져(실제 곡에서 최대 -6dB) 같은 시각의 A/B 비교가 음량 차이에 묻힌다."""
    both = finalize(np.concatenate([baseline, restored], axis=0))
    return both[: baseline.shape[0]], both[baseline.shape[0] :]


def _constants() -> dict:
    """리포트를 재현할 수 있도록 실제 쓰인 모듈 상수를 기록한다."""
    def pick(mod, names):
        return {n: getattr(mod, n) for n in names}

    return {
        "sections": pick(sections_mod, ["V_RATIO_THRESHOLD", "CHOIR_ABS_WIDTH_HZ", "CHOIR_WIDTH_RATIO",
                                        "REF_WIDTH_PERCENTILE", "CHOIR_FLATNESS_THRESHOLD", "BAND_LO_HZ",
                                        "BAND_HI_HZ", "ENERGY_FRACTION", "MEDIAN_FILTER_S",
                                        "CHOIR_MEDIAN_FILTER_S"]),
        "restore": pick(restore_mod, ["EDGE_RAMP_S", "MIN_REF_FRAME_FRACTION", "PHASE_SWITCH"]),
        "loudness": {**pick(loudness_mod, ["REF_WINDOW_S", "MIN_REF_S", "RAMP_S"]), "ceiling_db": -1.0},
        "residual": {**pick(residual_mod, ["WINDOW_S", "FADE_S"]), "reduction": 0.8},
        "separate": pick(separate_mod, ["INPUT_HEADROOM"]),
    }


def _section_amounts(sections, amount: np.ndarray) -> list[float]:
    t = frame_times(len(amount))
    out = []
    for sec in sections:
        sel = (t >= sec.start_s) & (t < sec.end_s)
        out.append(float(amount[sel].mean()) if sec.kind == "choir" and sel.any() else 0.0)
    return out


class JobCanceled(Exception):
    """사용자가 작업을 취소했다. 단계 사이에서만 멈춘다(분리 도중에는 끝까지 간다)."""


STEM_LIMIT = 10.0 ** (-1.0 / 20.0)


def _write_stems(out_dir: Path, restored: np.ndarray, vocals_scaled: np.ndarray,
                 splitter: StemSplitter, write_mp3_files: bool, instruments: dict | None = None,
                 tracks_to_write: tuple[str, ...] | None = None) -> dict:
    """확정된 복구 MR을 세 트랙으로 나눠 쓴다. 트랙 하나만 따로 낮추지 않고 보컬 포함 4트랙에 같은 추가 배율을
    걸어 합 관계(4트랙 합 = 원곡 × 같은 배율)를 지킨다. 실패하면 트랙 파일을 지우고 건너뜀을 기록한다.
    tracks_to_write가 있으면 그 트랙만 MP3로 쓴다(악보 작업: 피아노·그 밖만, 12-26)."""
    paths = [out_dir / f"{k}.mp3" for k in (*STEM_NAMES, *EXTRA_STEMS)]
    info: dict = {}
    try:
        try:
            tracks = split_restored(restored, splitter, instruments)
        except InstrumentsFailed as f:  # 피아노·현악만 포기하고 4트랙으로(Stem은 덤)
            tracks = f.tracks
            info["instruments_error"] = type(f.cause).__name__
        peak = max(float(np.max(np.abs(x))) if x.size else 0.0 for x in [*tracks.values(), vocals_scaled])
        extra = min(1.0, STEM_LIMIT / peak) if peak > 0 else 1.0
        e = np.float32(extra)
        vocals = (vocals_scaled * e).astype(np.float32)
        if write_mp3_files:
            for k, x in tracks.items():
                if tracks_to_write is None or k in tracks_to_write:
                    write_mp3(out_dir / f"{k}.mp3", (x * e).astype(np.float32))
        # 트랙이 있으면 믹서 보컬도 4트랙과 같은 배율 체계를 따른다(보컬만 따로 낮추지 않음).
        write_wav(out_dir / "vocals.wav", vocals)
        if write_mp3_files:
            write_mp3(out_dir / "vocals.mp3", vocals)
        return {"stems_extra_gain_db": float(20 * np.log10(extra)), **info}
    except JobCanceled:
        raise
    except Exception as exc:  # 로그·report에 파일 이름을 남기지 않는다(처리방침): 예외 클래스 이름만
        for path in paths:
            path.unlink(missing_ok=True)
        return {"stems_skipped": "engine_error", "stems_error": type(exc).__name__}


def run_pipeline(
    input_path: Path,
    out_dir: Path,
    separators: list[Separator],
    config: PipelineConfig | None = None,
    stems: list[Stems] | None = None,
    should_stop: Callable[[], bool] | None = None,
    stem_splitter: StemSplitter | None = None,
    instruments: dict | None = None,
    crowd: "CrowdRemover | None" = None,
    stem_tracks: tuple[str, ...] | None = None,
) -> dict:
    config = config or PipelineConfig()
    timings: dict[str, float] = {}
    t0 = time.perf_counter()

    def lap(name: str) -> None:
        nonlocal t0
        now = time.perf_counter()
        timings[name] = now - t0
        t0 = now
        if should_stop is not None and should_stop():
            raise JobCanceled()

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    mix = load_audio(input_path)
    n = mix.shape[1]
    lap("load")

    if stems is None:
        stems = separate_all(mix, separators)
        lap("separate")
    else:
        if len(stems) != len(separators):
            raise ValueError("stems와 separators 개수가 다르다")
        timings["separate"] = 0.0

    baseline = ensemble([s.instrumental for s in stems], n, config.ensemble_method)
    vocals = ensemble([s.vocals for s in stems], n, config.ensemble_method)
    lap("ensemble")

    sections = detect_vocal_sections(vocals, mix)
    lap("sections")

    restored, amount = restore_choir(mix, baseline, vocals, sections, config.strength)
    lap("restore")

    restored, gains = restore_section_loudness(restored, mix, sections, config.max_gain_db)
    lap("loudness")

    if config.residual:
        restored, spans = scan_and_reduce(restored, separators[0], config.residual_threshold_db)
    else:
        spans = []
    lap("residual")

    # 결과 화면 믹서용 보컬 트랙: 원곡에서 복구 MR을 뺀 나머지. 둘을 같이 켜면 원곡이 된다.
    # 관객 제거 전 MR로 뺀다: 지운 박수가 보컬 트랙으로 넘어가지 않게(둘을 켜면 '원곡 − 박수').
    vocals_raw = mix.astype(np.float32) - restored
    crowd_info: dict = {}
    crowd_part = None  # 지운 관객 소리: 결과 믹서에서 다시 켜 볼 수 있게 트랙으로 남긴다(12-14)
    if crowd is not None and config.crowd:
        try:
            before = restored
            restored, removed_db = remove_crowd(restored, crowd)
            crowd_part = (before - restored).astype(np.float32)
            crowd_info = {"crowd_removed_db": round(removed_db, 2)}
        except Exception as exc:  # 덤 단계: 실패해도 MR은 관객 제거 없이 나간다
            crowd_info = {"crowd_skipped": "engine_error", "crowd_error": type(exc).__name__}
        lap("crowd")
    peak_before = max(float(np.max(np.abs(baseline))), float(np.max(np.abs(restored))))
    baseline, restored = finalize_pair(baseline, restored)
    peak_after = max(float(np.max(np.abs(baseline))), float(np.max(np.abs(restored))))
    gain = peak_after / peak_before if peak_before > 0 and peak_after > 0 else 1.0
    final_gain_db = 20 * np.log10(gain)
    vocals_scaled = vocals_raw * np.float32(gain)  # MR과 같은 배율
    vocals_out = finalize(vocals_scaled)  # 트랙이 없을 때: 그래도 넘치면 보컬만 더 낮춘다
    write_wav(out_dir / "mr_baseline.wav", baseline)
    write_wav(out_dir / "mr_restored.wav", restored)
    write_wav(out_dir / "vocals.wav", vocals_out)
    if crowd_part is not None:
        crowd_out = finalize(crowd_part * np.float32(gain))  # MR과 같은 배율: MR + 관객 소리 = 관객 제거 전 MR
        write_wav(out_dir / "crowd.wav", crowd_out)
    if config.write_mp3:
        write_mp3(out_dir / "mr_baseline.mp3", baseline)
        write_mp3(out_dir / "mr_restored.mp3", restored)
        write_mp3(out_dir / "vocals.mp3", vocals_out)
        if crowd_part is not None:
            write_mp3(out_dir / "crowd.mp3", crowd_out)
    lap("write")

    # Stem은 MR을 다 쓴 뒤의 덤이다. 여기서 무엇이 실패해도 MR·보컬은 이미 정상 저장돼 있다.
    stem_info: dict = {}
    if stem_splitter is not None:
        stem_info = _write_stems(out_dir, restored, vocals_scaled, stem_splitter, config.write_mp3, instruments,
                                 stem_tracks)
        lap("stems")

    report = {
        "input": str(input_path),
        "duration_s": n / SR,
        "channels": int(mix.shape[0]),
        "models": [s.name for s in separators],
        "config": asdict(config),
        "sections": [s.to_dict() for s in sections],
        "section_gains_db": [float(g) for g in gains],
        "final_gain_db": float(final_gain_db),  # finalize_pair가 두 MR에 같이 곱한 감쇄(dB, 0 이하)
        "constants": _constants(),
        "restore_amount": _section_amounts(sections, amount),
        "residual_spans": [s.to_dict() for s in spans],
        "timings_s": timings,
        **stem_info,
        **crowd_info,
    }
    (out_dir / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    result = json.loads(json.dumps(report))
    # 품질 분석: 결과 파일을 다 쓴 뒤 수치만 뽑는다. report.json(사용자 결과 폴더)에는 넣지 않고,
    # 워커가 사용자와 끊어 따로 저장한다(대표 결정 2026-12-04). analyze는 예외를 내지 않는다.
    t_an = time.perf_counter()
    analysis = analyze(input_path, mix, restored, result)
    analysis["elapsed_s"] = round(time.perf_counter() - t_an, 1)
    result["analysis"] = analysis
    return result
