# 현재 상태 (짧게 유지: 끝난 일은 docs/company/archive/로)

지난 기록: `docs/company/archive/STATE-2026-12-14.md`, 끝난 할 일: `docs/company/archive/todo-done-2026-12-14.md`

**주간 마케팅 보고(01-01):** `docs/company/reports/2027-01-01-marketing-weekly.md` — 새 글 3편 게시, 서치콘솔·방문자 수치 여전히 없음, 진단기 12-29 이후 미가동 추정, 대표 할 일(네이버 수집 요청 주소·서치콘솔 권한·IndexNow) 있음.

## 지금 상태 (12-15)
- **01-01 콘텐츠 세션**: 백로그 대기 항목 집필·배포. `/guides/worship-song-piano-sheet-music`(한/영), 테스트·lint·tsc 통과 뒤 push 완료(9db3abf). **IndexNow는 못 돌림** — 클라우드 환경 네트워크 허용 목록이 비어 있어 `ladidalab.com`·`api.indexnow.org` 접근이 막힘, 무인 실행이라 환경 변경 승인을 받을 사람이 없어 요청이 자동 거부됨. 대표가 세션을 열어 허용해 주거나, 직접 환경 설정에서 두 호스트를 추가하거나, 대표 PC에서 `npm run indexnow`를 한 번 돌려야 함. 부수: `global-not-found.tsx`의 `<a>`를 `next/link`로 바꿔 기존 eslint 오류 해결(품질 관문 통과에 필요했음). 백로그·추적표 갱신 완료, 대기 항목 소진(다음 회차는 새 후보 탐색만).
- **12-31 구글 로그인 장애·복구**: 12-29 Google Cloud 'MS Audio' 프로젝트에서 사이트 로그인용 OAuth 클라이언트('MS Auddio', 484578867475-2gbc…)가 삭제돼 구글 로그인(/admin)이 모든 기기에서 deleted_client로 실패. 12-31 삭제 목록에서 복원(대표 승인), authorize 리디렉트가 구글 로그인 화면까지 가는 것 확인. **주의: ms-audio 프로젝트의 OAuth 클라이언트는 지우지 말 것(서비스 계정 작업 때 함께 지워진 것으로 추정).**
- **12-30 네이버 웨딩 유입(대표 결정)**: 파워링크 2주 시험(5만 원) + 네이버 블로그 개설. 설정값·블로그 1·2편 원고·이미지 준비 완료(`docs/company/marketing/naver/`), 대표 가입·게시 대기. 악보 종류 선택은 마이그레이션 원격 적용·워커 재시작·실제 작업까지 확인(b6ca76b).
- **12-30 장애·복구**: 12-29 b45bd48 배포 뒤 화면이 create_job에 p_score_kinds를 보냈지만 마이그레이션 20261227120000이 원격 미적용 → 보컬 제거·악기 분리·악보 작업 생성 전부 실패(PGRST202, 작업 0건). 9c61c85로 인자를 빼서 복구(DB 변경 없음). 마이그레이션은 예전 함수 drop·권한 보완(1f177af) 뒤 12-30 원격 적용(대표 승인), 화면이 악보 종류를 다시 보내고 워커도 재시작. 현 상태 종합 `docs/company/reports/2026-12-30-status.md`.
- **12-30 방향 수정(대표)**: 경쟁 분석(vocalremover.org·LALAL.AI) 결과 범용 분리는 싸우지 않고 **한국 축가·교회/합창·악보 + 곡당 결제 + 유입 우선**으로 간다. 인스타 광고 검토 중(소재 음악 저작권·예산·성공 기준은 대표 결정). 다음 작업은 `docs/company/marketing/2026-12-30-competitive-strategy.md` 3·4장 기준으로 고른다.
- **12-28 구글 노출 0 정밀 진단 → 1차 조치 배포**(`5522859`): 색인·크롤링·제재는 정상, 사이트 전체 순위 하락(외부 링크 0). 얇은 페이지 3개(/balance·/stem·/voice-cut) noindex, /mr-copyright를 가이드로 합치고 308, 국가 기반 언어 자동 이동 → 안내 띠. 기록 `docs/company/marketing/search/2026-12-28.md`.
- **12-28 마케팅 자동화 계획서 제출, 대표 승인 대기**: `docs/superpowers/specs/2026-12-28-marketing-automation-design.md` (매일 진단 → 주 2회 글 → 7·14·28일 재진단 → 금 보고).
- **12-26 Score 독립 진입·코드 표시 배포 완료**(대표 승인 → 마이그레이션 → 워커 재시작 → push, 실제 악보 작업 확인). **12-27 드럼 악보 1차 보고**: 우리 CRNN(CC BY 데이터로 직접 학습) 시험지 F1 0.899(분리 뒤), 실제 곡 5곡 악보·청취 화면 → 대표 청취 판정 대기(`docs/company/research/2026-12-26-drum-transcription.md`). 12-26 내용: 작업 종류 `score` 신설(`/score` → `/app?tool=score`, 제목 '피아노 악보 만들기'), 악보 종류 고르기(피아노만), 악보 작업은 드럼·베이스 트랙을 만들지 않음, Sound 작업은 악보를 안 만들고 Score 링크만, 피아노 악보 위 코드 기호.
- **/wedding 배포**(홈·올리기·조정·완성본·받기). 로컬 실제 흐름 확인: 올리기 → 보컬 제거 → 키 −2·페이드 → 완성본 4파일 받기 링크까지 정상. sitemap에 /wedding(한국어만). 워커 재시작(페이드 인 반영).
- 코드 `web/src/app/(ko)/wedding/`, 로직 `web/src/lib/wedding.ts`, 시안→코드 `python web/scripts/wedding-from-mockup.py`(홈 HTML·CSS 다시 만듦).
- **12-27 드럼 악보 대표 판정 "괜찮다"**: 늦게 들어오는 악기는 곡 처음부터 빈 마디를 여러 마디 쉼표로 표기(피아노 운영 코드·드럼 연구 코드 공통 `song_frame`), 악보 연주 길이 = 곡 길이. 
- **12-27 드럼 악보 운영 배포**(대표 "추가하자"): 악보 작업이 피아노와 드럼 악보를 함께 만든다(드럼 트랙은 내부 분리 뒤 채보하고 지움, 결과 키 `score_drums_*`, DB 변경 없음). 모델 `engine/models/score_drums_adt1.pt`(MODELS.md), 코드 `mrengine/score/drums.py`·`drum_notation.py`. 실제 작업 확인(널 위한 멜로디: 피아노 6쪽 + 드럼 2쪽, 앞 쉼표 11마디). 작업 화면 제목 '피아노·드럼 악보 만들기', 결과 화면 드럼 칸, /score 문구·크레딧.
- **12-27 악보 유입 글 2편**(대표 요청): `/guides/piano-sheet-music-from-audio`, `/guides/drum-sheet-music-from-song`(한/영, 도식, 글 끝 '지금 악보 만들기'), /score에서 링크. IndexNow 53개 알림, 구글 색인 요청 4개 완료.
- **12-27 구글 노출 급감 진단**: 노출 하루 50~110 → 12-22부터 0. 색인 빠짐·크롤링·직접 조치 문제 없음, 12-18 Google core update 완료 직후 순위 하락으로 판단. IndexNow 추가(네이버·Bing 즉시 알림). 회복은 외부 링크·브랜드 검색 쪽 → `docs/company/marketing/search/2026-12-27.md`
- 12-16 새벽 추가: 빠르기 ±10%(−10/−5/0/+5/+10, 음정 유지, 플레이어 바로 반영, 엔진 rubberband tempo), 조정 화면 키 미리 듣기(Lab의 request_key_change 재사용, 1분쯤), Pro 요청 양식(요청·예식 날짜를 적으면 곡 정보·설정이 채워진 메일이 열림. DB 저장은 마이그레이션 필요해 보류). 로컬 실제 흐름 확인: 키 −2·−5% → 완성본 4파일(_km2_tm5).
- 12-16: /wedding/admin(관리자만) — /wedding 일별 방문자·페이지뷰·완성본 수, Pro 요청 목록(처리 표시). Pro 요청은 DB(pro_requests, 답장 이메일 필수). 방문 경로 /wedding/make/<작업> → /wedding/make/id로 묶음. 테스트 요청 1건(id 1) 남김.
- 12-16: 워터마크 없앰(보컬 제거 툴로 쉽게 지워짐). 결제 전 듣는 소리는 전부 저음질 모노 64kbps(mr_preview·vocals_preview·mr_key_*_preview·완성본 preview), 받기는 고음질(WAV·320kbps). 화면에 둘 다 명시. 남은 구멍: 사용자가 저장소의 원본 경로(mr_restored)를 직접 서명하면 받을 수 있음 → 결제 오픈 때 저장소 정책으로 막기.
- 12-16 대표 결정: 결제는 1월까지 Beta 유지, 지금은 배포·마케팅. 실제 사이트 축가 흐름 점검 통과(올리기→저음질 미리듣기·파형→완성본·후원). 마케팅 1단계: 대표가 서치콘솔·서치어드바이저에 /wedding 색인 요청.
- 12-16: /wedding-mr 검색 페이지를 축가 화면 기능에 맞게 고침(한국어 시작 버튼 → /wedding/make, '자르기·페이드 없음' 문구 제거). 조정 화면 페이드 뜻 설명 추가. 축가 쇼츠는 보류: 디스크에 축가 원곡이 없고 지난 쇼츠 6개 유입 0.
- 12-16: /wedding/admin에 내부 방문(대표=admin 표시 브라우저·기획실=localhost) 따로 세기, 축가 작업 목록(곡·설정·완성본·Pro). 마이그레이션 20261216130000 원격 적용(대표 승인). 대표 색인 요청 완료(/wedding·/wedding-mr, /wedding/make는 noindex).
- 12-16: 축가 쇼츠 3편 공개(@LPBoi): 선물 키-2(ZeGZev6ft3M), 널 위한 멜로디 키-2(3xESVs_jm-c), 내일로 합창까지 완벽 제거(2pJIzH5ij2A). 웨딩 홈 디자인·막대 파형, 스크립트 engine/scripts/make_wedding_short.py, 영상은 축가쇼츠/(git 제외). 설명 링크 ladidalab.com/ywd → /wedding?utm_source=youtube&utm_campaign=wedding.
- 12-16: 받기 화면에 '친구에게 공유하기'(휴대폰 공유 창→카톡, utm_source=share)·'개발자에게 한 마디'(wedding_feedback, 마이그레이션 20261216140000 적용, /wedding/admin에서 보기). 축가 화면 단계를 한 화면씩(조정 → 만드는 중 → 받기, 받기에서 '다시 고치기' = ?edit=1). 실제 사이트에서 전체 흐름 확인. 웨딩 홈 첫 화면 제목 3줄·2줄, 사람 사진 오른쪽.
- 다음: 뽐뿌 웨딩포럼 글(대표), 12-19경 쇼츠 조회수·/wedding/admin 유입 점검, 1월 결제.

