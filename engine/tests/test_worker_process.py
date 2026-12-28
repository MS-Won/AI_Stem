import numpy as np
import pytest

from mrengine.audio_io import AudioDecodeError, write_wav
from mrengine.worker import process as process_mod
from mrengine.worker.process import process_one
from mrengine.worker.store import Job
from worker_fakes import FakeStore

USER = "u-1"


def make_job(job_id="j-1", name="song.mp3", ext="mp3"):
    return Job(id=job_id, user_id=USER, input_path=f"{USER}/{job_id}/input.{ext}", original_name=name)


def fake_engine(seen: list | None = None, wav_seconds: float = 0.0):
    def run(inp, out, should_stop=lambda: False, tool="mr", crowd=False, score_kinds=("piano", "drums")):
        if seen is not None:
            seen.append(inp)
        out.mkdir(parents=True, exist_ok=True)
        for name in ["mr_restored.mp3", "mr_baseline.mp3", "mr_baseline.wav", "vocals.mp3", "report.json"]:
            (out / name).write_bytes(b"x")
        if wav_seconds:
            t = np.arange(int(44100 * wav_seconds)) / 44100
            write_wav(out / "mr_restored.wav", (0.5 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)[None, :])
        else:
            (out / "mr_restored.wav").write_bytes(b"x")
        return {"ok": True}

    return run


def failing_engine(exc):
    def run(inp, out, should_stop=lambda: False, tool="mr", crowd=False, score_kinds=("piano", "drums")):
        raise exc

    return run


def test_process_one_no_job_returns_none(tmp_path):
    store = FakeStore()
    assert process_one(store, fake_engine(), tmp_path) is None
    assert store.calls == [("claim",)]


def test_process_one_success_uploads_and_completes(tmp_path):
    store = FakeStore([make_job()])
    assert process_one(store, fake_engine(), tmp_path) == "j-1"
    assert len(store.uploads) == 5
    assert all(p.startswith(f"{USER}/j-1/") for p in store.uploads)
    paths, report = store.completed["j-1"]
    assert set(paths) == {"mr_restored_mp3", "mr_restored_wav", "mr_baseline_mp3", "vocals_mp3", "report"}
    assert set(paths.values()) == set(store.uploads)
    assert report == {"ok": True}
    assert store.count("fail") == 0
    assert not (tmp_path / "j-1").exists()


def test_process_one_engine_error_fails_and_refunds(tmp_path):
    store = FakeStore([make_job()])
    assert process_one(store, failing_engine(AudioDecodeError("x")), tmp_path) == "j-1"
    assert store.count("fail") == 1
    assert store.failed["j-1"].startswith("오디오 파일을 읽을 수 없습니다")
    assert store.count("complete") == 0
    assert not (tmp_path / "j-1").exists()


def test_process_one_download_error_fails(tmp_path):
    store = FakeStore([make_job()])
    store.download_error = OSError("network")
    assert process_one(store, fake_engine(), tmp_path) == "j-1"
    assert store.failed["j-1"] == "처리 중 오류가 발생했습니다. 크레딧은 돌려드렸습니다."
    assert store.count("complete") == 0


def test_upload_large_wav_as_flac(tmp_path, monkeypatch):
    monkeypatch.setattr(process_mod, "MAX_UPLOAD_BYTES", 5000)  # WAV(약 8.8KB)는 넘고 FLAC은 안 넘는 값
    store = FakeStore([make_job()])
    process_one(store, fake_engine(wav_seconds=0.1), tmp_path)
    paths, _ = store.completed["j-1"]
    assert "mr_restored_wav" not in paths
    assert paths["mr_restored_flac"] == f"{USER}/j-1/mr_restored.flac"
    assert f"{USER}/j-1/mr_restored.flac" in store.uploads


def test_process_one_unicode_name_uses_ascii_tmp(tmp_path):
    seen = []
    store = FakeStore([make_job(name="#13 낡은 침대.mp3")])
    process_one(store, fake_engine(seen), tmp_path)
    assert seen[0].name == "input.mp3"
    assert str(seen[0]).isascii() or "낡은" not in str(seen[0])


