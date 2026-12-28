"""워커 진입점: python -m mrengine.worker.main (engine/run_worker.bat)"""
from __future__ import annotations

import logging
import os
import shutil
import threading
import time
from pathlib import Path
from typing import Callable

from mrengine.worker.keys import KeyStore, run_key_loop
from mrengine.worker.renders import RenderStore, run_render_loop
from mrengine.worker.process import EngineFn, process_one
from mrengine.worker.store import JobStore

log = logging.getLogger("mrengine.worker")
ENGINE_DIR = Path(__file__).resolve().parents[3]


class WorkerAlreadyRunning(RuntimeError):
    """이 PC에서 워커가 이미 돌고 있다."""


def acquire_single_instance(lock_path: Path):
    """워커는 하나만 돈다는 전제(재대기 RPC, GPU 메모리)를 지키기 위한 잠금. 반환한 파일을 열어 두는 동안 유지된다."""
    import msvcrt

    lock_path.parent.mkdir(parents=True, exist_ok=True)
    f = open(lock_path, "a+b")
    try:
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        f.close()
        raise WorkerAlreadyRunning(f"워커가 이미 실행 중입니다 ({lock_path})")
    return f


def cleanup_expired(store: JobStore, limit: int = 100) -> int:
    done = 0
    for job in store.expired(limit):
        try:
            store.delete_files(job)
            store.mark_files_deleted(job.id)
            done += 1
        except Exception:
            log.exception("만료 파일 삭제 실패 %s", job.id)
    return done


