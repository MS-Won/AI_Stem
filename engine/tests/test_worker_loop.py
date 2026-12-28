import pytest

from mrengine.worker.main import cleanup_expired, run_loop
from mrengine.worker.store import Job
from worker_fakes import FakeStore


def job(i):
    return Job(id=f"j-{i}", user_id="u", input_path=f"u/j-{i}/input.mp3", original_name="a.mp3")


def ok_engine(inp, out, should_stop=lambda: False, tool="mr", crowd=False, score_kinds=("piano", "drums")):
    out.mkdir(parents=True, exist_ok=True)
    for n in ["mr_restored.mp3", "mr_restored.wav", "mr_baseline.mp3", "vocals.mp3", "report.json"]:
        (out / n).write_bytes(b"x")
    return {}


class Sleeps:
    def __init__(self):
        self.n = 0

    def __call__(self, s):
        self.n += 1


def test_loop_requeues_stale_once_at_start(tmp_path):
    store = FakeStore()
    run_loop(store, ok_engine, tmp_path, max_iterations=3, sleep=Sleeps(), cleanup_every_s=1e9)
    assert store.count("requeue_stale") == 1
    assert store.count("heartbeat") == 3


def test_loop_sleeps_only_when_idle(tmp_path):
    store = FakeStore([job(1), job(2)])
    sleeps = Sleeps()
    run_loop(store, ok_engine, tmp_path, max_iterations=3, sleep=sleeps, cleanup_every_s=1e9)
    assert sleeps.n == 1
    assert set(store.completed) == {"j-1", "j-2"}


def test_loop_survives_store_error(tmp_path):
    store = FakeStore([job(1)])
    store.heartbeat_errors = [ConnectionError("offline")]
    run_loop(store, ok_engine, tmp_path, max_iterations=2, sleep=Sleeps(), cleanup_every_s=1e9)
    assert "j-1" in store.completed


def test_cleanup_expired_continues_after_failure():
    store = FakeStore(expired=[job(1), job(2)])
    store.delete_errors["j-1"] = OSError("x")
    assert cleanup_expired(store) == 1
    assert ("mark_files_deleted", "j-2") in store.calls
    assert ("mark_files_deleted", "j-1") not in store.calls


def test_loop_runs_cleanup_on_schedule(tmp_path):
    store = FakeStore()
    run_loop(store, ok_engine, tmp_path, max_iterations=3, sleep=Sleeps(), cleanup_every_s=0)
    assert store.count("expired") == 3


def test_loop_retries_requeue_at_start(tmp_path):
    store = FakeStore([job(1)])
    store.requeue_errors = [ConnectionError("no wifi yet")]
    sleeps = Sleeps()
    run_loop(store, ok_engine, tmp_path, max_iterations=1, sleep=sleeps, cleanup_every_s=1e9)
    assert store.count("requeue_stale") == 2
    assert "j-1" in store.completed


def test_single_instance_lock(tmp_path):
    from mrengine.worker.main import WorkerAlreadyRunning, acquire_single_instance

    first = acquire_single_instance(tmp_path / "worker.lock")
    try:
        import pytest

        with pytest.raises(WorkerAlreadyRunning):
            acquire_single_instance(tmp_path / "worker.lock")
    finally:
        first.close()


def test_stem_splitter_load_failure_returns_none(tmp_path):
    from mrengine.worker.main import load_stem_splitter

    def boom(*a, **k):
        raise OSError("no model")

    assert load_stem_splitter(tmp_path, factory=boom) is None


def test_stem_splitter_load_uses_stem_model(tmp_path):
    from mrengine.stems import STEM_MODEL
    from mrengine.worker.main import load_stem_splitter

    seen = []
    assert load_stem_splitter(tmp_path, factory=lambda *a: seen.append(a) or "sp") == "sp"
    assert seen[0][0] == STEM_MODEL and seen[0][2] == tmp_path / "_stem"


def test_load_instruments_failure_returns_none(tmp_path):
    from mrengine.worker.main import load_instrument_models

    def boom(**kw):
        raise RuntimeError("no gpu")

    assert load_instrument_models(loader=boom) is None


def test_load_instruments_missing_files_returns_none(tmp_path):
    from mrengine.instruments import load_instruments

    assert load_instruments(device="cpu", model_dir=tmp_path) is None


def test_crowd_remover_load_failure_returns_none(tmp_path):
    from mrengine.worker.main import load_crowd_remover

    def boom(*a, **k):
        raise OSError("no model")

    assert load_crowd_remover(tmp_path, factory=boom) is None


