"""워커 테스트용 가짜 저장소. 네트워크 없이 호출을 기록한다."""
from __future__ import annotations

from pathlib import Path

from mrengine.worker.store import Job


class FakeStore:
    def __init__(self, jobs: list[Job] | None = None, expired: list[Job] | None = None):
        self.queue = list(jobs or [])
        self.expired_jobs = list(expired or [])
        self.calls: list[tuple] = []
        self.uploads: dict[str, tuple[Path, str]] = {}
        self.completed: dict[str, tuple[dict, dict]] = {}
        self.failed: dict[str, str] = {}
        self.download_error: Exception | None = None
        self.heartbeat_errors: list[Exception] = []
        self.delete_errors: dict[str, Exception] = {}
        self.complete_errors: list[Exception] = []
        self.fail_errors: list[Exception] = []
        self.requeue_errors: list[Exception] = []
        self.canceled: set[str] = set()
        self.analyses: list[dict] = []
        self.analysis_errors: list[Exception] = []
        self.usage: int | Exception = 0  # storage_usage_bytes가 돌려줄 값(예외면 던진다)
        self.fail_upload_for: set[str] = set()  # 이 파일 이름으로 끝나는 업로드는 실패

    def claim(self):
        self.calls.append(("claim",))
        return self.queue.pop(0) if self.queue else None

    def complete(self, job_id, output_paths, report):
        self.calls.append(("complete", job_id))
        if self.complete_errors:
            raise self.complete_errors.pop(0)
        self.completed[job_id] = (output_paths, report)

    def fail(self, job_id, error):
        self.calls.append(("fail", job_id))
        if self.fail_errors:
            raise self.fail_errors.pop(0)
        self.failed[job_id] = error

    def requeue_stale(self):
        self.calls.append(("requeue_stale",))
        if self.requeue_errors:
            raise self.requeue_errors.pop(0)
        return 0

    def heartbeat(self):
        self.calls.append(("heartbeat",))
        if self.heartbeat_errors:
            raise self.heartbeat_errors.pop(0)

    def download_input(self, path, dest):
        self.calls.append(("download_input", path))
        if self.download_error:
            raise self.download_error
        Path(dest).write_bytes(b"fake input")

    def upload_result(self, path, src, content_type):
        self.calls.append(("upload_result", path))
        if any(path.endswith("/" + n) for n in self.fail_upload_for):
            raise OSError("upload failed")
        self.uploads[path] = (Path(src), content_type)

    def storage_usage_bytes(self):
        self.calls.append(("storage_usage_bytes",))
        if isinstance(self.usage, Exception):
            raise self.usage
        return self.usage

    def expired(self, limit):
        self.calls.append(("expired",))
        out, self.expired_jobs = self.expired_jobs[:limit], self.expired_jobs[limit:]
        return out

    def delete_files(self, job):
        self.calls.append(("delete_files", job.id))
        if job.id in self.delete_errors:
            raise self.delete_errors[job.id]

    def mark_files_deleted(self, job_id):
        self.calls.append(("mark_files_deleted", job_id))

    def is_canceled(self, job_id):
        self.calls.append(("is_canceled", job_id))
        return job_id in self.canceled

    def save_analysis(self, analysis):
        self.calls.append(("save_analysis",))  # 작업 번호를 넘기지 않는다(사용자와 끊기)
        if self.analysis_errors:
            raise self.analysis_errors.pop(0)
        self.analyses.append(analysis)

    def count(self, name: str) -> int:
        return sum(1 for c in self.calls if c[0] == name)
