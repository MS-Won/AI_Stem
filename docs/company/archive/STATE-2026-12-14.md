# 현재 상태

## 대표 확인
- ★ 12-14 밤 **축가 DB 적용·워커 재시작 완료**(대표 승인): 마이그레이션 `20261215120000_wedding.sql` 원격 적용, verify:rls에 23번(축가 굽기 요청·설정 저장·워커 RPC 권한 12개) 추가해 모두 통과, 워커 22:54 재시작. 테스트(Marius & Cosette #1, `enqueue_test.py --wedding`): 작업 61초 → 굽기(키 −2, 5~40·50~88초, 끝 5초 페이드) 31초, 길이 72.94초·피크 −1.0dBFS·−18 LUFS(피크에서 멈춤). 워터마크 대표 OK, 가이드 보컬 −12dB 유지. **디자인 v2 대표 확인 대기**: 홈 = 사진 인트로 → 사용 방법 → 결과 예시 → 받는 파일 → 후원, '축가 MR 만들기'는 새 만들기 화면 `docs/company/design/2026-12-14-wedding-make.html`(올리기 → 처리 중 → 키·길이 → 받기+후원)로.
- 12-14 **웨딩(축가) 사업 계획서** `docs/company/reports/2026-12-14-wedding-plan.md` 결정 7개 대기(셀프 도구만·크몽 안 함 / ladidalab.com/wedding 먼저 / 9,900원 / 저작권위원회 상담 뒤 1월 첫 주 등록 / 브랜드 A·B안 / 안전장치 5개 / 연구소 청취 2분). 시안 https://claude.ai/artifact/TegJ9LKcBay86azrqmvsCZ
- 12-14 **중간점검 보고서** `docs/company/reports/2026-12-14-midpoint-review.md` 결정 4개 대기: ① 사업자등록 이번 주 시작(토스 계약은 신호 뒤) ② 첫 유료 = 보컬 제거+키 조절만 ③ '음원 복구' 문구 교체 + 합창 시험지 경쟁사 비교 ④ 가격(3,900/9,900/24,900)
- 12-14 검색 색인 전략 개발분 배포(저작권 가이드·Q&A 재배치, MR 뜻 제목, 로그인·작업 화면 검색 제외). 대표 결정 대기: GeekNews·디스콰이엇 게시 여부, Show HN 12-22. 네이버는 나중에.
- 12-14 **관객 소리 지우기 배포 완료(대표 확인 부탁):** 업로드 체크박스(보컬 제거·악기 분리 공통, 기본 꺼짐) → 결과 믹서 맨 아래 '관객 소리' 트랙(처음엔 M 눌림, 풀면 지운 박수가 돌아옴) + 받기 버튼. DB 20261214120000_job_crowd, 워커 03:19 재시작(모델은 첫 요청 때 로드). 실제 확인: 금지된 사랑(3:29) 끝 박수 −5.2dB, 관객 단계 88초 추가.
- 12-13 밤: ① **보컬 제거 작업은 악기 분리 안 함**(2c2e709, 처리 시간 약 절반) ② **악기 분리 6→5트랙**(현악 뺌: 솔로에 일렉기타, 2842f74, 현악은 재학습 후 재도입) — 워커 재시작 21:25, 테스트 잡 확인. ③ 박수 제거: 스튜디오 합창곡의 복구 합창까지 지워 **기본 포함 불가**, 엔진 코드만 넣고 꺼 둠. 다음 방식(선택 옵션/곡 앞뒤만) 대표 결정 대기. 근거 `docs/company/research/2026-12-13-crowd-removal.md`.
- ★ 12-12 **검색용 페이지 `/mr-copyright`·`/en/mr-copyright` 배포**(MR·반주 저작권 Q&A, FAQ 12개 FAQPage, 서치콘솔 영문 저작권 검색어 겨냥, 일반 정보·법률 자문 아님). 축가·성가·MR 뜻 페이지와 홈 하단에서 링크. **대표 할 일: 구글 서치콘솔·네이버 서치어드바이저에 두 주소 색인 요청.**
- ★ 12-12 **관리 화면 개편 배포**(620ec35, 마이그레이션 `20261212120000_admin_traffic.sql`): 서치콘솔식 유입 그래프(기간 7일·28일·3개월·1년, 지표 카드 방문자·페이지뷰·새 사용자·작업, 선 = 유입 경로 묶음 구글·유튜브·네이버·허깅페이스·레딧·PH·그 밖·직접), 방문 합계에 경로(첫 방문 쿠키 기준, 12-12부터), 작업 목록에 'MR 분리/악기 분리'·키 변환 횟수. 대표 화면 확인 대기. '(삭제됨) 이름'은 12-16 0시 이후 작업부터(처리방침 7일 고지) — 대표에게 설명함.
- 12-12 구글 서치콘솔(대표 캡처, 28일): 클릭 8·노출 192. 노출 검색어 대부분 'instrumental 저작권'류(영문)·'roformer stem separation'·'노래 ar' → 영문 저작권 Q&A·AR 뜻 페이지 보강 후보.
- ★ 12-11 **마케팅 집중(대표)**. `/admin` 맨 위에 방문자(오늘·7일·누적, 하루 1명 기준, 대표 브라우저·로봇 제외)와 페이지별 방문 표 배포(7abde89, 마이그레이션 `20261211120000_site_visits.sql` 원격 적용, anon 권한 점검 통과). 2주 DB 분석: 외부 사용자 14명·작업한 사람 6명, 유입 = 구글(홈 2·/mr-key 1·/app 1)·huggingface 1, **쇼츠 /yt 유입 0**. 다음: 크롬 연결되면 구글 서치콘솔·네이버 서치어드바이저 색인·검색어 분석 → 검색용 페이지 보강, 12-15 r/choir, 12-16 PH.
- 12-11 **Kim 단독 청취 라운드(kimonly-r1) 보류(대표: 나중에)**. 합창 시험지 엔진 전체 실행이 c00·c02까지 끝나고 c03(6분)에서 RAM 부족으로 꺼짐. 다시 할 때: `bench.py run KIMONLY --models vocals_mel_band_roformer.ckpt` → `score KIMONLY` → `scripts/kimonly_round.py run` → `clips`(끝난 곡은 건너뜀, 브라우저 등 닫고 한 번에 하나씩).
- ★ 12-11 밤 **합창 MR 모델 mr2 1차 → 운영 후보 아님**(`docs/company/research/2026-12-11-mr2-choir.md`). 동호회 4곡으로 Kim 미세조정, 시험곡 2곡(You'll be found·해바라기)은 학습 제외. 벌점 4판은 합창 누출 악화, 벌점 0판(mr2b)은 시험곡 +0.08dB·누출 -1.4dB로 미미(학습곡만 크게 좋아짐 → **녹음 곡 수가 병목**, 10곡 이상부터 재시도 가치). RAM 16GB로 문제없이 돌아감(GPU 4.8GB, RAM 여유 7GB). **덤 발견: 시험지에서 Kim 단독 분리가 지금 운영(Kim+HQ4 평균) 엔진보다 +0.6~0.9dB, 누출 -2~3dB** → 대표 결정: 청취 라운드로 확인할지(일반 곡 12-07 r2와 같이).
- ★ 12-11 새벽 **Stem v2 배포(6트랙: 보컬·드럼·베이스·피아노·현악·그 밖)**. 계획 `docs/superpowers/plans/2026-12-11-stem-v2-piano-strings.md`, 커밋 d777f81. 피아노 = pno1, 현악 = str5(가중치 `engine/models/stem_piano.pt`·`stem_strings.pt`, MODELS.md). 모델 없거나 실패하면 4트랙. 워커 재시작 01:08(로드 확인), 테스트 잡 4849f5bd(낡은 침대 10:39): 4분 13초(Stem 111초), 6트랙 업로드, 합 = MR(MP3 오차 -36dB). 웹 배포 확인(/stem 문구). **남은 확인: 결과 화면 6트랙 믹서를 대표가 실제 업로드로 눈으로 확인.**
- ★ 12-11 **합창 구간 음량 맞춤 상한 6 → 1.5dB 배포**(c70a0b5, 대표 확정). 동호회 합창 시험지(정답 MR 5곡, `engine/scripts/choirset/bench.py`) 실제 엔진 재확인: MR SDR 6.9 → 10.9dB, 합창 구간 크기 정답 대비 +0.03dB.
- ★ 12-10 **동호회 합창 녹음 7곡 확보**(권리 대표 확인, `engine/out/data/train_in/합창곡/`). 깨끗한 5곡 + 로렐라이 육성. Raise you up 육성 파일 오류(대표 교체 예정), 로렐라이 MR 파일에 목소리 섞임. 다음: 합창 MR 모델 mr2.
- 12-10 기타 트랙 접음(r1·r2), 대표 RAM 32GB 교체 예정(16GB 부족으로 작업 3번 강제 종료).
- ★ 12-10 밤 **기타 r2 청취 대기** `listening/rounds/2026-12-10-guitar-r2/task.md`(음원 `engine/out/research/guitar/send_gtr2b/`, 앱 전송 완료). gtr2b(gtr1에서 이어 12k): 피아노 착각 3곳 중 2곳 고침, 보헤미안 솔로는 조금만 뽑고 보헤미안 피아노는 여전히 착각. 판정 뒤 **Stem 확장(피아노 pno1 + 현악 str5 + 기타?) 한 번에 개발**(대표 결정 12-10: 기타 결과 보고 추가).
- ★ 12-10 판정: 피아노 pno1 합격(6s와 비슷), 현악 str6 접음(str5 유지). 워커 업로드 3회 재시도 반영·재시작(19:02). RAM 16GB가 학습 병목(메모리 부족으로 학습 강제 종료 1회) → 32GB 교체 권고.
- ★ 12-10 **기타 r1 판정: gtr1 매우 부족, Stem 안 넣음**(`listening/rounds/2026-12-10-guitar-r1/verdict.md`). 보헤미안 일렉 솔로 못 뽑음, 피아노를 기타로 착각(3곡), RaiseYouUp 먹먹·끊김. 트레몰로는 우리가 맞고 6s가 틀림. 다음: gtr2 한 번 더 할지 대표 결정 대기.
- ★ 12-10 **PC 블루스크린(12-09 14:2x, 0x1A MEMORY_MANAGEMENT)** → RAM 불안정 의심(11-29 0x0A, 12-06 1비트 오류와 같은 쪽). 대표 할 일: BIOS XMP 끄기, `mdsched` 메모리 검사, (선택) `nvidia-smi -pl 140`. str6 학습은 크래시 전 10k 완료, 숫자 평가: str5와 거의 같고 리드 보컬 누출만 -57.3→-60.6dB(`engine/out/research/strings6/eval_str6.log`). 실제 곡 청취 파일은 아직.
- ★ 12-09 **Gabox 안 씀 → 우리 MR 모델(mr1) 직접 개발**(decisions.md). 연구 순서: pno1(대표 청취 대기, 파일 보냄 `listening/rounds/2026-12-10-piano-r1/task.md`) → gtr1 → mr1 → str6.
- 12-09 삭제된 작업 이름: **2026-12-16부터 올린 작업**은 파일 삭제 뒤 `(삭제됨) 원래이름.mp3`로 남김(관리 화면·내 작업). 처리방침 변경 예고 게시(7일 전 고지 원칙), 그 전 작업은 종전대로 이름 지움. 마이그레이션 `20261209130000_keep_deleted_name.sql` 원격 적용.
- ★ 12-10 **기타 gtr1 1차 완료 → 청취 대기** `listening/rounds/2026-12-10-guitar-r1/task.md`(음원 `engine/out/research/guitar/send/`, 12개). 6s 대비: 실연 기타 13.9dB(6s 8.2), 현악 착각 -36.5(6s -15.9)로 r1 약점은 숫자상 해결. 그러나 합창 누출 -28(6s -38), 실제 곡에서 보헤미안 솔로로 보이는 기타를 놓치고 피아노를 기타로 착각 → Stem 투입 전 gtr2 필요 예상. 일렉/어쿠스틱 구분은 상업 가능 어쿠스틱 실연이 GuitarSet뿐이라 계획만. 문서 `docs/company/research/2026-12-10-guitar.md`. 다음: MR 모델 mr1 학습 중(12-09 11:00~).
- ★ 12-09 **MR 모델 mr1 접음**(12k). 운영보다 중역 +0.8dB(기준 +1 미만)인데, 그 몫도 대부분 'HQ4와 평균을 안 낸 효과'(Kim 단독과 거의 같음). 주기도문 누출은 운영보다 4dB 더 큼. 운영(Kim+HQ4) 유지. 문서 `docs/company/research/2026-12-10-mr-fullness.md`. 현악 str6 학습 중(str5에서 출발, 리드 보컬·리드 악기·합창 혼동 보강).
- ★ 12-10 **피아노 pno1 1차 완료 → 청취 대기** `listening/rounds/2026-12-10-piano-r1/task.md`(음원 `engine/out/research/piano/send/`, 곡 이름 MP3 12개). 상업 가능 데이터만으로 학습. 6s 대비: 실연 피아노 7.3dB(6s 6.7), 피아노 없는 곳 오검출 -70dB(6s -45), 합창 -70(6s -39), 리드 보컬 -57(6s -38). 약점: 기타 누출 -44(6s -52), 빽빽한 편곡 속 피아노. 문서 `docs/company/research/2026-12-10-piano.md`. 기타 gtr1 학습 중(12-09 06:06~), 그다음 현악 str6.
- ★ 12-09 **첫 외부 사용자 2명 작업 완료**(한국 가요, 대표 확인). 유입 기록은 둘 다 referrer google.com·첫 페이지 홈(utm 없음) → 구글 검색/구글 앱 경유로 보임(쇼츠 /yt 경유 아님). 1명은 악기 분리(Stem) 사용.
- ★ 12-09 악기 분리 확장(대표 결정: 직접 학습 본선, '쭉 진행'): 연구소가 피아노(pno1, 12-10 09시 1차) → 기타(일렉·어쿠스틱 한 트랙) → 현악 재학습(str6, 리드 보컬 누출 보강) 순서로 중간 확인 없이 진행. 각 단계 청취 라운드는 대표 몫. 근거 r1 판정 `listening/rounds/2026-12-09-stem7-r1/verdict.md`, 법무 `docs/company/legal/2026-12-09-piano-guitar-license.md`. 6s는 운영에 안 씀(목표치로만).
- ★ 12-09 홈페이지 정리 배포: 홈 CTA 아래·/stem의 검색용 페이지 링크 삭제(홈 하단 묶음·sitemap엔 남음), 모든 화면 오른쪽 위 구글 로그인 시 '내 작업 · 로그아웃'(익명은 '로그인'만), 내 작업 목록에 'MR 분리/악기 분리' 표시(jobs.tool, create_job p_tool, 마이그레이션 `20261209120000_job_tool.sql` 원격 적용, 예전 작업은 MR), 24시간 지난 완료 작업은 결과 보기 링크 없이 '24시간이 지나 파일 삭제됨', 곡 이름은 브라우저 localStorage(`ll_job_names`)에 기억해 같은 기기에선 삭제 뒤에도 보임(서버는 처리방침대로 24시간 뒤 이름 삭제 유지). verify:rls는 워커 끄고 다음에 돌릴 것(원격 RPC 직접 확인은 통과).
- ★ 12-09 Stem 쇼츠 6번째 공개(@LPBoi, 0:44): 「노래 한 곡을 보컬·드럼·베이스로 나누면? 머무르 꿈꾸던 어른이 되었나요」. 마지막 후렴(2:28~3:08) 40초를 원곡8→보컬6→드럼6→베이스6→그 밖6→반주8초로 이어 붙임(구간마다 원곡 음량에 맞춤, 최대 +12dB) + 끝 화면 3초. 결과는 job 4ceaa6bb. 다음: 12-16경 쇼츠 6개 조회수·/admin youtube 유입 점검.
- ★ 12-09 쇼츠 5개 공개 업로드(@LPBoi): 누가 죄인인가 / 보헤미안 랩소디(합창) / Seasons of Love / 축가 키 -2(마치 오늘처럼·감사). 유입은 ladidalab.com/yt(utm youtube)로 /admin 집계. Stem 쇼츠(머무르 「꿈꾸던 어른이 되었나요」 사비 40초)는 원본 파일이 0바이트라 대기. 구글 색인 요청 완료(wedding-mr·bass-extract·mr-meaning·hymn-mr, mr-key·drum-mr는 이미 색인), 네이버 수집 요청도 12-09 대표 완료(6개).
- 12-09 현악 채우기 r2 판정: 차이 별로 없음 → 6 유지, 접음 (verdict.md).
- ★ 12-09 재연주 r1 청취 대기(`listening/rounds/2026-12-09-strings-resynth-r1/`, 필수 18개 앱 전송). 곡 자체 소리(A2·B)가 외부 샘플보다 닮음. 11번=A1 지키는 운영 후보(원곡에서 뽑은 현악으로 빈 구간 교체).
- ★ 12-08 현악 r1 판정: 1·2 비슷, 3·4 오늘 나음, 끊김 미해결. 대표 아이디어 "현악 재연주(MIDI 변환+샘플 악기)" 의견 제시, 1일 패시브 실험 여부 답 대기.

- ★ 12-08 현악 분리 r1 청취 대기(앱 전송, `listening/rounds/2026-12-08-strings-r1/task.md`). 오늘 모델 str5: 진짜 현악 SDR 0.1→13.2dB, 합창 누출 -69dB로 크게 개선, 오케스트라는 아직 미분리, 낡은 침대는 현악 덜 뽑음. 상업 가능 공개 현악 모델 없음. 문서 `docs/company/research/2026-12-08-strings.md`. 사고: 학습 강제 종료 뒤 고아 프로세스로 RAM 부족·CUDA 오류 1회(워커는 정상).

- ★ **12-08 유입 경로 측정 배포(개발팀)**: 공개 페이지 첫 방문 때 `utm_*`·referrer 도메인(경로·검색어·IP 없음)을 쿠키 `ll_src`(30일, 첫 터치만)에 남기고, 익명 사용자 생성·첫 작업 때 `user_sources`에 사용자당 한 번 저장(RPC `record_first_touch`, 표는 사용자 읽기·쓰기 불가). `/admin` 맨 위에 "최근 7일 외부 사용자 N명(대표·테스트 계정 제외) · 외부 작업 N건 · 키 변환 N건"과 유입 경로별 표(utm_source → referrer 도메인 → 직접). 외부 = `admins`·`@example.com` 계정 제외(대표가 익명으로 쓴 기록은 못 거름). 마이그레이션 `20261208130000_first_touch.sql` 원격 적용, `npm run verify:source` 통과. **처리방침 반영은 법무 검토 필요(todo).** 링크 예: 지식iN `?utm_source=naver_kin&utm_medium=community&utm_campaign=beta&utm_content=kin01`, 카톡 `?utm_source=kakao&utm_medium=dm&utm_campaign=beta&utm_content=dm01`.
- ★ **12-08 검색용 페이지 4개 추가 배포(개발팀, 대표 지시 "색인을 위한 페이지 더 많이")**: `/wedding-mr`(축가 MR 구하는 법과 준비 순서 — 공식 MR → 원곡으로 만들기 → 키는 /mr-key 한 단락+링크 → USB·휴대폰 두 벌 → 리허설), `/bass-extract`(베이스 추출 — 4트랙 베이스 솔로·'베이스 · MP3' 받기·베이스 끈 연습, **악보·타브는 만들지 않음** 명시), `/mr-meaning`(MR·AR·인스트·노래방 MR·보컬 제거·Stem 뜻, "MR 제거"는 사실 보컬 제거), `/hymn-mr`(성가 MR — 가톨릭 성가·복음성가, 공식 반주 먼저, 공개 영상 권리·유튜브 주소로는 못 만듦, 파트별 분리 없음). 각 한/영(`/en/...`), FAQ 6~7개 FAQPage JSON-LD, 저작권 한 줄은 `/copyright`로, sitemap·canonical·hreflang·OG. 페이지 하단 '더 알아보기'로 관련 페이지 상호 링크(/mr-key↔/wedding-mr·/hymn-mr, /drum-mr↔/bass-extract 등), 홈 하단에 검색용 페이지 6개 묶음. 구조: 문구 파일 `web/src/lib/<이름>-page.ts` + 모음 `landing-pages.ts` + 공통 화면 `SearchLandingView`(새 페이지는 문구 파일·LANDINGS 한 줄·두 줄짜리 page.tsx 2개). 테스트가 새 페이지 FAQ 질문·제목이 다른 검색용 페이지와 겹치지 않는지 확인. **대표 할 일: 네이버·구글에 4개 주소 수집 요청**(`/wedding-mr`, `/bass-extract`, `/mr-meaning`, `/hymn-mr`).
- ★ **12-08 검색용 페이지 `/drum-mr` 배포(개발팀)**: "드럼 연습용 MR 만들기 — 드럼 빼고 듣는 드럼리스 MR · 드럼 트랙 분리"(한/영, 3단계·장점·드럼만 뺀 파일 만드는 법·솔직한 한계·FAQ 7개 FAQPage JSON-LD·저작권 한 줄). 실제 흐름만 적음: 결과 화면 "트랙별로 듣기"에서 드럼 M(음소거)/S(솔로), 받기는 트랙별 MP3뿐 → "드럼만 뺀 한 파일 받기 버튼은 아직 없음, 트랙별로 받아 편집 프로그램에서 0초부터 겹치기"로 정직하게. 시작 버튼 `/app?tool=stem`. 홈 CTA 아래·`/stem`에 내부 링크, sitemap·hreflang. 검색용 랜딩 공통 화면 `LandingView`·`landing-page.ts`로 묶음(/mr-key도 같은 화면). **대표 할 일: 네이버·구글에 `https://ladidalab.com/drum-mr` 수집 요청.**
- ★ **12-08 검색용 페이지 `/mr-key` 배포(개발팀)**: "MR 키 조절 · 축가 MR 키 낮추기" 랜딩(한/영, 3단계 사용법·장점·몇 키가 자연스러운지·남녀 키 팁·FAQ 7개 FAQPage JSON-LD·저작권 한 줄), sitemap·canonical·hreflang·OG, 홈 CTA 아래·결과 화면 키 바꾸기에 내부 링크. **대표 할 일: 네이버 서치어드바이저 웹페이지 수집 요청·구글 Search Console URL 검사 → 색인 생성 요청**(`https://ladidalab.com/mr-key`).
- ★ **12-08 MR 키 조절 배포(개발팀, 계획서 `docs/superpowers/plans/2026-12-08-mr-key-change.md`)**: 결과 화면 "키 바꾸기"(−6~+6 반음, 템포 유지, rubberband) → 워커가 `results/{uid}/{job}/mr_key_{p|m}{n}.mp3`로 올림, 같은 키는 캐시. DB 마이그레이션 `20261208120000_key_change.sql` 원격 적용, `npm run verify:key` 18/18 통과, 테스트 잡(마치 오늘처럼) −2키를 실제 저장소로 끝까지 처리(20초). 웹은 push로 배포. **워커 재시작 필요(대표)** — 재시작 전에는 요청이 "차례를 기다리는 중"으로 남을 뿐 화면은 정상. 관리 화면에 "최근 7일 키 변환 N회". Beta 무료·무제한, 결제 때 유료 후보.
- ★ **12-15 알림: r/choir 소개 글 게시일(12-15 또는 PH 당일 12-16).** 글·규칙: `docs/company/marketing/2026-12-08-reddit-choir.md`. 그때까지 대표는 하루 1~2개 댓글. 게시 당일 댓글 답변 초안은 기획실.
- ★ 12-08: 샘플 복원 r1 판정 기록(드럼 후보, 멜로디 접음, 베이스 블라인드 재확인). 연구소: 현악 분리 하루 집중(23시 보고).
- **★ 12-07 같은 곡 샘플 복원 연구 1일째**(`docs/company/research/2026-12-07-sample-restore.md`, 커밋 29cd912): 지금 엔진은 드럼·베이스를 거의 안 깎음, 깎이는 건 멜로디(Circle of Life other -13dB). 드럼 복원은 Do You Hear 큰북 3개에서 쓸 만함. 베이스 출렁임은 원래 반주에 있고 남자 목소리가 덮던 것 → 베이스 갈래 접음 제안. 멜로디는 재료 부족. **대표 청취 대기: `listening/rounds/2026-12-07-sample-restore-r1/task.md`(5곡, 3.6분, MP3)**.
- **★ 12-07 r2 판정 끝**(`listening/rounds/2026-12-07-separation-r2/verdict.md`): **Gabox fullness v3 단독 2승 1무 → 엔진 교체 후보, 라이선스 허락이 먼저.** 절충(MIX)·베이스 보정은 접음. 05 소리 커짐은 원곡 그대로(복구 과다 아님). **12-07 대표가 Gabox에 문의 보냄**(HF 토론 + Discord `@gaboxr7`, 초보·음악 애호가 말투로 다듬은 문구). 답 오면 조건 검토, 그 전엔 반영 안 함.
- **★ 12-07 밤샘 미세조정 결과(03:57~07:18, 워커 끔)**: `docs/company/research/2026-12-07-finetune-overnight.md`. Kim 미세조정 3회 모두 실제 곡 01에서 드럼 구간을 더 지움 → **운영 후보 아님, 합성 데이터 미세조정은 멈춤**. 막힌 곳은 상업 사용 가능한 진짜 합창 데이터 부재(**Dagstuhl ChoirSet은 CC BY-NC-SA, 비상업 — 이전 문서 정정**). 다시 열 조건: 권리 계약한 합창 녹음, 유료 데이터셋, ChoralSynth SA 법무 확인. 현악 분리 맛보기(합성 SDR 9.3dB) 대표 청취 대기: `engine/out/research/strings/s09|s16/01_strings.wav`. **워커 재시작 필요(대표).**
- **★ 12-07 분리 연구(대표 지시: 연구 지속, 최고 품질)**: 1차(`docs/company/research/2026-12-06-separation-cut.md`) 결론 = 리드 끊김·베이스 출렁임은 분리 모델 한계. 2차 벤치마크(`2026-12-06-separation-benchmark.md`, 모델 24·조합 25): 숫자로 확실한 승자 없음, **대표 확인 청취에서 Gabox fullness v3가 가장 MR 같음**, 베이스는 4-stem 재구성(B1)이 덜 출렁임. **대표 청취 대기: `listening/rounds/2026-12-07-separation-r2/task.md`(7쌍, 5분)** → 판정을 verdict.md에. 이기면 라이선스 문의(Gabox, 무료 아닐 수 있음) 먼저, 반영은 그 뒤. A1 투영(칸마다 MR≤원곡)은 손해 거의 없음 → 반영 후보. 미세조정은 워커와 GPU 공유로 1초 조각만 가능(밤 12GB 재측정·클라우드는 대표 결정). 피아노 분리는 가능(htdemucs_6s·BS-Roformer-SW, 둘 다 상업 위험), 현악 전용 모델 없음. 출시 전 새 기능 안 넣음.
- **★ 12-06 운영 위험**: 연구 중 audio-separator가 체크섬 실패로 운영 모델 `vocals_mel_band_roformer.ckpt`를 지웠다가 복구(해시 87201f… 확인). 1비트 오류 → **RAM 불안정 의심**. 대표 결정 대기: 메모리 진단, `engine/models` 백업, 워커가 모델을 지우지 않게 감싸기(개발팀).
- **★ 다음 세션 바로 이어서 (12-06 밤, /clear 전 저장)**:
  1. **마케팅(하나씩 안내 중)**: 다음 = 지식iN 답변 1건. 대표가 지식iN에서 최근·미채택 질문(합창 MR/성가대 MR/찬양 MR 만들기/보컬 제거 반주/축가 MR) 하나를 골라 붙여 주면, `docs/company/marketing/2026-12-06-launch-channels.md` 답변 초안 1~3을 그 질문에 맞게 다듬어 줌(링크 없이 이름만). 지식iN은 크롬 도구로 못 염. 그 뒤: Reddit/Facebook 댓글, 네이버 광고(가입→단가).
  2. **Product Hunt 12-16(수) 예약 완료**(launch_id 1345729, 한국 16일 17:00 시작, 24시간 댓글 응대). Product Hunt MCP 연결됨(user scope).
  3. **음량 r1 판정 끝**: LR(보정 완화) 기준 미달, 대표는 꽉 찬 볼륨 선호 → 다음 연구는 **분리 단계가 리드·베이스를 깎는 문제**(01 리드 끊김, 06 베이스 출렁임). `listening/rounds/2026-12-06-loudness-r1/verdict.md`. 연구 기간 12-13까지.
  4. **할 일 추가**: 4트랙 결과 화면에 A/B(복구 vs 일반 분리) 비교 다시 넣기(지금 Stem 있으면 숨김 → 차별점이 안 보임).
  5. 해외 도구 모음 제출 완료: AlternativeTo·Future Tools·SaaSHub(무료 대기), Supertools 메일. 회사 메일 hello@ladidalab.com(Cloudflare Email Routing → 대표 Gmail, 받기 전용).
  6. 오늘 배포: L1 로고 전체 반영(홈 히어로 포함), Stem 진입 시 "악기 분리(Stem)" 제목(/app?tool=stem), Stem 페이지 문구, 가이드 도식.
  7. 미해결: VS Code 터미널 링크 Ctrl+클릭 안 됨 → 링크는 Start-Process 또는 크롬 도구로 열어 줌.
- **Product Hunt (12-06)**: 런치 초안 완성(주소 ladidalab.com, L1 썸네일, 갤러리 3장, 첫 댓글, 카테고리 Design & Creative, **출시일 2026-12-16(수), 한국 시간 16일 17:00 시작**). 예약 버튼은 대표가 직접 누름(Schedule launch). 출시일 24시간 댓글 응대 필요. 초안: producthunt.com/posts/new/WL7YSLFNTWXJF2T2CVI3HXZBCD2NWN7VRT
- **마케팅 진행(12-06)**: ① Product Hunt 예약 완료(12-16) ② AlternativeTo ③ Future Tools ④ SaaSHub 제출 완료(모두 무료 대기) → 다음 ⑤ Supertools. 회사 메일 hello@ladidalab.com 생김(Cloudflare Email Routing → 대표 Gmail, 받기 전용). 실행안 `docs/company/marketing/2026-12-06-launch-channels.md`
- **다음 세션 먼저 (2026-12-06 저녁 정리, 사용량 한계로 중단)**:
  1. `git status`·`git log origin/main..main` 확인 → 백그라운드에서 돌던 두 작업이 **로컬 커밋만** 남겼을 수 있음: ① 가이드 6편 도식·표(개발팀, push·배포 안 함) ② 음량 출렁임 연구(연구소, `docs/company/research/2026-12-06-loudness-pumping.md`, 라운드 `listening/rounds/2026-12-0X-loudness-r1/`). 테스트 통과 확인 후 push(가이드는 배포됨 → 화면 확인).
  2. ~~로고 선택~~ **L1 확정·반영(12-06, 커밋 3e65774), 기능 아이콘 I1.** Product Hunt MCP 추가함(user scope) → 재시작 후 `/mcp`에서 producthunt 로그인 → 런치 "Ladida Lab" 채우기(Tagline/Description 입력 완료, 아이콘=web/public/brand/ladidalab-mark-240.png, 화면 캡처 필요). 예약은 캡처 뒤.
  (옛 메모) **대표 선택 대기: 로고·기능 아이콘 시안** `docs/company/design/2026-12-06-icons-preview.html`(브라우저로 열어 보여 줄 것). 기획실 추천 L2(채운 조각) + I1(가는 선). 고르면 상단 로고·favicon·홈 3박스·`web/public/brand` PNG 교체.
  3. 음량 출렁임 연구 결과 보고 → 청음실 라운드 대표 청취. 대표 단서: 출렁임은 **먹먹함(고음이 확 빠짐)**을 동반.
  4. 마케팅: 대표 할 일 **1번 Product Hunt 계정 만들기** 미완료(하나씩 안내, 실행표 `docs/company/marketing/2026-12-06-launch-channels.md`).
  5. **미해결: VS Code 통합 터미널에서 링크 Ctrl+클릭 시 경고음만 나고 안 열림**(대표 확인: 터미널 맞음, 설정 `terminal.integrated.defaultProfile.windows=Command Prompt`, `gpuAcceleration=off`, 링크 막는 설정 없음). 후보: Claude Code CLI가 마우스 입력을 잡는 문제, OSC8 링크 처리. 다음에 원인 찾기. 그때까지 페이지는 `Start-Process <URL>`로 대신 열어 줌.
- **2026-12-06 한 일**: 품질 분석 1단계 DB 반영·배포 / 로그인 링크·업로드 가이드 3줄 / Stem v1 배포(htdemucs, Beta만, 결제 전 교체) / 가이드 5편 한/영 게시 / 청음실 20곡+MR 판별, 반복 채우기 연구 접음 / 사업자등록 안내서 / 결제 설계서 / 마케팅 실행안·로고 PNG.
- **2026-12-06 Stem v1 배포 완료**: 마이그레이션 `20261206120000_storage_usage.sql` 적용, verify-rls 22번 통과, 워커 재시작(htdemucs 상주), push 배포. 실제 경로 테스트(The Docks 4, job 252436d0): drums/bass/other MP3 업로드·완료 확인. 결과 화면 4트랙 믹서는 배포 화면에서 아직 눈으로 확인 안 함 → 대표 청취 때 확인. Demucs는 Beta만, 결제 전 교체(결정 12-06). 반복 채우기 연구는 1일째 "접을 가능성 큼" 보고(대표 결정 대기).
- **악기 분리(Stem) v1 구현 완료(2026-12-06, 로컬 커밋, 미반영)**: 계획 `docs/superpowers/plans/2026-12-06-stem-v1.md`. 모든 MR 작업이 복구 MR을 드럼·베이스·그 밖으로 나눈 MP3를 함께 만들고(합 보정으로 4트랙 합 = 원곡), 결과 화면은 트랙이 다 있으면 4트랙 믹서(A/B 숨김), 저장소 70% 넘으면 Stem만 건너뜀, `/stem`·랜딩 Stem 상자 "준비 중" 뗌, `/admin`에 저장소 사용량. 스모크(3:36 곡): Stem +31초, GPU 최대 1.39GB, 트랙 MP3 각 8.6MB. **반영 순서(기획실)**: 마이그레이션 `supabase/migrations/20261206120000_storage_usage.sql` 원격 적용 → `verify:rls`(워커 끄고 1분 뒤, 22번 추가) → 워커 재시작(htdemucs 상주) → push(배포). Stem 모델 가중치 라이선스는 Beta만, 유료 전 결론(`engine/MODELS.md`).
- **청음실 시작(2026-12-04):** 대표가 `listening/songs/<카테고리>/`에 시험곡 10~15곡을 넣기로 함. 다음 PC 세션 할 일: 곡이 들어왔으면 `catalog.md` 정리 → 반복 구간 복구 연구 착수 → 첫 라운드(`listening/rounds/`) 만들기. 최종 목표(악보·Gaudio 넘기)는 `roadmap.md`.
- **연구 지시(2026-12-04):** 반복 구간 반주로 합창 구간 채우기, 10일 기한. 지시서 `docs/company/research/2026-12-04-repetition-restore-brief.md`. 배경: 대표·기획실 판단으로 지금 엔진은 기술 차별점이 없음(복구량 미미, Gaudio와 청취 차이 없음). 범용 분리로 Gaudio를 넘는 건 비현실적, 합창 MR 특화가 유일한 후보. 12-06 착수: 1일째 결과 `docs/company/research/2026-12-06-repetition-restore.md`, 대표 청취 대기 `listening/rounds/2026-12-06-repetition-r1/task.md`(5분). 반복 재료가 거의 없고 리드 구간 재료는 보컬이 섞여 와서 접을 가능성이 큼.
- **가이드 페이지는 main 병합·배포 완료(PR #1).** 저장소 공개 상태 → 비공개 전환은 대표가 "나중에"로 보류.
- **가이드(글) 페이지 추가(2026-12-04, PR #1 병합됨)**: `/guides`·`/en/guides` 목록과 첫 글 「합창이 나오는 곡은 왜 MR이 텅 비어 들릴까」(한/영). 마케팅 결정 2(블로그 채널)를 "사이트 안 글 페이지"로 대표가 정함(네이버 블로그 대신, 해외 유입 겸). 글 추가 방법은 `web/src/lib/guide-list.ts` 맨 위 주석. sitemap·하단 링크 포함. 모바일 세션이라 로컬 빌드·vitest는 못 돌림(네트워크 막힘) → Vercel 미리보기 빌드로 확인.
- **2026-12-06 Minor(대표 요청)**: 모든 화면 오른쪽 위 로그인 링크(`AuthLink`, 비로그인·익명=로그인, 구글=내 작업, 브라우저에서 상태 읽음), 업로드 가이드(`UploadTips`, /app·/voice-cut, 접힘). 유튜브 링크 추출은 넣지 않기로 권고(약관·저작권·결제 심사 위험).
- **2026-12-06 반영 완료**: beta-mode를 main에 합침(afa4890), 마이그레이션 `20261204010000_job_analysis.sql` 원격 적용, `verify:rls` 모두 통과(21번 포함), 워커 재시작, push로 배포. 합친 뒤 엔진 105·웹 110·tsc·build 통과. 처리방침은 바꾸지 않음(법무 의견: 1단계 값은 "처리 기록" 범위, 사용자와 끊김).
- **2026-12-04 새벽 개발팀 작업(12-06 반영 완료)**:
  ① 품질 분석 1단계(계획 `docs/superpowers/plans/2026-12-04-quality-analytics-stage1.md`): 워커가 처리 중 파일 정보(코덱·차단 주파수·LUFS·피크·클리핑)와 품질 점수(남은 보컬·보컬 구간 꺼짐·복구량·A1 위반·합창 비율)를 계산해 **작업·사용자와 끊긴** `job_analysis` 표에 저장(job_id·user_id·파일 이름 없음, 날짜만, 값은 거칠게). 관리 화면 `/admin/quality`(입력 품질 × 합창). 5분 곡 약 +4초. **반영 순서**: 마이그레이션 `supabase/migrations/20261204010000_job_analysis.sql` 원격 적용 → `verify:rls` → 워커 재시작 → push(배포).
  ② 결제 준비 설계서 `docs/superpowers/specs/2026-12-04-payments-design.md` — 대표 결정 5건(상품 구성·가격, 결제사(추천 토스페이먼츠 직접), 결제는 로그인 계정만, Beta 종료 시점, 유효기간·환불).
  ③ 결과 화면 전체 볼륨 슬라이더, 결과 화면 콘솔 오류(`Date.now()` prerender) 정리.
  - 결정 필요(분석): 분석 행을 작업과 끊었기 때문에 피드백(좋아요/아쉬워요)과 짝지을 수 없다 → 설계서 4.5(자동 점수가 귀와 맞는지)는 지금 구조로는 못 한다. 필요하면 피드백을 남길 때 그 작업의 분석 점수 사본을 피드백 쪽에 붙이는 방식 등을 따로 정한다.
- **2026-12-04 새벽 배포(main 714a630)**: ① 곡을 고른 뒤 [MR 만들기 시작]을 눌러야 처리 ② 내 작업에서 대기·처리 중 작업 취소(크레딧 환불, 처리 중이면 워커가 단계 사이에서 멈춤, DB 마이그레이션 `20261203150000_cancel_job.sql` 적용) ③ 결과 화면 믹서: 보컬/MR 볼륨·S/M(보컬 = 원곡 − 복구 MR, `vocals_mp3`), 보컬 MP3 받기. 예전 작업은 보컬 파일이 없어 A/B만. 로컬에서 실제 곡(The Docks 4)으로 업로드→시작→처리→믹서 재생·솔로·뮤트·볼륨 확인. 워커는 새 코드로 재시작함.
- **법무 검토 대기 결정(급하지 않음)**: `docs/company/legal/2026-12-03-permanent-library-and-data.md` — 분석 2단계 공지 시점, 분석 기록과 사용자 ID 분리, 보관함 이름·용량, 해지 후 유예.
- **Beta 운영 중(2026-12-03, main 2fbf0cc)**: 로그인 없이 익명 사용, 크레딧 무제한(사용자당 동시 대기 3곡), 결과 화면 품질 피드백, 대표용 이용 현황 `/admin`(대표 계정만), Vercel Analytics(대시보드에서 켜야 함), 새 랜딩 문구. 계획서 `docs/superpowers/plans/2026-12-03-beta-mode.md`. 법무팀(`legal`) 신설.
- **모델 교체 완료(2026-12-03 아침)**: 대표 청취 판정으로 Kim Mel-Band RoFormer + UVR-MDX-NET-Inst_HQ_4(둘 다 MIT)로 교체, 워커 재시작, 화면 출처 표기 갱신. 약 5배 빠름. 55초경 잡음은 세 후보 공통 → 연구 과제(`docs/company/research/2026-12-03-phase1-listening-feedback.md`).
- **Beta 문서 3종 게시(2026-12-03)**: `/terms` `/privacy` `/copyright` + 모든 화면 하단 링크. 원문 `web/content/legal/`. 연락처 원문섭·xellos0304@gmail.com, Supabase 리전 도쿄(ap-northeast-1), 만 14세 미만 금지는 약관·처리방침에만, 전화·주소는 사업자등록 후.
- **검색 노출 기본 정비·마케팅팀 신설(2026-12-03)**: robots·sitemap·공유 미리보기·구조화 데이터·페이지별 제목/설명(키워드: 보컬제거 메인, 합창 MR 서브, `web/src/lib/site.ts`). 대표 할 일: 도메인(.com) 구입, 구글·네이버 등록, Vercel Analytics 켜기. 이름은 대표 고민 중.
- **이름 확정: Ladida Lab(2026-12-03)**. 사이트·문서 3종 교체 완료.
- **영어 페이지 추가(2026-12-03 밤)**: 공개 페이지 `/en/...`, 작업 화면은 쿠키 언어. 첫 언어는 고른 언어 → 접속 국가(KR=한국어, 그 밖=영어), 로봇은 이동 안 함. 문구 `web/src/lib/dict.ts`, 규칙 `web/src/lib/i18n.ts`, 영어 약관 `web/content/legal/en/`(한국어본 우선). 언어를 늘릴 때는 `LANGS`와 사전만 추가.
- **마케팅 2단계 보고**: `docs/company/marketing/2026-12-03-keywords-communities.md`. 대표 결정 6건 대기(네이버 검색광고 가입, 블로그 채널, 유입 집계 방법, GeekNews 게시, 1:1 연락, 유튜브 데모 저작권).
- **도메인 연결 완료(2026-12-03 저녁): https://ladidalab.com** (www → 308, 기존 ai-stem.vercel.app도 동작). 검색엔진 대표 주소·sitemap·문서 주소 교체. 구글 Search Console 등록·sitemap 제출 완료(페이지 7개 발견). 네이버 소유확인·sitemap 제출 완료. 노출까지 며칠~2주.
- **대표 결정 대기 없음.** Gaudio는 쓰지 않고 우리 모델을 발전시킨다(Gaudio는 비교 기준·연구 양분). 문서 연락처는 xellos0304@gmail.com, 만 14세 미만 금지는 약관·처리방침에만(화면에 크게 넣지 않음). 서울 리전 이전은 결제 전(todo).
- 이전 보고서: `docs/company/reports/2026-12-03-phase1-complete.md`
- 로드맵: `docs/company/roadmap.md` (12-10 무료 Beta → 결제 → 볼륨 밸런싱 → 악기 분리, 품질 연구 상시). 사업자등록 없음 → Beta 기간에 진행 권고.
- **4단계 완료(2026-12-03, main 43bde31): 작업 화면(드래그 업로드·진행 카드·대기 순서·처리 서버 쉬는 중 안내), 결과 화면(A/B 플레이어·파형·구간 표시·다운로드), 모델 출처 표기. 대표 확인 완료. 진행 중: 5단계 QA**(대표가 배포 URL에 낡은 침대 업로드 00:29). QA 자동 점검 통과(웹 43·빌드·린트, 엔진 82, 배포 응답, anon 차단). 낡은 침대 결과(job 0f8103af): 10분 39초, 합창 23·잔여 18, 샘플 수 원본과 동일(12,009,071), 스테레오 44.1k, WAV 16-bit, MP3 320k, 피크 -1.0dBFS → **형식 통과. 남은 것은 대표 청취 판정 하나.** 12-10 QA 전 엔진 코드 금지(감사). 미룬 Minor는 `todo.md` '4단계 리뷰 Minor'(결과 재생·다운로드, 드래그 업로드, 워커 꺼짐 표시, 모델 크레딧).
- 워커 실행: `engine/run_worker.bat` 더블클릭(또는 `engine/.venv/Scripts/python -m mrengine.worker.main`). 설정 `engine/.env`(git 제외), 로그 `engine/out/worker/worker.log`. 창을 닫으면 멈추고, 다시 켜면 끊긴 작업을 재처리한다.
- 테스트 곡 넣기: `engine/scripts/enqueue_test.py [파일]` (기본: 레미제라블 25주년 폴더에서 무작위, 테스트 계정 worker-test@example.com).
- 실측(RTX 3060): Proud Mary 3:18 → 7분 47초(분리 255초, 잔여 스캔 189초), 길을 가자 2:51 → 6분 30초, Stars #2 0:30 → 67초.
- 주의: service_role에는 jobs 표 직접 읽기 권한이 없다(워커는 RPC만 씀). 조회는 `npx.cmd supabase db query --remote --read-only`.
- 배포: https://ladidalab.com (이전 https://ai-stem.vercel.app, Vercel, GitHub main 자동 배포, Root `web`). 세션 시작 시 `git fetch`로 다른 PC 커밋부터 확인.
- 그 밖의 대기: ① GitHub 연결(`/web-setup`, 아침 알림용, 대표 '나중에') ② 스튜디오 2곡이 Gaudio보다 확실히 더 꽉 찬가
- **Phase 1 기간: 2026-11-26(main 병합) ~ 2026-12-10**

## Phase 1 진행 (2026-12-02)
- 1단계 디자인: 시안 v1 **승인**(2026-11-30). 4단계 구현은 이 시안대로.
- 2단계 웹 뼈대: 브랜치 `phase1-stage2-web`. 진행 기록(ledger) `.superpowers/sdd/2026-11-30-phase1-stage2-web-skeleton/progress.md`(git 제외).
  - Task 1 완료: `web/` Next.js 16.4 + React 19.3 + Tailwind 4.3 + Vitest 5, 디자인 토큰, `checkAudioFile`/`buildInputPath`.
  - Task 2 완료(2026-12-02): `supabase/migrations/20261130124830_init_schema.sql`(profiles·credit_ledger·jobs, 가입 2크레딧 트리거, `create_job` RPC, RLS 읽기만, 버킷 uploads/results), `web/scripts/verify-rls.mjs`. 원격 프로젝트 AI_Stem에 `db push --remote` 적용, `npm run verify:rls` 22개 모두 통과. Windows PowerShell에서는 `npx.cmd`/`npm.cmd`, db 명령은 저장소 루트에서 `--remote`.
  - Task 3 완료(2026-12-02): Google 로그인(`/login`, `/auth/callback`, `src/proxy.ts`), `/app` 크레딧 표시. 대표가 localhost에서 실제 로그인, 크레딧 2 확인.
  - Task 4 완료(2026-12-02): 업로드 폼·작업 목록(`startJob`). 대표가 localhost에서 mp3 업로드 → '대기' 1행, 크레딧 1 확인.
  - 11-29 재포지셔닝(다른 PC에서 main에 push, 3박스 랜딩 /voice-cut·/stem·/balance)과 합침(69331e7). /voice-cut 업로드 → /app.
  - Task 5 완료(2026-12-02): https://ai-stem.vercel.app 에서 대표가 로그인·업로드·크레딧 차감 확인. Supabase Site URL을 배포 주소로 변경.
  - 단위 테스트 14/14, `npm run build` 통과. Docker 없음 → 로컬 Supabase 안 씀.

## Phase 0 기록
- 브랜치: `phase0-engine`
- 단계: **Phase 0 종료(2026-11-26), 0단계(운영 체계) 완료, Phase 1 시작(2026-11-26 main 병합, 기한 2026-12-10).** 라이브 끊김은 연구 과제로 이관 (아래 '라이브 끊김'). 이전: Task 9 Step 4 청취 판정 완료(2026-11-26 새 #13 만족) (아래 'Task 9 결과'). Task 8 완료 (`pipeline.py`: `run_pipeline`/`separate_all`/`PipelineConfig`, `stems` 인자로 분리 결과 재사용, `report.json`; `cli.py`; 스모크: 14번 곡 274초 스테레오, 총 658초(분리 360, 잔여 스캔 270, 나머지 약 28), GPU 최대 4355MiB(기준 1117 포함), 구간 53개/합창 29개, 합창 구간 평균 복구량 0.000~0.014로 작음, 잔여 구간 14개), Task 7 완료 (`residual.py`: `scan_and_reduce`가 MR을 재분리해 0.5초 창 RMS가 MR RMS 대비 -30dB를 넘는 구간만 `mr - 0.8*보컬`로 감쇄(0.1초 페이드), `ResidualSpan` 반환), Task 6 완료 (`loudness.py`: `restore_section_loudness` 앞뒤 3초 기준 비율로 choir 구간 게인(0~6dB, 0.2초 램프), `finalize` 피크 -1dBFS 정규화), Task 5 완료 (`restore.py`: `restore_choir`, choir 구간만 믹스-보컬 나머지로 복구, 경계 0.1초 램프, 칸별 |I'|<=|M| 클램프(`restore_choir_bins`), 채널별 처리로 메모리 절감), Task 4 완료 (구간 검출 `sections.py`: `detect_vocal_sections`, `frames_mask`; 합창 판정은 절대 폭 3kHz OR 하위 20% 백분위 기준 1.5배 OR 평탄도) — Task 3까지: STFT/앙상블(Task 2)에 이어 분리 백엔드(`separate.py`: `AudioSeparatorBackend`, `normalize_stems`, `DEFAULT_MODELS` 2개, `MODEL_DIR`)와 `engine/MODELS.md`(라이선스 일부 unknown, 상업 출시 전 확인)

## 다음 할 일
1. (완료) Task 1, 2, 3
2. (완료) Task 4
3. (완료) Task 5
4. (완료) Task 6
5. (완료) Task 7
6. (완료) Task 8
7. Task 9: Step 1~3, 5 완료. Step 4 1차 청취 판정 완료(2026-11-25, 아래 '1차 청취 판정'). 분리 모델 교체 실험 완료(아래 '모델 교체 실험'): **후보 모델로는 라이브 끊김이 해결되지 않음.** 남은 것:
   - (a) (완료, 2026-11-26) 새 #13 청취: **만족**. 원하면 유봉의 `model_trial/*.mp3` 모델별 비교 청취
   - (b) 라이브 대응 방향 결정 → Step 6. 선택지: ① 끊김 보정 단계 추가(아래 제안), ② 라이브는 범위 밖, ③ 다른 모델 더 찾기

## 라이브 끊김: 보정 시험 결과와 결정 (2026-11-26)
- 사용자 결정: 보컬 누출 최소화가 1번 목표. A1을 완화해 '짧은 끊김은 앞뒤 MR을 이어 붙여 메움(원곡 크기 상한)'을 시험.
- 스파이크(세션 임시 폴더, 커밋 안 함): 앙상블 직후 보정 시 끊김 수 유봉 47→20, 낡은 침대 9→6, #13 10→4 (Gaudio 25/9/4). 기준 칸은 꺼짐 경사면 밖에서 찾아야 했고(바로 옆 칸 기준이면 47→38), 최종 결과에 사후 적용하면 47→33.
- **청취 판정: 해결되지 않음.** 숫자 지표는 좋아졌지만 귀로는 문제가 남는다 → 지표(0.1초 RMS 끊김 수)가 실제 문제를 다 잡지 못한다는 뜻.
- 결정: 라이브 끊김은 엔진에 넣지 않고 **지속 모니터링·연구 과제**로 넘긴다. Phase 0은 여기서 종료하고 웹툴(MVP)로 간다.
- 청취 파일: `engine/out/phase0/14. 소리도둑 유봉 AR/dip_spike/`.

## 1차 청취 판정 (2026-11-25)
- 낡은 침대를 타고: **만족**.
- 소리도둑 유봉(라이브 실황 음원): **불만족**. baseline이 많이 깨지고, restored는 커졌지만 중간중간 뮤트처럼 들리는 곳이 많음.
  - 원인 조사: 분리 모델이 원인. 0.1초 짧은 끊김(주변 2초보다 12dB 이상 꺼짐, 원곡은 3dB 이내) 수: Gaudio 25, RoFormer 72, htdemucs 40, avg(baseline) 53, restored 46. 잔여 스캔 구간과 겹치지 않음. 낡은 침대는 모두 8~10개로 Gaudio(9)와 같음.
  - 전체 -7.1dB는 `finalize_pair` 피크 처리(restored +6dB 구간 때문)로 곡 전체 균일 → 뮤트 원인 아님.
  - 앙상블 바꾸기: max_mag 끊김 38(Gaudio 25보다 많음), 보컬 큰 창에서 MR +1.8dB(누출 증가) → 근본 해결 아님.
  - 조사 스크립트는 세션 임시 폴더에만 있음 (dips2.py/ens_test.py의 지표: 0.1초 RMS, 21창 중앙값 대비 -12dB, 원곡 지역 변화 > -3dB).
- Do You Hear the People Sing: 이전 AR은 차이 구분 불가 → 사용자가 AR을 교체함. 이전 원곡·출력·Gaudio 사본 삭제. 새 AR(01:53 스테레오, 합창 13개/71초, 총 406초 처리) 청취 대기, Gaudio 결과 아직 없음.
- 새 #13은 Gaudio 결과까지 넣어 청취표를 다시 만들었다(대표 구간 restored-baseline +1.6/+2.0/+2.6dB). 2026-11-26 청취: **만족**.

## 모델 교체 실험 (2026-11-25, `engine/scripts/model_trial.py`)
- 결과표 `engine/out/phase0/model_trial.md`, 모델별 청취 파일 `engine/out/phase0/<곡>/model_trial/<모델>.mp3`. 후보 분리 결과는 `stems_cache/`에 저장되어 재사용된다.
- 후보: Mel-Band RoFormer Inst V2(unwa), InstVoc Duality V2(unwa), MDX23C InstVoc HQ. 기존 BS-RoFormer 1297, htdemucs_ft와 Gaudio를 같은 지표로 비교.
- 끊김 수(적을수록 좋음): 유봉 RoFormer 72 / htdemucs 40 / Inst V2 68 / Duality V2 69 / MDX23C 59 / **Gaudio 25**. 낡은 침대는 모두 8~10(Gaudio 9). 새 #13은 6~9(Gaudio 4).
- 결론: 공개 후보 모델 중 라이브 음원 끊김을 Gaudio 수준으로 줄이는 것은 없다. htdemucs가 여전히 가장 적다(40). MDX23C가 RoFormer 계열보다 조금 낫다(59).
- 관찰: Gaudio는 유봉에서 오히려 더 얇다(두께 -10.3dB, 우리 모델 -6.9~-8.5dB). 즉 Gaudio는 반주를 더 남기는 게 아니라 **시간 방향으로 매끄럽게** 뺀다. 끊김은 '반주를 덜 뺐느냐'가 아니라 '갑자기 꺼지느냐'의 문제다.
- 누출 지표(htdemucs로 재분리한 보컬/MR)는 판정 모델 자기 편향이 크다(htdemucs 자신 -64/-53dB인데 유봉에선 -27dB). 참고용으로만 쓴다.
- 제안 ①(설계 변경이라 사용자 결정 필요): 끊김 보정 단계. 0.1초 단위로 MR이 주변보다 갑자기 꺼지는 곳을 찾아, 그 칸만 다른 모델 결과(앙상블의 max 쪽)나 원곡-보컬 재료로 메운다. A1(원곡 크기 이하)은 지킬 수 있지만 보컬이 같이 들어올 위험(A2)이 있어 청취 확인이 필요하다.
- Gaudio 파일은 `Test AR/gaudio/<원곡 이름> (Gaudio).mp3`로 둔다. `Test AR/` 바로 아래에 두면 배치가 곡으로 처리해 분리를 돌린다. 원본 다운로드는 `Test AR/gaudio/_orig/`.

전체 목록은 `todo.md`, 계획은 `docs/superpowers/plans/2026-11-24-phase0-mr-engine.md`.

## Task 9 결과 (2026-11-24)

### 왜 복구량이 작은가 (진단, `engine/scripts/phase0_diagnose.py`)
- 쉽게 말해: **지금 모델 조합에서는 '빈 곳 채우기'가 채울 재료를 거의 갖고 있지 않다.**
- BS-RoFormer의 반주 출력은 3곡 중 2곡(#13, 낡은 침대)에서 사실상 `원곡 - 보컬`이다 (원곡-보컬-반주 잔차가 반주 대비 -70.8 / -70.5dB). 유봉은 -12.4dB로 그 정도는 아니지만, 합창 구간 |R| 대비 반주 차이는 중앙값 -0.78dB로 역시 작다. htdemucs_ft는 -12 ~ -20dB.
- 복구 재료 R = 원곡 - 보컬 추정치이므로 |R| ≈ |반주|. 합창 구간에서 반주가 |R|보다 작은 정도는 중앙값 -0.05 ~ -0.8dB뿐이다.
- 목표치 target = min(ref·|원곡|, |R|)에서 |R|이 묶는 칸이 53~79% (곡별 가중 평균). ref·|원곡|은 원곡에 합창 자체가 들어 있어 클 수밖에 없고, |R| 상한이 합창 누출(A2)을 막는 역할이라 풀 수 없다.
- strength=1.0에서도 합창 구간 반주 에너지 증가(구간 중앙값): 곡별 0.18 / 0.01 / 0.44 dB (avg). 보컬을 min_mag로 잡으면 0.44 / 0.22 / 0.85 dB. 예외: #13의 01:23(2.7초, 거의 무반주)에서 16.5dB — 모델이 반주를 거의 0으로 만든 곳을 R로 채우는 경우라 합창 누출 위험 지점.
- 결론: 파라미터(strength, ref 통계, 앙상블)로는 의미 있는 채움을 만들 수 없다. 알고리즘은 바꾸지 않았다. baseline과 restored의 들리는 차이는 대부분 Task 6 음량 보정(0~6dB)과 잔여 보컬 제거에서 온다. 합창 구간 반주가 정말 '구멍'인지(모델이 반주를 보컬 쪽으로 가져갔는지)는 원곡에 합창이 섞여 있어 수치만으로는 판별할 수 없다 → 청취로 판정.
- 더 채우려면 보컬 추정치 V 쪽에서 재료를 가져와야 하는데(합창이 같이 들어옴, A2), 이것은 설계 변경이라 사용자와 방향을 정할 일이다.

### 바꾼 것
- `PipelineConfig.residual`(기본 True): False면 잔여 스캔 생략 (탐색 조합용).
- `pipeline.finalize_pair`: baseline과 restored를 같은 배율로 피크 처리. 따로 정규화하면 음량 보정으로 피크가 커진 restored가 통째로 최대 6dB 작아져 같은 시각 A/B 비교가 불공정했다 (1차 실행에서 3번 곡 restored-baseline -5.6/-6.0dB 관측).
- 구간 검출 상수 (실제 곡에서 1초짜리 choir/lead 조각이 번갈아 나오고, 큰 합창+관현악에서 보컬 활성이 끊기던 문제): V_RATIO_THRESHOLD 0.25→0.12, MEDIAN_FILTER_S 0.5→1.5, 새 CHOIR_MEDIAN_FILTER_S 4.0(choir/lead 판정 평활), CHOIR_WIDTH_RATIO 1.5→1.4. 2초보다 짧은 합창 덩어리는 이제 lead로 묶인다.
- 구간 수 (전체/합창/합창 초): #13 26/14/20초 → 38/16/83초, 낡은 침대 52/29/50초 → 48/22/129초, 유봉 68/53/110초 → 24/13/221초.
- 한계: 프레임 대역 폭 특징이 실제 곡에서 합창과 독창을 잘 가르지 못한다 (#13 독창·합창 폭이 모두 600~800Hz). #13 후반(02:22~03:15) 합창은 일부만 choir. 유봉은 거의 전곡이 choir. 정답 없이 조정했으므로 청취표의 '실제로 합창인가' 칸으로 확인받는다.

### 곡별 처리 시간 (RTX 3060, 분리 캐시 생성 + 8조합 탐색 + 최종 1조합)
| 곡 | 길이 | 분리(2모델) | 탐색 8조합(잔여 스캔 없음) | 최종(잔여 스캔 포함) | 합계 |
|---|---|---|---|---|---|
| #13 Do You Hear the People Sing (모노) | 3:20 | 259초 | 66~69초 | 212~220초(잔여 194) | 약 9.5분 |
| 14. 낡은 침대를 타고 | 4:34 | 354초 | 168초 | 295초(잔여 265) | 약 13.6분 |
| 14. 소리도둑 유봉 AR | 4:29 | 348초 | 171초 | 290초(잔여 259) | 약 13.5분 |
- GPU 최대 4428MiB(기준 약 900~1100 포함). 모노 곡도 문제없이 분리됨. 한 곡 실서비스 기준(분리+최종) 약 8~11분, 잔여 스캔이 절반 가까이 차지.
- 2차 실행(`finalize_pair` 반영)은 #13까지 끝나고 시스템 메모리 부족으로 중단됨 → 2·3번 곡은 위 '다음 할 일' 명령으로 재생성 필요. 1차 실행 숫자는 `out/phase0/<곡>/summary_run1.json`.

### 추천 조합
- 세 곡 모두 `s1.0_avg` (잔여 스캔 포함 최종본은 `out/phase0/<곡>/final_s1.0_avg/`). 스펙트럼 복구가 작아서 strength는 최대로 두고, 반주가 가장 두꺼운 avg를 기본으로 했다. min_mag는 복구 여지가 약 2배지만 반주 자체가 얇아질 수 있어 비교용.
- 청취표: `engine/out/phase0/listening_sheet.md` (재생성 후 사용).

## 최종 리뷰 반영 (2026-11-24)
- 전체 브랜치 최종 리뷰 결과: 중요 2건 수정. (1) audio-separator(MDXC)가 입력 피크를 1로 줄이고 되돌리지 않아, 피크가 1을 넘는 음량 보정 MR의 잔여 스캔이 어긋남 -> `AudioSeparatorBackend.separate`가 입력을 피크 0.9 이하로 낮추고 나온 스템에 같은 배율을 곱함. (2) 음량 보정은 원곡 음량 흐름을 따르므로 원곡보다 반주가 커질 수 있음 -> 청취표 문구 정정, report.json에 `final_gain_db`와 `constants` 추가. 코드 동작은 스펙 §5[5]대로 유지.
- 청취 파일 재생성 완료 (곡별로 따로 실행해 메모리 부족 회피: #13 346초, 낡은 침대 505초, 유봉 881초(분리 361 포함)). 청취표 대표 구간 restored-baseline: #13 +0.2/+2.3/+3.4dB, 낡은 침대 +2.4/+2.3/+1.6dB, 유봉 -0.0/-0.5/+6.0dB. 스펙트럼 복구량은 여전히 0.3~2.1%.
- Phase 1 워커 준비 수치 (RTX 3060): 곡당 RAM 2~3GB, 곡당 8~11분(분리+최종), 잔여 스캔이 약 45%. 진입 조건은 todo.md 참고.
