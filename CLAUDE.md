# CLAUDE.md

> **언어 규칙(최우선): 대표(사용자)에게 보내는 모든 답변은 한국어로만 쓴다.** 도구 출력·서브에이전트 보고서가 영어여도 답변은 한국어로 옮겨 쓴다. 코드·경로·명령어만 원문 그대로 둔다. 답변을 내보내기 전에 언어를 한 번 확인한다.

## 세션 시작 시
**먼저 `docs/STATE.md`를 읽어라.** 현재 진행 상황과 다음 할 일이 거기 있다.
- 맨 위 `## 대표 확인`의 대기 중인 결정부터 대표(사용자)에게 묻는다.
- 메인 세션은 MS Audio의 **기획실**이다. 부서와 흐름은 `docs/company/README.md`. 출시가 가장 중요하다.

## 프로젝트
**Ladida Lab**(대표 확정 2026-12-03, 이전 가칭 MS Audio. 회사·서비스 이름 하나로, 도메인 https://ladidalab.com 연결 완료 12-03). 합창이 있는 곡에서 합창 구간까지 꽉 찬 MR(반주)을 만드는 웹툴. 엔진은 Python `mrengine` (`engine/`), 웹은 `web/` (Phase 1).

## 문서 지도
- 설계: `docs/superpowers/specs/2026-11-24-choir-mr-mvp-design.md`
- 계획: `docs/superpowers/plans/2026-11-24-phase0-mr-engine.md`
- 로드맵: `docs/company/roadmap.md`
- 현재 상태: `docs/STATE.md`
- 할 일: `todo.md`
- 운영 체계 설계: `docs/superpowers/specs/2026-11-26-ms-audio-org-design.md`, 조직·흐름 요약: `docs/company/README.md`
- 청음실(대표가 귀가 되는 청취 루프): `listening/README.md` — 음원은 커밋 금지, 판정 문서만 커밋. 비효율 신호는 즉시 대표에게 보고
- 대표 보고서: `docs/company/reports/`, 결정 기록: `docs/company/decisions.md`

## 환경
- Python 3.12, 가상환경 `engine/.venv` (git 제외). ffmpeg/ffprobe는 PATH에 있어야 한다.
- 테스트: `engine/`에서 `.venv/Scripts/python -m pytest` (GPU 없이: `-m "not gpu"`)
- 설치: `pip install -e ".[gpu]" pytest`
- PyTorch CUDA 확인: `.venv/Scripts/python -c "import torch;print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"`
  기대 출력: `True NVIDIA GeForce RTX 3060`
- **주의**: `pip install -e ".[gpu]"`는 CPU 전용 torch를 깐다. 설치 직후 CUDA 휠로 교체해야 한다:
  `.venv/Scripts/python -m pip install --force-reinstall --no-deps torch torchvision --index-url https://download.pytorch.org/whl/cu130`
  (검증 버전: torch 2.14.1+cu130, 드라이버 610.88, audio-separator 0.48.0)

## 함정 (반드시 지킬 것)
- 오디오 배열은 `np.ndarray` float32 `(channels, samples)`, 44100Hz. 모노 입력을 받고 출력 채널 수는 입력을 따른다.
- 출력 길이는 입력 길이와 정확히 같다 (길면 자르고 짧으면 0으로 채움).
- **반목표 A1**: 복구는 원곡 믹스에 있는 정보만 쓴다. 생성 모델로 채우지 않는다. 어떤 시간-주파수 칸에서도 MR 크기가 원곡 믹스 크기를 넘지 않는다.
- 출력은 WAV 16-bit 44.1kHz + MP3 320kbps, 최종 피크 -1 dBFS 이하.
- `Test AR/` 음원, `engine/out/`, `engine/models/`는 절대 커밋하지 않는다.
- 경로에 한글과 `#`가 있다 (예: `#13 낡은 침대.mp3`). 외부 도구에는 ASCII 임시 이름을 쓴다.
- 외부 라이브러리 API는 계획서 예시를 믿지 말고 설치된 버전의 실제 시그니처를 확인한다.

## 작업 규칙
- TDD: 실패하는 테스트 먼저. pytest가 통과한 뒤에만 커밋한다.
- 커밋 메시지는 한국어로, 왜 그렇게 했는지를 남긴다.
- 작업이 끝나면 `docs/STATE.md`와 `todo.md`를 갱신한다.
- 큰 작업 단위(계획서 하나, 또는 하루 작업)가 끝나면: `auditor` 점검 → 대표 보고서 → `decisions.md`·STATE.md·todo.md 갱신 → 커밋 → **push** (평일 아침 예약 알림이 GitHub main을 읽는다).
- 오래 걸리는 작업이 끝나거나 대표 결정이 필요해지면 푸시 알림을 보낸다.

## Progress (2026-12-08)
- **다음 세션 첫 일: 대표 답 대기 4건** — ① 지인 성가대·찬양팀 1:1 카톡을 첫 할 일로(연결된 지인 있는지) ② 유튜브 쇼츠·채널 만들지(PD 미 육군 합창단 「Hark! The Herald Angels Sing」, 클립은 기획실이 엔진+ffmpeg로) ③ 다음 검색 페이지 '드럼 연습용 MR' ④ 대표가 `/mr-key`를 네이버·구글에 수집 요청. 그리고 `/admin` 외부 사용자 2명이 대표 본인(로그인 없이 사용)인지 확인.
- **대표 방침(12-08): 사용자 유입에 총력, 연구는 패시브로.** 외부 사용자 0명. 2주 스프린트 `docs/company/marketing/2026-12-08-acquisition-sprint.md`(목표 누적 20명). PH 12-16은 보너스. r/choir 소개 글 12-15(`2026-12-08-reddit-choir.md`, 댓글 3개 완료, 하루 1~2개 더).
- 12-08 배포: MR 키 조절 −6~+6(워커 09:33 재시작해 반영), 검색 페이지 https://ladidalab.com/mr-key (+/en), UTM 첫 방문 저장 + `/admin` 외부 사용자·유입 경로 표, admin 휴대폰 표 수정.
- 연구: **현악 분리 r1 완료·대표 청취 대기**(앱 전송, `listening/rounds/2026-12-08-strings-r1/`, 오늘 모델 str5 크게 개선·오케스트라는 미분리). 샘플 복원 r1: 드럼 후보·멜로디 접음·베이스 블라인드 재확인. Gabox fullness v3 사용 허락 답 대기. 다음 패시브 연구 후보: 박수·환호 분리, 6트랙, 드럼 복원 범위.
- **확정된 결정(다시 묻지 말 것):** 유튜브 추출 안 함 / Stem은 복구 MR을 4트랙으로 / Demucs는 Beta만 / 반복 채우기·음량 완화 접음 / 로고 L1 / 네이버 블로그 안 만듦 / 마케팅은 대표 할 일을 하나씩 / **사업자등록 보류**(신호: 외부 사용자 2주 연속 주 30명 또는 실제 주문) / **'유료 출시 알림 받기' 버튼 안 함** / 키 조절은 Beta 무료(결제 시 포함 여부는 미정, 추천은 MR 크레딧에 포함) / 크몽 보류 / 가격안 `2026-12-08-pricing-revenue-plan.md`(결정은 사용자 생긴 뒤) / **답변은 한국어만**.
- 운영 메모: verify-rls는 워커 끄고 1분 뒤. DB 조회는 PowerShell `npx.cmd supabase db query --remote --read-only`. 링크는 PC에선 Start-Process·크롬으로 열어 줌. 워커 `engine/run_worker.bat`(대표 승인 시 내가 Stop-Process로 재시작 가능했음). 대표가 휴대폰일 땐 청취 파일은 MP3로 SendUserFile. Reddit·지식iN은 내 도구로 안 열림 → 대표가 붙여 넣음. 12-15 10:07 알림 예약은 세션 한정(재시작 시 사라짐).