def test_crowd_remover_load_uses_crowd_model(tmp_path):
    from mrengine.crowd import CROWD_MODEL
    from mrengine.worker.main import load_crowd_remover

    seen = []
    assert load_crowd_remover(tmp_path, factory=lambda *a: seen.append(a) or "cr") == "cr"
    assert seen[0][0] == CROWD_MODEL and seen[0][2] == tmp_path / "_crowd"


def test_supabase_job_reads_tool():
    from mrengine.worker.supabase_store import _job

    row = {"id": "j", "user_id": "u", "input_path": "u/j/input.mp3", "original_name": "a.mp3"}
    assert _job(row).tool == "mr"
    assert _job({**row, "tool": "stem"}).tool == "stem"


@pytest.mark.parametrize("tool, wants_stems", [("mr", False), ("stem", True), ("score", True), ("wedding", False)])
def test_engine_splits_stems_only_for_stem_jobs(tmp_path, monkeypatch, tool, wants_stems):
    from mrengine import pipeline
    from mrengine.worker.main import make_engine

    got = {}
    monkeypatch.setattr(pipeline, "run_pipeline", lambda *a, **k: got.update(k) or {"ok": True})
    run = make_engine(["sep"], "cfg", splitter="SP", instruments="IN", crowd=lambda: "CR")
    assert run(tmp_path / "i.mp3", tmp_path / "o", lambda: False, tool=tool) == {"ok": True}
    assert (got["stem_splitter"] == "SP") is wants_stems
    assert (got["instruments"] == "IN") is wants_stems
    assert got["crowd"] is None  # 관객 소리 지우기는 사용자가 고른 작업에만(12-14)


@pytest.mark.parametrize("tool", ["mr", "stem"])
def test_engine_removes_crowd_only_when_job_asks(tmp_path, monkeypatch, tool):
    from mrengine import pipeline
    from mrengine.worker.main import make_engine

    got = {}
    loads = []
    monkeypatch.setattr(pipeline, "run_pipeline", lambda *a, **k: got.update(k) or {})
    run = make_engine(["sep"], "cfg", crowd=lambda: loads.append(1) or "CR")
    run(tmp_path / "i.mp3", tmp_path / "o", lambda: False, tool=tool, crowd=True)
    assert got["crowd"] == "CR" and loads == [1]


def test_engine_reports_when_crowd_model_unavailable(tmp_path, monkeypatch):
    from mrengine import pipeline
    from mrengine.worker.main import make_engine

    monkeypatch.setattr(pipeline, "run_pipeline", lambda *a, **k: {"x": 1})
    run = make_engine(["sep"], "cfg", crowd=lambda: None)
    assert run(tmp_path / "i.mp3", tmp_path / "o", lambda: False, crowd=True) == {
        "x": 1, "crowd_skipped": "model_unavailable"}


def test_lazy_crowd_loads_once(tmp_path):
    from mrengine.worker.main import lazy_crowd_remover

    calls = []
    get = lazy_crowd_remover(tmp_path, factory=lambda *a: calls.append(a) or "cr")
    assert calls == []  # 워커 시작 때는 불러오지 않는다(RAM 16GB, 고른 작업이 올 때만)
    assert get() == "cr" and get() == "cr"
    assert len(calls) == 1


def test_lazy_crowd_retries_after_failure(tmp_path):
    from mrengine.worker.main import lazy_crowd_remover

    n = []

    def flaky(*a):
        n.append(1)
        if len(n) == 1:
            raise OSError("gpu busy")
        return "cr"

    get = lazy_crowd_remover(tmp_path, factory=flaky)
    assert get() is None
    assert get() == "cr"


def test_supabase_job_reads_crowd():
    from mrengine.worker.supabase_store import _job

    row = {"id": "j", "user_id": "u", "input_path": "u/j/input.mp3", "original_name": "a.mp3"}
    assert _job(row).crowd is False
    assert _job({**row, "crowd": True}).crowd is True


def test_supabase_job_reads_score_kinds():
    """대표 12-27: 고른 악보 종류. 값이 없으면(예전 작업) 기본값(둘 다)으로."""
    from mrengine.worker.supabase_store import _job

    row = {"id": "j", "user_id": "u", "input_path": "u/j/input.mp3", "original_name": "a.mp3"}
    assert _job(row).score_kinds == ("piano", "drums")
    assert _job({**row, "score_kinds": ["piano"]}).score_kinds == ("piano",)


def test_load_instruments_only_piano_now(tmp_path, monkeypatch):
    """현악 트랙은 뺀다(12-13 대표: 솔로로 들으면 일렉기타가 나오고 현악 대부분은 '그 밖'에 있음)."""
    from mrengine import instruments

    (tmp_path / "stem_piano.pt").write_bytes(b"x")
    (tmp_path / "stem_strings.pt").write_bytes(b"x")
    monkeypatch.setattr(instruments, "RoformerExtractor", lambda k, p, d: k)
    assert instruments.load_instruments(device="cpu", model_dir=tmp_path) == {"piano": "piano"}


