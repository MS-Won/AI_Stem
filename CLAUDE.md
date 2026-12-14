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

## Progress (2026-12-14)
- **방침:** 유입 총력 + **Ladida Wedding(축가 완성본) 첫 유료 상품 준비**. Ladida Lab은 장기 본진으로 유지. 사업자등록 전까지 **후원제**(받기 화면에서 후원 요청).
- **12-12~14 완료:** ① 보컬 제거는 악기 분리 없이(처리 시간 약 절반), 악기 분리는 **5트랙**(현악 빼고 '그 밖'에 합침, 현악 재연구는 나중). ② **관객 소리 지우기** 업로드 선택 옵션 배포(결과 믹서에 '관객 소리' 트랙 S/M, 기본 뮤트; 축가 작업엔 안 씀). ③ 로그인 문구: 결과 24시간 보관·다른 기기에서 보기(가입 2곡 무료 문구 삭제). ④ 검색 색인 전략(`docs/company/marketing/2026-12-14-search-index-strategy.md`), 영어 저작권 가이드 제목·첫 문단, 영어 페이지 `lang="en"`, 로그인 검색 제외. ⑤ **축가 엔진·워커·DB 코드 완료**(`mrengine/wedding.py` 본식용 MR·연습용 가이드 MR(MR+보컬 −12dB)·한 키 낮은 예비본·편집(자르기·구간 빼기·페이드)·음량 −14 LUFS·**전곡 미리듣기 + 'Ladida Wedding' 소리 워터마크**(임시 TTS, 출시 전 교체); `worker/renders.py`; 마이그레이션 `supabase/migrations/20261215120000_wedding.sql` **원격 미적용**). ⑥ 메일 점검 체계(`docs/company/mail-routine.md`, Gmail `LadidaLab` 라벨 필터). 레딧 사람 인증 대표 완료. ⑦ dembrandt 설치(전역 0.47.0). **Voltra 레퍼런스 토큰**(`docs/company/design/2026-12-14-voltra-tokens.md`) + **웨딩 홈 시안** `docs/company/design/2026-12-14-wedding-voltra.html`(대표 흑백 축가 사진 `C:/Users/User/Desktop/KakaoTalk_20261214_223653.jpg`를 경로로 불러옴, 커밋 안 함).
- **남은 일:** (승인 대기) 축가 마이그레이션 원격 적용 → RLS 확인 → 워커 재시작 → 테스트 곡 끝까지 / 대표: 웨딩 홈 시안 보고 수정점, 후원 링크(토스 아이디 또는 카카오페이), 워터마크 미리듣기 감상(`engine/out/wedding_smoke/pkg2/wedding_preview_k0.mp3`), 연습용 MR 보컬 크기(−6/−12/−20dB 청취 파일 아직 안 만듦) / 3단계 `/wedding` 화면(후원 상자·받은 것 목록) → 4단계 추가 편집 요청서 / SaaSHub 정보 보완 / 12-15 r/choir 게시, 12-16 PH, 12-17 서치콘솔 점검, 12-21 색인 재확인 / 1월 사업자등록·토스 결제.
- **확정된 결정(다시 묻지 말 것):** 기존 목록(유튜브 추출 안 함, Demucs Beta만, 쇼츠 영문판 안 만듦, 답변 한국어만, 기타 트랙 안 넣음, 합창 음량 상한 1.5dB, 동호회 7곡 권리 확인 등) + 12-14: 웨딩 = 한국 한정·셀프 도구·저작권 상담 안 함·수작업 추가 편집(+3,000~5,000원) 넣음·크몽 안 함·전액 환불 없음(재처리 1회)·예식일 입력 안 받음·결제 후 14일 보관·자동 길이 줄이기 안 함 / 결제 체계: Lab 크레딧(3,900/9,900/24,900), Wedding 곡당 9,900원, 계정·결제 하나, 웨딩 전용 기능은 Lab에 안 줌 / 미리듣기 = 전곡 + 워터마크 / 웨딩 디자인 = Voltra 토큰 + 포인트 **비비드 핑크 `#FF3D7F`** + 대표 흑백 축가 사진(아래 그라데이션으로 하객 얼굴 묻음) / 네이버 서치어드바이저는 나중에 / 메일 답장은 건별 대표 승인.
- **운영 메모:** verify-rls는 워커 끄고 1분 뒤. DB 조회는 PowerShell `npx.cmd supabase db query --remote --read-only`. 워커 `engine/run_worker.bat`(대표 승인 시 재시작). 테스트 곡은 `engine/scripts/enqueue_test.py <파일>`. 메일 점검은 `docs/company/mail-routine.md` 검색식으로 마지막 점검 이후 전부. 크롬 도구는 `file://` 못 엶.
- **쇼츠 만드는 법:** 스크립트 scratchpad(세션 한정)라 재작성 필요. 1080x1920, 배경 0x14121f, showwaves cline 0xf5c86b, 맑은고딕 Bold(`C\:/Windows/Fonts/malgunbd.ttf`), 원곡 8초→MR 8초→끝 화면 3초(`Ladidalab.com/yt`, 무료 사용 가능). '−' 글자는 안 나오니 '-' 사용. Stem판: 같은 40초 구간에서 원곡8→보컬6→드럼6→베이스6→그 밖6→반주8초, 구간 음량 맞춤, ffmpeg 새 버전은 `-/filter_complex 파일`. 업로드 파일 <10MB(crf 26). 유튜브 업로드는 claude-in-chrome(studio → 만들기 → 동영상 업로드, file_upload). **제목·설명 끝을 해시태그로 끝내면 추천창이 떠 입력이 꼬임, Escape는 창을 닫아 버림** → 해시태그는 설명 중간 줄에.