def no_sleep(s):
    pass


def test_complete_retried_after_network_error(tmp_path):
    store = FakeStore([make_job()])
    store.complete_errors = [ConnectionError("blip"), ConnectionError("blip")]
    process_one(store, fake_engine(), tmp_path, sleep=no_sleep)
    assert store.count("complete") == 3
    assert "j-1" in store.completed
    assert store.count("fail") == 0


def test_fail_retried_after_network_error(tmp_path):
    store = FakeStore([make_job()])
    store.download_error = OSError("x")
    store.fail_errors = [ConnectionError("blip")]
    process_one(store, fake_engine(), tmp_path, sleep=no_sleep)
    assert store.count("fail") == 2
    assert "j-1" in store.failed


def test_lossless_omitted_when_flac_still_too_big(tmp_path, monkeypatch):
    monkeypatch.setattr(process_mod, "MAX_UPLOAD_BYTES", 100)
    store = FakeStore([make_job()])
    process_one(store, fake_engine(wav_seconds=0.1), tmp_path)
    paths, report = store.completed["j-1"]
    assert set(paths) == {"mr_restored_mp3", "mr_baseline_mp3", "vocals_mp3", "report"}
    assert report["lossless_omitted"] is True
    assert not any(p.endswith((".wav", ".flac")) for p in store.uploads)


def test_unknown_extension_fails_without_running_engine(tmp_path):
    seen = []
    store = FakeStore([make_job(ext="txt")])
    process_one(store, fake_engine(seen), tmp_path)
    assert seen == []
    assert store.failed["j-1"].startswith("오디오 파일을 읽을 수 없습니다")


def test_process_one_logs_do_not_contain_original_name(tmp_path, caplog):
    # 처리방침: 원래 파일 이름은 24시간 뒤 지운다 → 오래 남는 로그에는 쓰지 않는다
    caplog.set_level("DEBUG")
    store = FakeStore([make_job(name="#13 낡은 침대를 타고.mp3"), make_job("j-2", name="비밀곡.mp3")])
    process_one(store, fake_engine(), tmp_path)
    process_one(store, failing_engine(RuntimeError("boom")), tmp_path)
    assert "낡은 침대" not in caplog.text and "비밀곡" not in caplog.text
    assert "j-1" in caplog.text


def test_canceled_job_is_not_uploaded_or_completed(tmp_path):
    store = FakeStore([make_job()])
    store.canceled.add("j-1")  # 처리 중에 사용자가 취소함
    assert process_one(store, fake_engine(), tmp_path) == "j-1"
    assert store.uploads == {} and store.completed == {} and store.failed == {}
    assert not (tmp_path / "j-1").exists()


def test_engine_canceled_midway_is_not_failed(tmp_path):
    from mrengine.pipeline import JobCanceled

    def run(inp, out, should_stop, tool="mr", crowd=False, score_kinds=("piano", "drums")):
        assert should_stop() is True  # 워커가 저장소의 취소 상태를 엔진에 넘긴다
        raise JobCanceled()

    store = FakeStore([make_job()])
    store.canceled.add("j-1")
    assert process_one(store, run, tmp_path) == "j-1"
    assert store.failed == {} and store.completed == {}


ANALYSIS = {"schema_version": 1, "file_info": {"format": "mp3"}, "quality": {"choir_ratio": 0.1}}


def engine_with_analysis(base=None):
    base = base or fake_engine()

    def run(inp, out, should_stop=lambda: False, tool="mr", crowd=False, score_kinds=("piano", "drums")):
        rep = base(inp, out, should_stop)
        return {**rep, "analysis": dict(ANALYSIS)}

    return run


def test_analysis_saved_separately_and_not_in_job_report(tmp_path):
    store = FakeStore([make_job()])
    process_one(store, engine_with_analysis(), tmp_path)
    _, report = store.completed["j-1"]
    assert "analysis" not in report
    assert store.analyses == [ANALYSIS]
    assert ("save_analysis",) in store.calls  # 작업 번호 없이 저장


