"""테스트 곡을 실제 사용자 경로(업로드 → create_job)로 대기열에 넣는다.

사용: .venv/Scripts/python scripts/enqueue_test.py [곡 파일] [--stem|--score|--wedding] [--crowd] [--kinds=drums]   (곡 없으면 TEST_SONG_DIR에서 무작위, --stem은 악기 분리 작업, --score는 피아노 악보 작업, --wedding은 축가 작업, --crowd는 관객 소리 지우기, --kinds=piano,drums는 악보 종류)
처음 실행하면 테스트 계정(worker-test@example.com)을 만들고 비밀번호를 engine/.env에 적는다.
"""
from __future__ import annotations

import os
import random
import secrets
import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client

ENGINE = Path(__file__).resolve().parents[1]
ENV = ENGINE / ".env"
TEST_SONG_DIR = Path(r"D:\이전 노트북 백업\00 Musical\11 레미제라블\레미제라블25주년38트랙")
EMAIL = "worker-test@example.com"
CTYPES = {".mp3": "audio/mpeg", ".wav": "audio/wav", ".flac": "audio/flac", ".m4a": "audio/mp4"}


def ensure_test_user(url: str, service_key: str) -> str:
    pw = os.environ.get("TEST_USER_PASSWORD")
    if pw:
        return pw
    pw = secrets.token_urlsafe(24)
    admin = create_client(url, service_key)
    admin.auth.admin.create_user({"email": EMAIL, "password": pw, "email_confirm": True})
    with ENV.open("a", encoding="utf-8") as f:
        f.write(f"\n# enqueue_test.py 테스트 계정 ({EMAIL})\nTEST_USER_PASSWORD={pw}\n")
    return pw


def main() -> int:
    load_dotenv(ENV)
    url, anon, service = (os.environ.get(k) for k in ("SUPABASE_URL", "SUPABASE_ANON_KEY", "SUPABASE_SERVICE_ROLE_KEY"))
    if not (url and anon and service):
        print("engine/.env에 SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_ROLE_KEY가 필요합니다.")
        return 1
    tool = "stem" if "--stem" in sys.argv else "score" if "--score" in sys.argv else "wedding" if "--wedding" in sys.argv else "mr"
    crowd = "--crowd" in sys.argv
    kinds = next((a.split("=", 1)[1].split(",") for a in sys.argv[1:] if a.startswith("--kinds=")), None)
    args = [a for a in sys.argv[1:] if a not in ("--stem", "--score", "--wedding", "--crowd") and not a.startswith("--kinds=")]
    song = Path(args[0]) if args else random.choice(sorted(TEST_SONG_DIR.glob("*.mp3")))
    ext = song.suffix.lower()
    if ext not in CTYPES:
        print(f"지원하지 않는 형식: {ext}")
        return 1

    pw = ensure_test_user(url, service)
    user = create_client(url, anon)
    uid = user.auth.sign_in_with_password({"email": EMAIL, "password": pw}).user.id
    job_id = str(uuid.uuid4())
    path = f"{uid}/{job_id}/input{ext}"
    user.storage.from_("uploads").upload(path, song, {"content-type": CTYPES[ext]})
    params = {"p_job_id": job_id, "p_input_path": path, "p_original_name": song.name, "p_tool": tool, "p_crowd": crowd}
    if kinds:
        params["p_score_kinds"] = kinds
    user.rpc("create_job", params).execute()
    print(f"대기열에 넣음: {song.name} → job {job_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