@pytest.mark.parametrize("tool, wants_score", [("mr", False), ("stem", False), ("score", True), ("wedding", False)])
def test_engine_makes_piano_score_only_for_score_jobs(tmp_path, monkeypatch, tool, wants_score):
    from mrengine import pipeline
    from mrengine.worker.main import make_engine

    monkeypatch.setattr(pipeline, "run_pipeline", lambda *a, **k: {"ok": True})
    calls = []
    run = make_engine(["sep"], "cfg", score=lambda out, kinds: calls.append(out) or {"score": {"pages": 1}})
    rep = run(tmp_path / "i.mp3", tmp_path / "o", lambda: False, tool=tool)
    assert (calls == [tmp_path / "o"]) is wants_score
    assert ("score" in rep) is wants_score


def test_engine_score_failure_keeps_job(tmp_path, monkeypatch):
    from mrengine import pipeline
    from mrengine.worker.main import make_engine

    monkeypatch.setattr(pipeline, "run_pipeline", lambda *a, **k: {"ok": True})
    (tmp_path / "o" / "score").mkdir(parents=True)
    (tmp_path / "o" / "score" / "half.pdf").write_bytes(b"x")

    def boom(out, kinds):
        raise RuntimeError("gpu oom")

    rep = make_engine(["sep"], "cfg", score=boom)(tmp_path / "i.mp3", tmp_path / "o", lambda: False, tool="score")
    assert rep == {"ok": True, "score_skipped": "error"}
    assert not (tmp_path / "o" / "score").exists()  # 반쯤 만든 악보는 올리지 않는다


def test_engine_skips_score_when_canceled(tmp_path, monkeypatch):
    from mrengine import pipeline
    from mrengine.worker.main import make_engine

    monkeypatch.setattr(pipeline, "run_pipeline", lambda *a, **k: {"ok": True})
    calls = []
    run = make_engine(["sep"], "cfg", score=lambda out, kinds: calls.append(out) or {})
    run(tmp_path / "i.mp3", tmp_path / "o", lambda: True, tool="score")
    assert calls == []


def test_score_job_writes_only_score_tracks_and_drops_other(tmp_path, monkeypatch):
    """악보 작업: 베이스 MP3는 쓰지 않고(피아노·그 밖·드럼만, 드럼은 12-27 드럼 악보용), 그 밖·드럼은 악보를 만든 뒤 지운다(대표 12-26)."""
    from mrengine import pipeline
    from mrengine.worker.main import make_engine

    out = tmp_path / "o"
    got = {}

    def fake(*a, **k):
        got.update(k)
        out.mkdir(parents=True, exist_ok=True)
        for n in ("piano.mp3", "other.mp3"):
            (out / n).write_bytes(b"x")
        return {"ok": True}

    monkeypatch.setattr(pipeline, "run_pipeline", fake)
    seen = []
    run = make_engine(["sep"], "cfg", splitter="SP", instruments="IN", crowd=lambda: "CR",
                      score=lambda o, kinds: seen.append((o / "other.mp3").exists()) or {"score": {"pages": 1}})
    rep = run(tmp_path / "i.mp3", out, lambda: False, tool="score", crowd=True)
    assert got["stem_tracks"] == ("piano", "other", "drums")
    assert got["crowd"] is None  # 악보 작업은 관객 소리 지우기를 쓰지 않는다
    assert seen == [True]  # 악보를 만들 때는 그 밖이 있어야 한다(D 방식)
    assert not (out / "other.mp3").exists() and (out / "piano.mp3").exists()
    assert rep["score"] == {"pages": 1}


def test_stem_job_writes_all_tracks(tmp_path, monkeypatch):
    from mrengine import pipeline
    from mrengine.worker.main import make_engine

    got = {}
    monkeypatch.setattr(pipeline, "run_pipeline", lambda *a, **k: got.update(k) or {"ok": True})
    make_engine(["sep"], "cfg", splitter="SP", instruments="IN")(tmp_path / "i.mp3", tmp_path / "o", lambda: False, tool="stem")
    assert got["stem_tracks"] is None