def test_analysis_save_failure_keeps_job_done(tmp_path):
    store = FakeStore([make_job()])
    store.analysis_errors = [RuntimeError("db down")]
    process_one(store, engine_with_analysis(), tmp_path, sleep=lambda s: None)
    assert "j-1" in store.completed
    assert store.count("fail") == 0


def test_no_analysis_key_skips_save(tmp_path):
    store = FakeStore([make_job()])
    process_one(store, fake_engine(), tmp_path)
    assert store.count("save_analysis") == 0


# --- 악기 분리(Stem) 트랙 업로드 ---

STEM_KEYS = {"drums_mp3", "bass_mp3", "other_mp3"}


def stem_engine(report=None):
    base = fake_engine()

    def run(inp, out, should_stop=lambda: False, tool="mr", crowd=False, score_kinds=("piano", "drums")):
        rep = base(inp, out, should_stop)
        for n in ["drums.mp3", "bass.mp3", "other.mp3"]:
            (out / n).write_bytes(b"x")
        return {**rep, **(report or {})}

    return run


def test_stems_uploaded_when_storage_ok(tmp_path):
    store = FakeStore([make_job()])
    process_one(store, stem_engine(), tmp_path)
    paths, report = store.completed["j-1"]
    assert STEM_KEYS <= set(paths)
    assert paths["drums_mp3"] == f"{USER}/j-1/drums.mp3"
    assert store.uploads[paths["bass_mp3"]][1] == "audio/mpeg"
    assert "stems_skipped" not in report


def test_stems_skipped_when_storage_over_70pct(tmp_path):
    store = FakeStore([make_job()])
    store.usage = int(0.71 * 1024**3)
    process_one(store, stem_engine(), tmp_path)
    paths, report = store.completed["j-1"]
    assert not (STEM_KEYS & set(paths))
    assert "mr_restored_mp3" in paths and "vocals_mp3" in paths
    assert report["stems_skipped"] == "storage"
    assert not any(p.endswith(("drums.mp3", "bass.mp3", "other.mp3")) for p in store.uploads)


def test_stem_upload_error_keeps_job_done(tmp_path):
    store = FakeStore([make_job()])
    store.fail_upload_for = {"bass.mp3"}  # drums는 올라간 뒤 bass에서 실패
    process_one(store, stem_engine(), tmp_path)
    assert store.count("fail") == 0
    paths, report = store.completed["j-1"]
    assert not (STEM_KEYS & set(paths))
    assert report["stems_skipped"] == "upload_error"
    assert "mr_restored_mp3" in paths


def test_usage_check_error_still_tries_stems(tmp_path):
    store = FakeStore([make_job()])
    store.usage = RuntimeError("rpc down")
    process_one(store, stem_engine(), tmp_path)
    paths, report = store.completed["j-1"]
    assert STEM_KEYS <= set(paths)
    assert "stems_skipped" not in report


def test_missing_stem_files_are_optional(tmp_path):
    store = FakeStore([make_job()])
    process_one(store, fake_engine(), tmp_path)
    paths, report = store.completed["j-1"]
    assert not (STEM_KEYS & set(paths))
    assert "stems_skipped" not in report
    assert store.count("storage_usage_bytes") == 0


def test_engine_stem_skip_reason_is_kept(tmp_path):
    store = FakeStore([make_job()])

    def run(inp, out, should_stop=lambda: False, tool="mr", crowd=False, score_kinds=("piano", "drums")):
        return {**fake_engine()(inp, out, should_stop), "stems_skipped": "engine_error"}

    process_one(store, run, tmp_path)
    _, report = store.completed["j-1"]
    assert report["stems_skipped"] == "engine_error"


def test_mr_upload_error_still_fails_job(tmp_path):
    store = FakeStore([make_job()])
    store.fail_upload_for = {"mr_restored.mp3"}
    process_one(store, stem_engine(), tmp_path)
    assert store.count("fail") == 1


