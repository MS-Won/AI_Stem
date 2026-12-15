from pathlib import Path

from mrengine.worker.keys import KeyRequest, process_key_one, run_key_loop


class FakeKeyStore:
    def __init__(self, reqs=None):
        self.queue = list(reqs or [])
        self.calls: list[tuple] = []
        self.uploads: dict[str, tuple[Path, str]] = {}
        self.completed: dict[int, str] = {}
        self.failed: dict[int, str] = {}
        self.upload_error: Exception | None = None
        self.claim_errors: list[Exception] = []

    def claim_key_request(self):
        self.calls.append(("claim",))
        if self.claim_errors:
            raise self.claim_errors.pop(0)
        return self.queue.pop(0) if self.queue else None

    def download_result(self, path, dest):
        self.calls.append(("download", path))
        Path(dest).write_bytes(b"src")

    def upload_result(self, path, src, content_type):
        self.calls.append(("upload", path))
        if self.upload_error:
            raise self.upload_error
        self.uploads[path] = (Path(src), content_type)

    def complete_key_request(self, req_id, output_path):
        self.completed[req_id] = output_path

    def fail_key_request(self, req_id, error):
        self.failed[req_id] = error


def req(i=1, n=-2, src="u/j/mr_restored.wav"):
    return KeyRequest(id=i, job_id="j", user_id="u", semitones=n, source_path=src)


def ok_shift(seen=None):
    def shift(src, dst, n):
        if seen is not None:
            seen.append((Path(src).name, n))
        Path(dst).write_bytes(b"mp3")
    return shift


def test_success_uploads_to_job_folder_and_completes(tmp_path):
    store = FakeKeyStore([req()])
    seen = []
    assert process_key_one(store, tmp_path, shift=ok_shift(seen)) == 1
    assert store.completed == {1: "u/j/mr_key_m2.mp3"}
    assert store.uploads["u/j/mr_key_m2.mp3"][1] == "audio/mpeg"
    assert seen == [("src.wav", -2)]  # ASCII 임시 이름, 원본 확장자 유지
    assert not (tmp_path / "_key").exists() or not any((tmp_path / "_key").iterdir())  # 작업 폴더 정리


def test_flac_source_keeps_extension(tmp_path):
    store = FakeKeyStore([req(src="u/j/mr_restored.flac", n=3)])
    seen = []
    process_key_one(store, tmp_path, shift=ok_shift(seen))
    assert seen == [("src.flac", 3)]
    assert store.completed == {1: "u/j/mr_key_p3.mp3"}


def test_shift_failure_marks_failed(tmp_path):
    store = FakeKeyStore([req()])

    def boom(src, dst, n):
        raise RuntimeError("ffmpeg")

    assert process_key_one(store, tmp_path, shift=boom) == 1
    assert 1 in store.failed and not store.completed
    assert not store.uploads


def test_upload_failure_marks_failed(tmp_path):
    store = FakeKeyStore([req()])
    store.upload_error = OSError("net")
    process_key_one(store, tmp_path, shift=ok_shift())
    assert 1 in store.failed and not store.completed


def test_bad_semitones_from_db_marks_failed_without_running(tmp_path):
    store = FakeKeyStore([req(n=9)])
    seen = []
    process_key_one(store, tmp_path, shift=ok_shift(seen))
    assert 1 in store.failed and not seen


def test_missing_source_marks_failed(tmp_path):
    store = FakeKeyStore([req(src=None)])
    process_key_one(store, tmp_path, shift=ok_shift())
    assert 1 in store.failed


def test_empty_queue_returns_none(tmp_path):
    assert process_key_one(FakeKeyStore(), tmp_path, shift=ok_shift()) is None


class Sleeps:
    def __init__(self):
        self.n = 0

    def __call__(self, s):
        self.n += 1


def test_loop_sleeps_only_when_idle_and_survives_errors(tmp_path):
    store = FakeKeyStore([req(1), req(2)])
    store.claim_errors = [ConnectionError("offline")]
    sleeps = Sleeps()
    run_key_loop(store, tmp_path, max_iterations=4, sleep=sleeps, shift=ok_shift())
    assert set(store.completed) == {1, 2}
    assert sleeps.n == 2  # 오류 1번 + 빈 대기열 1번


def test_start_key_worker_runs_loop_in_daemon_thread(tmp_path):
    from mrengine.worker.main import start_key_worker

    made = {}

    class FakeThread:
        def __init__(self, target, kwargs=None, args=(), daemon=None, name=None):
            made.update(target=target, args=args, daemon=daemon, name=name)

        def start(self):
            made["started"] = True

    store = FakeKeyStore()
    start_key_worker(store, tmp_path, thread_factory=FakeThread)
    assert made["target"] is run_key_loop
    assert made["args"] == (store, tmp_path)
    assert made["daemon"] is True and made["started"]


def test_supabase_row_to_key_request():
    from mrengine.worker.supabase_store import _key_request

    r = _key_request({"id": 7, "job_id": "j", "user_id": "u", "semitones": -1, "source_path": "u/j/mr_restored.wav"})
    assert r == KeyRequest(id=7, job_id="j", user_id="u", semitones=-1, source_path="u/j/mr_restored.wav")


def test_also_uploads_low_quality_preview(tmp_path):
    """축가 조정 화면 키 미리 듣기용 저음질 파일도 올린다(12-16)."""
    store = FakeKeyStore([req()])
    process_key_one(store, tmp_path, shift=ok_shift(), preview=lambda s, d: Path(d).write_bytes(b"p"))
    assert "u/j/mr_key_m2_preview.mp3" in store.uploads
    assert store.completed == {1: "u/j/mr_key_m2.mp3"}


def test_preview_failure_still_completes(tmp_path):
    def bad(s, d):
        raise RuntimeError("x")
    store = FakeKeyStore([req()])
    process_key_one(store, tmp_path, shift=ok_shift(), preview=bad)
    assert store.completed == {1: "u/j/mr_key_m2.mp3"}
