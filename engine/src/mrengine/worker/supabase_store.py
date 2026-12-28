"""JobStore의 실제 구현 (supabase-py 2.34). service role 키로만 쓴다."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from supabase import create_client

from mrengine.worker.keys import KeyRequest
from mrengine.worker.renders import RenderRequest
from mrengine.worker.retry import retry
from mrengine.worker.store import Job


def _job(row: dict) -> Job:
    kinds = row.get("score_kinds") or ["piano", "drums"]
    return Job(id=row["id"], user_id=row["user_id"], input_path=row["input_path"], original_name=row["original_name"],
               tool=row.get("tool") or "mr", crowd=bool(row.get("crowd")), score_kinds=tuple(kinds))


def _key_request(row: dict) -> KeyRequest:
    return KeyRequest(
        id=int(row["id"]), job_id=row["job_id"], user_id=row["user_id"],
        semitones=int(row["semitones"]), source_path=row.get("source_path"),
    )


def _render_request(row: dict) -> RenderRequest:
    return RenderRequest(
        id=int(row["id"]), job_id=row["job_id"], user_id=row["user_id"], edit=row.get("edit") or {},
        key=int(row["key"]), guide_db=float(row["guide_db"]),
        mr_path=row.get("mr_path"), vocals_path=row.get("vocals_path"),
    )


class SupabaseJobStore:
    def __init__(self, url: str, service_key: str):
        self.c = create_client(url, service_key)

    def claim(self) -> Job | None:
        rows = self.c.rpc("claim_next_job").execute().data or []
        return _job(rows[0]) if rows else None

    def complete(self, job_id: str, output_paths: dict[str, str], report: dict) -> None:
        self.c.rpc("complete_job", {"p_job_id": job_id, "p_output_paths": output_paths, "p_report": report}).execute()

    def fail(self, job_id: str, error: str) -> None:
        self.c.rpc("fail_job", {"p_job_id": job_id, "p_error": error}).execute()

    def requeue_stale(self) -> int:
        return int(self.c.rpc("requeue_stale_jobs").execute().data or 0)

    def heartbeat(self) -> None:
        now = datetime.now(timezone.utc).isoformat()
        self.c.table("worker_status").update({"last_seen": now}).eq("id", 1).execute()

    def download_input(self, path: str, dest: Path) -> None:
        Path(dest).write_bytes(retry(lambda: self.c.storage.from_("uploads").download(path)))

    def upload_result(self, path: str, src: Path, content_type: str) -> None:
        retry(lambda: self.c.storage.from_("results").upload(
            path, Path(src), {"content-type": content_type, "upsert": "true"}
        ))

    def expired(self, limit: int) -> list[Job]:
        rows = self.c.rpc("expired_jobs", {"p_limit": limit}).execute().data or []
        return [_job(r) for r in rows]

    def delete_files(self, job: Job) -> None:
        self.c.storage.from_("uploads").remove([job.input_path])
        prefix = f"{job.user_id}/{job.id}"
        names = [f"{prefix}/{f['name']}" for f in self.c.storage.from_("results").list(prefix)]
        if names:
            self.c.storage.from_("results").remove(names)

    def storage_usage_bytes(self) -> int:
        return int(self.c.rpc("storage_usage_bytes").execute().data or 0)

    def is_canceled(self, job_id: str) -> bool:
        return bool(self.c.rpc("job_is_canceled", {"p_job_id": job_id}).execute().data)

    def mark_files_deleted(self, job_id: str) -> None:
        self.c.rpc("mark_files_deleted", {"p_job_id": job_id}).execute()

    def save_analysis(self, analysis: dict) -> None:
        self.c.rpc("save_analysis", {
            "p_schema_version": int(analysis.get("schema_version", 1)),
            "p_file_info": analysis.get("file_info", {}),
            "p_quality": {**analysis.get("quality", {}), "elapsed_s": analysis.get("elapsed_s")},
        }).execute()

    # ── MR 키 조절(keys.py): 키 스레드는 이 클래스의 인스턴스를 따로 만들어 쓴다 ──
    def claim_key_request(self) -> KeyRequest | None:
        rows = self.c.rpc("claim_next_key_request").execute().data or []
        return _key_request(rows[0]) if rows else None

    def download_result(self, path: str, dest: Path) -> None:
        Path(dest).write_bytes(self.c.storage.from_("results").download(path))

    def complete_key_request(self, req_id: int, output_path: str) -> None:
        self.c.rpc("complete_key_request", {"p_id": req_id, "p_output_path": output_path}).execute()

    def fail_key_request(self, req_id: int, error: str) -> None:
        self.c.rpc("fail_key_request", {"p_id": req_id, "p_error": error}).execute()

    def claim_render_request(self) -> RenderRequest | None:
        rows = self.c.rpc("claim_next_render_request").execute().data or []
        return _render_request(rows[0]) if rows else None

    def complete_render_request(self, req_id: int, outputs: dict[str, str]) -> None:
        self.c.rpc("complete_render_request", {"p_id": req_id, "p_outputs": outputs}).execute()

    def fail_render_request(self, req_id: int, error: str) -> None:
        self.c.rpc("fail_render_request", {"p_id": req_id, "p_error": error}).execute()