def test_piano_strings_uploaded_when_present(tmp_path):
    base = fake_engine()

    def run(inp, out, should_stop=lambda: False, tool="mr", crowd=False, score_kinds=("piano", "drums")):
        rep = base(inp, out, should_stop)
        for n in ["drums.mp3", "bass.mp3", "piano.mp3", "strings.mp3", "other.mp3"]:
            (out / n).write_bytes(b"x")
        return rep

    store = FakeStore([make_job()])
    process_one(store, run, tmp_path)
    paths, _ = store.completed["j-1"]
    assert paths["piano_mp3"] == f"{USER}/j-1/piano.mp3"
    assert paths["strings_mp3"] == f"{USER}/j-1/strings.mp3"
    assert STEM_KEYS <= set(paths)


def test_process_one_passes_job_tool_to_engine(tmp_path):
    """보컬 제거(mr)와 악기 분리(stem)를 엔진이 구분한다. 보컬 제거에선 Stem을 만들지 않기 위해."""
    seen = []
    base = fake_engine()

    def run(inp, out, should_stop=lambda: False, tool="mr", crowd=False, score_kinds=("piano", "drums")):
        seen.append(tool)
        return base(inp, out, should_stop)

    job = make_job()
    job.tool = "stem"
    store = FakeStore([job, make_job("j-2")])
    process_one(store, run, tmp_path)
    process_one(store, run, tmp_path)
    assert seen == ["stem", "mr"]


def test_process_one_passes_job_crowd_to_engine(tmp_path):
    """관객 소리 지우기(12-14): 사용자가 고른 작업에만 엔진이 관객 제거를 건다."""
    seen = []
    base = fake_engine()

    def run(inp, out, should_stop=lambda: False, tool="mr", crowd=False, score_kinds=("piano", "drums")):
        seen.append(crowd)
        return base(inp, out, should_stop)

    job = make_job()
    job.crowd = True
    store = FakeStore([job, make_job("j-2")])
    process_one(store, run, tmp_path)
    process_one(store, run, tmp_path)
    assert seen == [True, False]


# --- 관객 소리 트랙(12-14): 고른 작업만 crowd.mp3가 생긴다 ---


def test_crowd_track_uploaded_when_present(tmp_path):
    base = fake_engine()

    def run(inp, out, should_stop=lambda: False, tool="mr", crowd=False, score_kinds=("piano", "drums")):
        rep = base(inp, out, should_stop)
        (out / "crowd.mp3").write_bytes(b"x")
        return rep

    store = FakeStore([make_job()])
    process_one(store, run, tmp_path)
    paths, _ = store.completed["j-1"]
    assert paths["crowd_mp3"] == f"{USER}/j-1/crowd.mp3"
    assert store.uploads[paths["crowd_mp3"]][1] == "audio/mpeg"


def test_crowd_track_optional(tmp_path):
    store = FakeStore([make_job()])
    process_one(store, fake_engine(), tmp_path)
    paths, _ = store.completed["j-1"]
    assert "crowd_mp3" not in paths


def test_process_one_uploads_low_quality_previews(tmp_path, monkeypatch):
    """조정 화면용 저음질 미리듣기(mr_preview·vocals_preview)도 올린다(12-16)."""
    import mrengine.worker.process as proc
    monkeypatch.setattr(proc, "make_preview", lambda src, dst: dst.write_bytes(b"p"))
    store = FakeStore([make_job()])
    process_one(store, fake_engine(), tmp_path, sleep=lambda s: None)
    paths, _ = store.completed["j-1"]
    assert paths["mr_preview_mp3"].endswith("/mr_preview.mp3")
    assert paths["vocals_preview_mp3"].endswith("/vocals_preview.mp3")


# --- 피아노 악보(Ladida Score 1차, 12-23): 엔진이 out/score/에 만든 파일을 올린다 ---