def test_score_job_splits_drums_for_drum_score_but_does_not_upload_them(tmp_path, monkeypatch):
    """드럼 악보(12-27): 악보 작업은 드럼 트랙도 만들어 채보하고, 악보를 만든 뒤 지운다(그 밖과 같이 올리지 않음)."""
    from mrengine import pipeline
    from mrengine.worker.main import make_engine

    seen = {}

    def fake_pipeline(inp, out, *a, **k):
        seen.update(k)
        out.mkdir(parents=True, exist_ok=True)
        for n in ("piano.mp3", "other.mp3", "drums.mp3"):
            (out / n).write_bytes(b"x")
        return {"ok": True}

    monkeypatch.setattr(pipeline, "run_pipeline", fake_pipeline)
    run = make_engine(["sep"], "cfg", score=lambda out, kinds: {})
    run(tmp_path / "i.mp3", tmp_path / "o", lambda: False, tool="score")
    assert "drums" in seen["stem_tracks"] and "piano" in seen["stem_tracks"]
    assert (tmp_path / "o" / "piano.mp3").exists()
    assert not (tmp_path / "o" / "other.mp3").exists() and not (tmp_path / "o" / "drums.mp3").exists()


def test_score_maker_keeps_drum_score_when_piano_fails(tmp_path, monkeypatch):
    import mrengine.score as S
    from mrengine.score import render
    from mrengine.worker.main import lazy_score_maker

    monkeypatch.setattr(render, "musescore_path", lambda: tmp_path / "mscore.exe")

    def bad_piano(out, tr, rd):
        (out / "score").mkdir(parents=True, exist_ok=True)
        (out / "score" / "score_piano.pdf").write_bytes(b"x")
        raise RuntimeError("gpu oom")

    monkeypatch.setattr(S, "make_piano_score", bad_piano)
    monkeypatch.setattr(S, "make_drum_score", lambda out, tr, rd: {"score_drums": {"pages": 1}})
    out = tmp_path / "o"
    out.mkdir()
    rep = lazy_score_maker(tmp_path, loader=lambda: "tk", drum_loader=lambda: "adt")(out)
    assert rep == {"score_skipped": "error", "score_drums": {"pages": 1}}
    assert not (out / "score" / "score_piano.pdf").exists()  # 반쯤 만든 피아노 악보만 지운다


@pytest.mark.parametrize(
    "kinds, want_piano, want_drums",
    [(("piano", "drums"), True, True), (("piano",), True, False), (("drums",), False, True)],
)
def test_score_maker_only_runs_chosen_kinds(tmp_path, monkeypatch, kinds, want_piano, want_drums):
    """대표 12-27: 고르지 않은 악보는 모델을 아예 안 돌린다(처리 시간 절약)."""
    import mrengine.score as S
    from mrengine.score import render
    from mrengine.worker.main import lazy_score_maker

    monkeypatch.setattr(render, "musescore_path", lambda: tmp_path / "mscore.exe")
    called = {"piano": False, "drums": False}
    monkeypatch.setattr(S, "make_piano_score", lambda out, tr, rd: called.__setitem__("piano", True) or {"score": {}})
    monkeypatch.setattr(S, "make_drum_score", lambda out, tr, rd: called.__setitem__("drums", True) or {"score_drums": {}})
    out = tmp_path / "o"
    out.mkdir()
    lazy_score_maker(tmp_path, loader=lambda: "tk", drum_loader=lambda: "adt")(out, kinds)
    assert called["piano"] is want_piano
    assert called["drums"] is want_drums


@pytest.mark.parametrize(
    "kinds, want_tracks",
    [(("piano", "drums"), ("piano", "other", "drums")), (("piano",), ("piano", "other")), (("drums",), ("drums",))],
)
def test_score_stem_tracks_matches_chosen_kinds(kinds, want_tracks):
    from mrengine.worker.main import score_stem_tracks

    assert score_stem_tracks(kinds) == want_tracks


def test_score_job_only_splits_tracks_for_chosen_kinds(tmp_path, monkeypatch):
    """대표 12-27: 드럼을 고르지 않으면 드럼 스템도 만들지 않는다(피아노만 고른 경우)."""
    from mrengine import pipeline
    from mrengine.worker.main import make_engine

    out = tmp_path / "o"
    got = {}

    def fake(*a, **k):
        got.update(k)
        out.mkdir(parents=True, exist_ok=True)
        for n in ("piano.mp3", "other.mp3"):
            (out / n).write_bytes(b"x")
        return {"ok": True}

    monkeypatch.setattr(pipeline, "run_pipeline", fake)
    run = make_engine(["sep"], "cfg", score=lambda o, kinds: {"score": {"pages": 1}})
    rep = run(tmp_path / "i.mp3", out, lambda: False, tool="score", score_kinds=("piano",))
    assert got["stem_tracks"] == ("piano", "other")
    assert rep["score"] == {"pages": 1}
