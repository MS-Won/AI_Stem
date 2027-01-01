# 2027-01-01 주간 마케팅 보고

작성: 마케팅 주간 보고 세션(쓰기 없음, 읽기 전용 집계).

## 요약 (3줄 이내)
1. 이번 주 새 글 3편(한/영) 게시 완료 — 찬양곡 피아노 악보, 음원→피아노 악보, 음원→드럼 악보.
2. 방문자·서치콘솔 수치는 **여전히 없음**: DB 키·서치콘솔 권한이 아직 없어 진단기가 건너뜀. 지어낸 숫자 없음.
3. **진단기가 12-29 이후 한 번도 더 안 돌았다**(daily.md에 12-29 기록 3줄뿐, 12-30~01-01 기록 없음) — 대표 PC 작업 스케줄러 미등록으로 추정.

## 수치 (방문자·노출 추이)
- **서치콘솔: 없음.** `docs/company/marketing/metrics/2026-12-29.json` 기준 여전히 403("User does not have sufficient permission for site 'sc-domain:ladidalab.com'") — API 키는 만들었으나 서치콘솔 '사용자 추가'에서 서비스 계정 이메일이 안 잡히는 문제(12-30 보고서)가 아직 안 풀린 듯. 추이를 낼 수치 자체가 없다.
- **방문자: 없음.** 같은 파일 기준 `SUPABASE_SERVICE_ROLE_KEY 없음`으로 건너뜀. `daily.md`에 같은 사유로 건너뛴 기록만 12-29일자로 3줄 있고, 그 이후 진단 기록이 없다.
- **사이트 상태만 확인됨(12-29):** 페이지 45개, 오류 0.
- 참고용 과거 수치(12-30 보고서, 이번 주 신규 아님): 구글 노출 12-19 41 → 12-22~25 0 → 12-26 1 → 12-27 4 → 12-28 5. 28일 누적 클릭 10·노출 794·평균 11.9위.

## 이번 주 올린 글
| slug | 언어 | 게시일 | 설명 |
|---|---|---|---|
| `worship-song-piano-sheet-music` | ko/en | 2027-01-01 | 공식 악보 없는 새 찬양곡(CCM)을 음원에서 AI로 피아노 악보 뽑는 법 — 교회/합창+악보 교집합 전용 글 |
| `piano-sheet-music-from-audio` | ko/en | 2026-12-27 | 음원에서 AI로 피아노 악보(코드 기호 포함) 뽑는 법 |
| `drum-sheet-music-from-song` | ko/en | 2026-12-27 | 음원에서 드럼 악보 따는 법 |

그 외 12-28에 얇은 페이지 3개(`/balance`·`/stem`·`/voice-cut`) noindex 처리, `/mr-copyright`·`/mr-copyright-qa`를 기존 글 `instrumental-version-copyright`로 합치고 301 리다이렉트(신규 글 아님, 검색 회복 조치).

## 다음 줌 (백로그 '대기' 상태)
**대기 항목 없음.** `content-backlog.md` 표의 유일한 실제 후보("찬양곡 피아노 악보 만들기")가 이번 주에 집필·완료로 바뀌면서 소진됐다. 서치콘솔 키가 아직 없어 진단기가 새 후보를 못 채우는 중이라, 다음 콘텐츠 세션(월)은 설계 문서 2번 경로(site.ts·guide-list.ts·landing-pages.ts 대조)로 직접 후보를 찾을 가능성이 높다.

## 대표 할 일
- **서치콘솔 API 키/권한이 아직 안 풀렸다.** 12-30 보고서 기준 "사용자 및 권한"에서 서비스 계정 이메일을 "이메일 찾을 수 없음"으로 못 넣는 상태 그대로로 보인다. 이게 풀려야 노출·클릭 수치와 자동 후보 탐색이 시작된다.
- **네이버 서치어드바이저 수집 요청 — 이번 주 새 주소 목록(6개):**
  - https://ladidalab.com/guides/worship-song-piano-sheet-music
  - https://ladidalab.com/en/guides/worship-song-piano-sheet-music
  - https://ladidalab.com/guides/piano-sheet-music-from-audio
  - https://ladidalab.com/en/guides/piano-sheet-music-from-audio
  - https://ladidalab.com/guides/drum-sheet-music-from-song
  - https://ladidalab.com/en/guides/drum-sheet-music-from-song
- **IndexNow 자동 알림이 오늘 글에 대해 또 실패했다**(클라우드 환경 네트워크 허용 목록에 `ladidalab.com`·`api.indexnow.org`가 없어 무인 실행 중 자동 거부). 대표 PC에서 `npm run indexnow` 한 번 돌리거나, 환경 설정에서 두 호스트를 승인해 줘야 한다.
- **진단기가 언제부터 안 돌았는지 확인 필요.** 12-29 이후 `daily.md`에 기록이 없다 — 대표 PC 작업 스케줄러 등록 여부를 확인해 달라(12-30 보고서에도 "작업 스케줄러 미등록"으로 남아 있던 항목).
