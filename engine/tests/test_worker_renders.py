from pathlib import Path

from mrengine.wedding import Edit
from mrengine.worker.renders import RenderRequest, parse_edit, process_render_one, run_render_loop


class FakeRenderStore:
    def __init__(self, reqs=None):
        self.queue = list(reqs or [])
        self.downloads: list[str] = []
        self.uploads: dict[str, str] = {}
        self.completed: dict[int, dict] = {}
        self.failed: dict[int, str] = {}
        self.claim_errors: list[Exception] = []

    def claim_render_request(self):
        if self.claim_errors:
            raise self.claim_errors.pop(0)
        return self.queue.pop(0) if self.queue else None

    def download_result(self, path, dest):
        self.downloads.append(path)
        Path(dest).write_bytes(b"x")

    def upload_result(self, path, src, content_type):
        assert Path(src).exists()
        self.uploads[path] = content_type

    def complete_render_request(self, req_id, outputs):
        self.completed[req_id] = outputs

    def fail_render_request(self, req_id, error):
        self.failed[req_id] = error


def req(i=1, edit=None, key=-2, mr="u/j/mr_restored.wav", vocals="u/j/vocals.mp3"):
    return RenderRequest(id=i, job_id="j", user_id="u", edit=edit or {}, key=key, guide_db=-12.0,
                         mr_path=mr, vocals_path=vocals)


def fake_render(calls):
    def render(mr, vocals, out_dir, *, edit, key, guide_db):
        calls.append((mr.name, vocals.name, edit, key, guide_db))
        out_dir.mkdir(parents=True, exist_ok=True)
        files = {"mr_wav": out_dir / "wedding_mr_km2.wav", "mr_mp3": out_dir / "wedding_mr_km2.mp3"}
        for p in files.values():
            p.write_bytes(b"a")
        return files
    return render


def test_parse_edit_reads_fade_in():
    assert parse_edit({"fade_in_s": 3}).fade_in_s == 3.0


def test_parse_edit_defaults_and_values():
    assert parse_edit({}) == Edit()
    e = parse_edit({"keep": [[0, 60], [90, 150.5]], "fade_out_s": 5, "xfade_s": 0.08})
    assert e == Edit(keep=[(0.0, 60.0), (90.0, 150.5)], fade_out_s=5.0, xfade_s=0.08)


def test_parse_edit_rejects_garbage():
    import pytest
    for bad in ({"keep": "x"}, {"keep": [[1]]}, {"fade_out_s": "a"}, {"keep": [[0, 1]] * 41}):
        with pytest.raises(ValueError):
            parse_edit(bad)


def test_process_render_uploads_outputs_next_to_job_files(tmp_path):
    store = FakeRenderStore([req()])
    calls = []
    assert process_render_one(store, tmp_path, render=fake_render(calls)) == 1
    assert store.downloads == ["u/j/mr_restored.wav", "u/j/vocals.mp3"]
    assert calls == [("mr.wav", "vocals.mp3", Edit(), -2, -12.0)]
    assert store.uploads == {"u/j/wedding_mr_km2.wav": "audio/wav", "u/j/wedding_mr_km2.mp3": "audio/mpeg"}
    assert store.completed == {1: {"mr_wav": "u/j/wedding_mr_km2.wav", "mr_mp3": "u/j/wedding_mr_km2.mp3"}}
    assert not (tmp_path / "_render" / "1").exists()


def test_process_render_fails_without_sources(tmp_path):
    store = FakeRenderStore([req(vocals=None)])
    process_render_one(store, tmp_path, render=fake_render([]))
    assert store.failed == {1: "ValueError"}


def test_process_render_records_bad_edit_as_failure(tmp_path):
    store = FakeRenderStore([req(edit={"keep": [[5, 1]]})])

    def bad_render(*a, **k):
        raise ValueError("구간")
    process_render_one(store, tmp_path, render=bad_render)
    assert store.failed == {1: "ValueError"}


def test_run_render_loop_sleeps_when_empty_and_survives_errors(tmp_path):
    store = FakeRenderStore()
    store.claim_errors = [RuntimeError("net")]
    slept = []
    run_render_loop(store, tmp_path, max_iterations=2, sleep=slept.append, render=fake_render([]))
    assert len(slept) == 2


def test_start_render_worker_runs_loop_in_daemon_thread(tmp_path):
    from mrengine.worker.main import start_render_worker

    made = {}

    class FakeThread:
        def __init__(self, target, args=(), daemon=None, name=None):
            made.update(target=target, args=args, daemon=daemon, name=name)

        def start(self):
            made["started"] = True

    store = FakeRenderStore()
    start_render_worker(store, tmp_path, thread_factory=FakeThread)
    assert made["target"] is run_render_loop
    assert made["args"] == (store, tmp_path)
    assert made["daemon"] is True and made["started"]


def test_supabase_row_to_render_request():
    from mrengine.worker.supabase_store import _render_request

    r = _render_request({"id": 3, "job_id": "j", "user_id": "u", "edit": {"fade_out_s": 5}, "key": 0,
                         "guide_db": -12, "mr_path": "u/j/mr_restored.wav", "vocals_path": "u/j/vocals.mp3"})
    assert r == RenderRequest(id=3, job_id="j", user_id="u", edit={"fade_out_s": 5}, key=0, guide_db=-12.0,
                              mr_path="u/j/mr_restored.wav", vocals_path="u/j/vocals.mp3")


def test_parse_edit_reads_tempo():
    from mrengine.worker.renders import parse_edit
    assert parse_edit({"tempo_pct": -5}).tempo_pct == -5
    assert parse_edit({}).tempo_pct == 0
    import pytest as _p
    with _p.raises(ValueError):
        parse_edit({"tempo_pct": 2.5})
