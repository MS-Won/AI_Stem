"""시험지 mix.wav들을 실제 경로(enqueue_test.py --stem)로 분리하고 피아노 트랙을 문항 폴더에 받는다.
사용자당 동시 작업 3개 제한(too_many_active)이 있어 끝나는 대로 다음 문항을 넣는다.

사용: .venv/Scripts/python scripts/scorebench/run_sep.py <시험지 폴더> [받을 트랙=piano|drums]
jobs.txt(문항 번호, job id)를 이어서 쓰므로 중간에 멈춰도 다시 실행하면 이어진다.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client

ENGINE = Path(__file__).resolve().parents[2]


def delete_job_files(c, jid: str) -> None:
    """받은 시험 작업의 파일은 바로 지운다. 저장소(무료 1GB)가 70%를 넘으면 워커가 운영 작업의 Stem 업로드를
    건너뛴다(12-19: 시험 17개로 910MB → 피아노 트랙이 빠짐). 만료 정리와 같은 방식(삭제 + mark_files_deleted)."""
    r = c.table("jobs").select("user_id,input_path").eq("id", jid).single().execute().data
    c.storage.from_("uploads").remove([r["input_path"]])
    prefix = f"{r['user_id']}/{jid}"
    names = [f"{prefix}/{f['name']}" for f in c.storage.from_("results").list(prefix)]
    if names:
        c.storage.from_("results").remove(names)
    c.rpc("mark_files_deleted", {"p_job_id": jid}).execute()


def main() -> int:
    exam = Path(sys.argv[1])
    track = sys.argv[2] if len(sys.argv) > 2 else "piano"
    load_dotenv(ENGINE / ".env")
    c = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_ROLE_KEY"])
    jobs_file = exam / "jobs.txt"
    jobs = {}
    if jobs_file.exists():
        for line in jobs_file.read_text().split("\n"):
            m = re.match(r"(\d+) job ([0-9a-f-]+)", line)
            if m:
                jobs[m.group(1)] = m.group(2)
    items = sorted(d.name for d in exam.iterdir() if d.is_dir() and (d / "mix.wav").exists())
    pending = [i for i in items if i not in jobs]
    while True:
        # 끝난 작업의 피아노 트랙 받기
        rows = c.table("jobs").select("id,status,output_paths,error").in_("id", list(jobs.values())).execute().data if jobs else []
        by_id = {r["id"]: r for r in rows}
        active = 0
        for i, jid in jobs.items():
            r = by_id.get(jid)
            if r is None:
                continue
            dst = exam / i / f"sep_{track}.mp3"
            if r["status"] == "done" and not dst.exists():
                paths = r["output_paths"] or {}
                if f"{track}_mp3" in paths:
                    dst.write_bytes(c.storage.from_("results").download(paths[f"{track}_mp3"]))
                    # 다른 트랙도 받아 둔다(다른 악기 음 가려내기: 같은 음이 다른 트랙에 더 크게 있나 비교)
                    for key in ("vocals_mp3", "strings_mp3", "other_mp3", "bass_mp3"):
                        if key in paths:
                            (exam / i / f"sep_{key[:-4]}.mp3").write_bytes(c.storage.from_("results").download(paths[key]))
                    print(i, track, "받음", flush=True)
                else:
                    (exam / i / "sep_failed.txt").write_text(f"{track}_mp3 없음", encoding="utf-8")
                    print(i, track, "트랙 없음", flush=True)
                delete_job_files(c, jid)
            elif r["status"] in ("queued", "processing"):
                active += 1
            elif r["status"] not in ("done",):
                print(i, "상태", r["status"], r.get("error"), flush=True)
        # 빈자리만큼 넣기
        while pending and active < 3:
            i = pending[0]
            p = subprocess.run([sys.executable, str(ENGINE / "scripts" / "enqueue_test.py"),
                                str(exam / "_upload" / f"scorebench_{i}.wav"), "--stem"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=ENGINE)
            m = re.search(r"job ([0-9a-f-]{36})", p.stdout)
            if not m:
                break  # 제한에 걸림 → 다음 바퀴
            jobs[i] = m.group(1)
            with jobs_file.open("a") as f:
                f.write(f"{i} job {jobs[i]}\n")
            pending.pop(0)
            active += 1
            print(i, "넣음", jobs[i], flush=True)
        done = all((exam / i / f"sep_{track}.mp3").exists() or (exam / i / "sep_failed.txt").exists() for i in items)
        if done:
            print("모두 끝", flush=True)
            return 0
        time.sleep(20)


if __name__ == "__main__":
    raise SystemExit(main())