- 12-17 PH 결산: 추천 1, 댓글 0(대표 첫 댓글만), 일간 684위. 유입 producthunt 2명, 출시 뒤 작업 0건. 해외 유입 효과 거의 없음 → 한국 축가(뽐뿌·지식iN·쇼츠)에 집중.
- 12-19 축가 검색용 안내 글 3편 배포(/wedding/guide: key-down·where-to-get-mr·shorten-mr + 목록), 웨딩 홈 푸터·sitemap 연결. 구글 색인·네이버 수집 요청 완료(12-19·12-26). 지식iN 자동 스캔은 네이버 차단으로 불가. 축가 업로드 뒤 '올리는 중…' 멈춤 수정(af2e1f5).
- **12-19~20 Ladida Score(피아노) 연구** (`docs/company/research/2026-12-19-piano-transcription.md`, 검토 보고서 `docs/company/reports/2026-12-19-score-review.md`): 채보 모델 Transkun(MIT) 확정(대표: 훨씬 깔끔). 다른 악기 음 가려내기 학습 판정은 실제 곡에서 진짜 음을 잡아 접음(대표: Seasons 빨강 포함이 원곡과 비슷). **틀린 음의 주원인 = 우리 피아노 분리기**(비교 분리기면 틀린 음 18%→1.6%). 새 방식 D(분리 피아노+그 밖을 함께 채보해 합치기)로 시험지 틀린 음 18%→7%, 카레 일치 0.29→0.73. Beat This!(MIT)로 박 F 0.78→0.89. 대표 청취(12-20): 카레 B≈D 좋음, C(운영 불가 비교 분리기) 최고, 카레 4/4. 대기: C 사용 여부·pno2 재학습 승인. **연구 결과 파일(engine/out: 비교 화면·음원·시험지·연구용 가상환경)은 데스크톱 PC에만 있다** — 노트북에서는 GitHub의 문서·스크립트로만 이어 간다(구글드라이브 정리는 나중에, 대표 12-20). pno2 학습·실험 재실행은 데스크톱 GPU에서. 메인 카테고리 정리(Sound/Score/Wedding)는 아직.
- **12-23 Ladida Score 1차 배포(코드)**: Sound(악기 분리) 작업이 끝날 때 피아노 악보(AI 초안)를 자동으로 만든다(DB 변경 없음, output_paths의 score_* 키). 엔진 `engine/src/mrengine/score/`(Transkun + 합치기 D + librosa 박·4/4 + music21 + MuseScore 4로 PDF·PNG·MP3), 실제 곡 3개 전체 30~48초. 결과 화면 '피아노 악보 (AI 초안)' 칸, /score 소개(한·영), 메인 카드 줄을 Ladida Sound / Score / Wedding으로 묶음. 설계 `docs/superpowers/specs/2026-12-23-score-piano-mvp-design.md`. **12-23 워커 재시작(대표 요청) 뒤 실제 Sound 시험에서 악보 생성·업로드 확인.** 같은 날 악보 정리 개선: 조에 맞는 음 이름(단조 이끔음 B♯), 손 나누기(손 폭·이어짐 기준). 워커 가상환경에 music21·pretty_midi·moduleconf·mir_eval, transkun(--no-deps) 설치함(torch 그대로).
- **12-23 대표 결정**: C 운영 안 씀, **pno2 재학습 승인** → 진행 중(연구 기록 결과 5). 관리 화면 사용자통계·작업통계 한 화면으로 합침(배포됨).
- **12-24 피아노 분리기 pno2 운영 파일 교체**(대표 '다 허용, 끝까지'): 악보 기준·누출 검사 모두 pno1 이상. 카레가 안 나오는 진짜 원인 = 분리기가 '넓은 스테레오 = 피아노' 지름길을 배움(카레 피아노는 완전 모노). pno3(모노 피아노 학습)은 카레를 더 뽑지만 합창 누출 15dB ↑ → 접음. **워커 재시작 전까지는 pno1로 동작**(기획실 재시작은 권한에서 막힘, 대표 할 일). 청취 화면 `engine/out/research/score_piano/listen/index.html`. 학습은 Claude Code가 메모리 부족으로 백그라운드를 멈춰 별도 창에서 돌림(대표 허락).
## 확정된 웨딩 결정 (자세히는 decisions.md)
- 요금제: Basic 9,900(보컬 제거 MR·연습용 MR·자르기·간주·페이드, 재편집 1회·14일) / Advanced 14,900(키 조절 무제한·빠르기 ±10%·연습용 보컬 크기·재편집 무제한·30일·우선 처리) / Pro 19,900(최대 2곡·두 곡 이어 붙이기·맞춤 수작업). 편집 화면은 같고 받을 때 쓴 기능으로 요금제. 지금은 Beta 무료. Lab 키 조절도 결제 오픈 때 유료.
- 문구: 보컬을 제거하다·컨디션·식장 담당자·재생하다(틀다 금지).

## 대표 할 일·대기
12-15 r/choir 게시, 12-16 Product Hunt, 12-17 서치콘솔, 1월 사업자등록·토스 결제.