SCORE_FILES = ["score_piano.pdf", "score_piano.musicxml", "score_piano.mid", "score_piano.mp3",
               "score_piano-1.png", "score_piano-2.png"]


def score_engine():
    base = stem_engine()

    def run(inp, out, should_stop=lambda: False, tool="mr", crowd=False, score_kinds=("piano", "drums")):
        rep = base(inp, out, should_stop)
        (out / "score").mkdir()
        for n in SCORE_FILES:
            (out / "score" / n).write_bytes(b"x")
        return {**rep, "score": {"tempo": 89, "key": "F major", "notes": 800, "pages": 2}}

    return run


def test_score_files_uploaded_with_keys(tmp_path):
    store = FakeStore([make_job()])
    process_one(store, score_engine(), tmp_path)
    paths, report = store.completed["j-1"]
    assert paths["score_pdf"] == f"{USER}/j-1/score_piano.pdf"
    assert paths["score_page_1"] == f"{USER}/j-1/score_piano-1.png"
    assert paths["score_page_2"] == f"{USER}/j-1/score_piano-2.png"
    assert {"score_musicxml", "score_midi", "score_mp3"} <= set(paths)
    assert store.uploads[paths["score_pdf"]][1] == "application/pdf"
    assert store.uploads[paths["score_page_1"]][1] == "image/png"
    assert report["score"]["pages"] == 2


def test_score_skipped_when_storage_full(tmp_path):
    store = FakeStore([make_job()])
    store.usage = int(0.71 * 1024**3)
    process_one(store, score_engine(), tmp_path)
    paths, report = store.completed["j-1"]
    assert not any(k.startswith("score_") for k in paths)
    assert report["score_skipped"] == "storage" and "score" not in report


def test_score_upload_error_keeps_job_done(tmp_path):
    store = FakeStore([make_job()])
    store.fail_upload_for = {"score_piano.mid"}
    process_one(store, score_engine(), tmp_path)
    assert store.count("fail") == 0
    paths, report = store.completed["j-1"]
    assert not any(k.startswith("score_") for k in paths)
    assert report["score_skipped"] == "upload_error"
    assert "drums_mp3" in paths


# --- 드럼 악보(12-27): score_drums_* 키, 피아노와 따로 실패 ---

DRUM_FILES = ["score_drums.pdf", "score_drums.musicxml", "score_drums.mid", "score_drums.mp3", "score_drums-1.png"]


def score_engine_with_drums():
    base = score_engine()

    def run(inp, out, should_stop=lambda: False, tool="mr", crowd=False, score_kinds=("piano", "drums")):
        rep = base(inp, out, should_stop)
        for n in DRUM_FILES:
            (out / "score" / n).write_bytes(b"x")
        return {**rep, "score_drums": {"tempo": 89, "hits": 900, "pages": 1}}

    return run


def test_drum_score_files_uploaded_with_keys(tmp_path):
    store = FakeStore([make_job()])
    process_one(store, score_engine_with_drums(), tmp_path)
    paths, report = store.completed["j-1"]
    assert paths["score_drums_pdf"] == f"{USER}/j-1/score_drums.pdf"
    assert paths["score_drums_page_1"] == f"{USER}/j-1/score_drums-1.png"
    assert {"score_drums_musicxml", "score_drums_midi", "score_drums_mp3"} <= set(paths)
    assert "score_page_2" in paths and "score_drums_page_2" not in paths  # 피아노 쪽 쪽수와 섞이지 않는다
    assert report["score_drums"]["pages"] == 1


def test_drum_score_upload_error_keeps_piano_score(tmp_path):
    store = FakeStore([make_job()])
    store.fail_upload_for = {"score_drums.mid"}
    process_one(store, score_engine_with_drums(), tmp_path)
    paths, report = store.completed["j-1"]
    assert not any(k.startswith("score_drums_") for k in paths)
    assert report["score_drums_skipped"] == "upload_error" and "score_drums" not in report
    assert paths["score_pdf"] and report["score"]["pages"] == 2
