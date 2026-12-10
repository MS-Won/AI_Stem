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

## Progress (2026-12-11)
- **방침:** 유입 총력(검색 페이지·쇼츠·r/choir 12-15·PH 12-16) + 엔진은 대표 지시로 Stem·합창 품질 진행. 외부 사용자 12-09~10 몇 명 작업 시작.
- **12-10~11 완료:** ① PC 블루스크린(12-09 0x1A, RAM 불안정) 원인 기록 → 대표가 RAM 32GB 교체 예정(16GB 부족으로 학습·평가 3번 강제 종료). ② 청취 판정: 피아노 pno1 합격, 현악 str6 접음(str5 유지), 기타 gtr1·gtr2b 모두 보헤미안 솔로 못 뽑아 **기타 접음**. ③ 워커 저장소 업로드·다운로드 3회 재시도(`worker/retry.py`). ④ **동호회 합창 녹음 7곡** 확보(`engine/out/data/train_in/합창곡/`, 깨끗한 5곡 + 로렐라이 육성; Raise you up 육성 파일 오류, 로렐라이 MR에 목소리) → **합창 시험지** `engine/scripts/choirset/bench.py`(build/run/score, 정답 MR 대비 SDR·keep·leak). ⑤ 시험지로 운영 문제 발견: '복구'는 거의 0이고 **합창 구간 음량 맞춤(+6dB)이 MR을 정답보다 키움** → 상한 1.5dB 배포(c70a0b5), 실제 엔진 SDR 6.9→10.9dB. ⑥ **Stem v2 배포**(d777f81): 보컬·드럼·베이스·피아노·현악·그 밖 6트랙(`mrengine/instruments.py`, 가중치 `engine/models/stem_piano.pt`·`stem_strings.pt`는 `scripts/inst/export_stem_weights.py`로 생성, 없거나 실패하면 4트랙). 테스트 잡 4849f5bd 10:39곡 4분 13초. 워커 01:08 재시작.
- **남은 일:** 대표가 결과 화면 6트랙 믹서 눈으로 확인 / 합창 MR 모델 mr2(동호회 육성으로 Kim 미세조정, 시험지로 판정, **RAM 교체 뒤 권장**) / Raise you up 육성 교체(대표) / 12-15 r/choir, 12-16 PH·쇼츠 유입 점검.
- **확정된 결정(다시 묻지 말 것):** 유튜브 추출 안 함 / Stem은 복구 MR에서 나눔(12-11부터 6트랙) / Demucs Beta만 / 사업자등록 보류(신호: 외부 사용자 2주 연속 주 30명 또는 실제 주문) / '유료 출시 알림' 버튼 안 함 / 키 조절 Beta 무료 / 크몽 보류 / 쇼츠 영문판 안 만듦(유튜브 번역 기능으로 충분) / 스플릿파크 비교 테스트 안 함 / 쇼츠 저작권 신경 안 씀(대표) / 답변은 한국어만 / 기타 트랙 안 넣음(12-10) / 현악은 str5(str6 접음) / 합창 구간 음량 상한 1.5dB(12-11) / 동호회 합창 7곡 상업·학습 사용 권리 확인됨(대표).
- **쇼츠 만드는 법:** 스크립트 scratchpad(세션 한정)라 재작성 필요. 1080x1920, 배경 0x14121f, showwaves cline 0xf5c86b, 맑은고딕 Bold(`C\:/Windows/Fonts/malgunbd.ttf`), 원곡 8초→MR 8초→끝 화면 3초(`Ladidalab.com/yt`, 무료 사용 가능). '−' 글자는 안 나오니 '-' 사용. Stem판: 같은 40초 구간에서 원곡8→보컬6→드럼6→베이스6→그 밖6→반주8초, 구간 음량 맞춤, ffmpeg 새 버전은 `-/filter_complex 파일`. 업로드 파일 <10MB(crf 26). 유튜브 업로드는 claude-in-chrome(studio → 만들기 → 동영상 업로드, file_upload). **제목·설명 끝을 해시태그로 끝내면 추천창이 떠 입력이 꼬임, Escape는 창을 닫아 버림** → 해시태그는 설명 중간 줄에.
- 운영 메모: verify-rls는 워커 끄고 1분 뒤. DB 조회는 PowerShell `npx.cmd supabase db query --remote --read-only`. 워커 `engine/run_worker.bat`(대표 승인 시 재시작). 테스트 곡은 `engine/scripts/enqueue_test.py <파일>`(테스트 계정), 결과는 engine/.env 서비스 키로 Storage `results`에서 받음(`mr_restored_mp3` 키, baseline 아님). 대표가 휴대폰일 땐 MP3/MP4를 SendUserFile.