def run_loop(
    store: JobStore,
    engine: EngineFn,
    tmp_root: Path,
    *,
    poll_s: float = 15.0,
    cleanup_every_s: float = 3600.0,
    max_iterations: int | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> None:
    while True:  # 부팅 직후 네트워크가 아직 없을 수 있다
        try:
            n = store.requeue_stale()
            break
        except Exception:
            log.exception("시작 준비(끊긴 작업 되돌리기) 실패, %.0f초 뒤 다시 시도", poll_s)
            sleep(poll_s)
    if n:
        log.info("끊긴 작업 %d개를 다시 대기열로", n)
    last_cleanup: float | None = None
    i = 0
    while max_iterations is None or i < max_iterations:
        i += 1
        try:
            store.heartbeat()
            now = time.monotonic()
            if last_cleanup is None or now - last_cleanup >= cleanup_every_s:
                deleted = cleanup_expired(store)
                if deleted:
                    log.info("만료 작업 %d개 파일 삭제", deleted)
                last_cleanup = now
            if process_one(store, engine, tmp_root, sleep=sleep) is None:
                sleep(poll_s)
        except Exception:  # 네트워크 끊김 등: 잠시 쉬고 다시
            log.exception("대기열 처리 오류, %.0f초 뒤 다시 시도", poll_s)
            sleep(poll_s)


def start_render_worker(store: RenderStore, tmp_root: Path, thread_factory=threading.Thread):
    """축가 완성본 굽기(CPU, ffmpeg)를 MR 작업과 따로(데몬 스레드) 처리한다(12-14)."""
    t = thread_factory(target=run_render_loop, args=(store, tmp_root), daemon=True, name="render-worker")
    t.start()
    return t


def start_key_worker(store: KeyStore, tmp_root: Path, thread_factory=threading.Thread):
    """MR 키 조절 요청을 MR 작업과 따로(데몬 스레드) 처리한다. 키 변환은 CPU 15초라 MR 작업 뒤에 줄 세우지 않는다."""
    t = thread_factory(target=run_key_loop, args=(store, tmp_root), daemon=True, name="key-worker")
    t.start()
    return t


def load_stem_splitter(tmp_root: Path, factory=None):
    """Stem 모델을 불러온다. 실패해도 워커는 Stem 없이 MR만 만든다(Stem은 덤)."""
    from mrengine.separate import MODEL_DIR
    from mrengine.stems import STEM_MODEL, DemucsSplitter

    factory = factory or DemucsSplitter
    try:
        splitter = factory(STEM_MODEL, MODEL_DIR, tmp_root / "_stem")
    except Exception as exc:
        log.warning("Stem 모델 로드 실패(%s), Stem 없이 동작합니다", type(exc).__name__)
        return None
    log.info("Stem 모델 로드 완료: %s", STEM_MODEL)
    return splitter


def load_crowd_remover(tmp_root: Path, factory=None):
    """관객(박수·환호) 제거 모델. 실패하면 None → MR은 관객 제거 없이 나간다(덤 단계)."""
    from mrengine.crowd import CROWD_MODEL, AudioSeparatorCrowd
    from mrengine.separate import MODEL_DIR

    factory = factory or AudioSeparatorCrowd
    try:
        remover = factory(CROWD_MODEL, MODEL_DIR, tmp_root / "_crowd")
    except Exception as exc:
        log.warning("관객 제거 모델 로드 실패(%s), 관객 제거 없이 동작합니다", type(exc).__name__)
        return None
    log.info("관객 제거 모델 로드 완료: %s", CROWD_MODEL)
    return remover


def lazy_crowd_remover(tmp_root: Path, factory=None) -> Callable[[], object]:
    """관객 제거 모델을 처음 고른 작업이 올 때 불러와 계속 쓴다(모델 0.9GB, RAM 16GB라 미리 올리지 않음).
    불러오기가 실패하면 None을 주고, 다음 작업 때 다시 시도한다."""
    box: list = []

    def get():
        if not box:
            remover = load_crowd_remover(tmp_root, factory)
            if remover is None:
                return None
            box.append(remover)
        return box[0]

    return get


def load_instrument_models(loader=None):
    """피아노·현악 모델(Stem v2)을 불러온다. 없거나 실패하면 None → Stem은 4트랙(덤이라 워커는 계속)."""
    if loader is None:
        from mrengine.instruments import load_instruments as loader
    try:
        inst = loader(device="cuda")
    except Exception as exc:
        log.warning("피아노·현악 모델 로드 실패(%s), Stem은 4트랙으로 동작합니다", type(exc).__name__)
        return None
    if inst is None:
        log.info("피아노·현악 모델 파일 없음, Stem은 4트랙")
    else:
        log.info("피아노·현악 모델 로드 완료: %s", ", ".join(inst))
    return inst


def build_engine(tmp_root: Path) -> EngineFn:
    from mrengine.pipeline import PipelineConfig
    from mrengine.separate import DEFAULT_MODELS, MODEL_DIR, AudioSeparatorBackend

    separators = [AudioSeparatorBackend(m, MODEL_DIR, tmp_root / "_sep") for m in DEFAULT_MODELS]
    cfg = PipelineConfig(strength=1.0, ensemble_method="avg")
    log.info("모델 로드 완료: %s", ", ".join(DEFAULT_MODELS))
    splitter = load_stem_splitter(tmp_root)
    instruments = load_instrument_models() if splitter is not None else None
    # 관객 제거는 사용자가 고른 작업에만(12-14 대표): 스튜디오 합창곡에선 복구한 합창까지 지울 수 있어(12-13 측정) 기본으로 켜지 않는다
    crowd = lazy_crowd_remover(tmp_root)
    score = lazy_score_maker(tmp_root) if instruments else None  # 피아노 트랙이 있어야 악보를 만든다

    return make_engine(separators, cfg, splitter, instruments, crowd, score)


SCORE_KINDS_DEFAULT = ("piano", "drums")


def lazy_score_maker(tmp_root: Path, loader=None, drum_loader=None) -> Callable[[Path, tuple[str, ...]], dict]:
    """피아노·드럼 악보 만들기(Ladida Score 1차 12-23, 드럼 12-27). 채보 모델은 첫 악보 작업 때 불러와 계속 쓴다.
    MuseScore가 없으면 건너뛴다(작업은 그대로 완료). 한쪽이 실패해도 다른 쪽 악보는 남긴다.
    kinds에 없는 쪽은 아예 만들지 않는다(대표 12-27: 고른 악보만 — 모델을 돌리지 않아 처리 시간도 준다)."""
    box: dict = {}

    def guarded(key: str, name: str, out: Path, fn) -> dict:
        try:
            return fn()
        except Exception:  # 반쯤 만든 그 악보 파일만 지운다
            log.warning("%s 만들기 실패(작업은 완료)", name, exc_info=True)
            for f in (Path(out) / "score").glob(f"{name}*"):
                f.unlink(missing_ok=True)
            return {f"{key}_skipped": "error"}

    def make(out: Path, kinds: tuple[str, ...] = SCORE_KINDS_DEFAULT) -> dict:
        import mrengine.score as S
        from mrengine.score.render import musescore_path, render_musescore

        mscore = musescore_path()
        if mscore is None:
            return {"score_skipped": "renderer_missing"}

        def rend(xml, dest, name):
            return render_musescore(xml, dest, name, mscore)

        def piano_model():
            if "piano" not in box:
                if loader is None:
                    from mrengine.score.transcribe import load_transkun
                    box["piano"] = load_transkun("cuda")
                else:
                    box["piano"] = loader()
            return box["piano"]

        def drum_model():
            if "drums" not in box:
                if drum_loader is None:
                    from mrengine.score.drums import load_drum_transcriber
                    box["drums"] = load_drum_transcriber()
                else:
                    box["drums"] = drum_loader()
            return box["drums"]

        rep: dict = {}
        if "piano" in kinds:
            rep.update(guarded("score", S.NAME, out, lambda: S.make_piano_score(out, piano_model(), rend)))
        if "drums" in kinds:
            rep.update(guarded("score_drums", S.DRUM_NAME, out, lambda: S.make_drum_score(out, drum_model(), rend)))
        return rep

    return make


# 악보 종류별로 필요한 스템(그 밖은 피아노 D 방식 재료라 피아노를 고를 때만 필요).
_SCORE_KIND_TRACKS: dict[str, tuple[str, ...]] = {"piano": ("piano", "other"), "drums": ("drums",)}


def score_stem_tracks(kinds: tuple[str, ...]) -> tuple[str, ...]:
    """고른 악보 종류에 필요한 스템만(대표 12-27: 고르지 않은 쪽 모델은 아예 돌리지 않음)."""
    out: list[str] = []
    for k in kinds:
        out.extend(_SCORE_KIND_TRACKS.get(k, ()))
    return tuple(out)


def make_engine(separators, cfg, splitter=None, instruments=None, crowd=None, score=None) -> EngineFn:
    """작업 종류별 엔진. 보컬 제거(mr)는 MR·보컬만, 악기 분리(stem)일 때만 Stem 트랙을 만든다(대표 12-13: 낭비).
    crowd는 관객 제거기를 돌려주는 함수(처음 쓸 때 로드). 작업이 '관객 소리 지우기'를 골랐을 때만 쓴다(12-14).
    score는 (결과 폴더, 고른 악보 종류)로 악보를 만드는 함수. 악보 작업(score)일 때만, 실패해도 작업은 완료
    (12-26: 메뉴마다 그 메뉴의 결과만). 악보 작업은 고른 종류에 필요한 트랙만 내부에서 분리하고(피아노=피아노+그 밖,
    D 방식 재료 / 드럼=드럼), 쓰고 난 그 밖·드럼은 악보를 만든 뒤 지운다."""
    from mrengine import pipeline

    load_crowd = crowd

    def run(
        inp: Path, out: Path, should_stop, tool: str = "mr", crowd: bool = False,
        score_kinds: tuple[str, ...] = SCORE_KINDS_DEFAULT,
    ) -> dict:
        is_score = tool == "score"
        split = tool in ("stem", "score")
        crowd_on = crowd and not is_score
        remover = load_crowd() if (crowd_on and load_crowd is not None) else None
        report = pipeline.run_pipeline(inp, out, separators, cfg, should_stop=should_stop,
                                       stem_splitter=splitter if split else None,
                                       instruments=instruments if split else None, crowd=remover,
                                       stem_tracks=score_stem_tracks(score_kinds) if is_score else None)
        if crowd_on and remover is None:
            report["crowd_skipped"] = "model_unavailable"
        if is_score and score is not None and not should_stop():
            try:
                report.update(score(out, score_kinds))
            except Exception:  # 악보가 실패해도 MR·피아노 트랙은 완료: 반쯤 만든 파일을 지운다
                log.warning("피아노 악보 만들기 실패(작업은 완료)", exc_info=True)
                shutil.rmtree(Path(out) / "score", ignore_errors=True)
                report["score_skipped"] = "error"
        if is_score:
            for name in ("other.mp3", "drums.mp3"):  # 악보용 내부 트랙: 올리지 않는다
                (Path(out) / name).unlink(missing_ok=True)
        return report

    return run


def main() -> int:
    from dotenv import load_dotenv

    from mrengine.worker.supabase_store import SupabaseJobStore

    load_dotenv(ENGINE_DIR / ".env")
    tmp_root = Path(os.environ.get("WORKER_TMP", ENGINE_DIR / "out" / "worker"))
    tmp_root.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler(tmp_root / "worker.log", encoding="utf-8")],
    )
    url, key = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not key:
        log.error("engine/.env에 SUPABASE_URL과 SUPABASE_SERVICE_ROLE_KEY가 필요합니다.")
        return 1
    try:
        lock = acquire_single_instance(tmp_root / "worker.lock")
    except WorkerAlreadyRunning as e:
        log.error("%s. 이 창은 닫아도 됩니다.", e)
        return 1
    store = SupabaseJobStore(url, key)
    start_key_worker(SupabaseJobStore(url, key), tmp_root)  # 스레드마다 HTTP 클라이언트를 따로 쓴다
    start_render_worker(SupabaseJobStore(url, key), tmp_root)
    log.info("키 조절 처리 시작")
    engine = build_engine(tmp_root)
    log.info("워커 시작. 대기열을 기다립니다 (Ctrl+C로 종료)")
    try:
        run_loop(store, engine, tmp_root)
    except KeyboardInterrupt:
        log.info("워커 종료")
    finally:
        lock.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
