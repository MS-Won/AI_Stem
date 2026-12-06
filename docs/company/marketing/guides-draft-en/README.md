# 영어 가이드 초안 5편 (2026-12-06, 마케팅팀) — 아직 사이트에 올리지 않음

본문 파일은 `web/content/guides/en/<slug>.md` 형식 그대로(머리말 없음, `##` 소제목, 내부 링크 `/en/...`).
게시하려면 `web/src/lib/guide-list.ts` 맨 위 주석 절차(파일 4개)를 따른다. **사이트 규칙상 한국어판이 함께 있어야 테스트가 통과한다(이번엔 영어판만 씀).**

## 게시 전 확인
- 5번(`instrumental-version-copyright`)은 **법무 검토 필수**. 맨 위 검토 상자는 게시 전에 지운다. → 2026-12-06 법무 검토 완료, 상자 지움(아래 참고).
- 1~4번 글은 서로, 그리고 5번 글로 링크한다(`/en/guides/instrumental-version-copyright`). 5번이 늦게 올라가면 그 링크를 잠시 빼거나 함께 올린다.
- 엔진 설명은 "복구 단계를 넣었다 / 원곡 믹스에 있던 소리만 쓴다 / 결과는 곡에 따라 다르다"까지만 썼다. 비교 주장·경쟁사 이름 없음. 유튜브 추출은 권하지 않음.
- 출판사·면허 기관 이름은 넣지 않았다(사실 확인 부담과 광고처럼 보이는 것 피함).

## guide-list.ts에 넣을 `en` 값 (게시 순서 1→5, 날짜는 게시일로)

| # | slug | title | description | 노리는 검색어(구글 자동완성 미국, 2026-12-06, 월간 검색 수 확인 못 함) |
|---|---|---|---|---|
| 1 | `choir-backing-track-from-recording` | How to Make a Choir Backing Track From a Recording | No accompaniment track for your choir piece? Check for an official one first, then learn how to make a rehearsal backing track from a recording and keep the choir sections from sounding thin. | choir backing tracks, choir accompaniment tracks |
| 2 | `backing-track-from-existing-song` | How to Make a Backing Track From an Existing Song | Make an instrumental version of a song yourself: choosing the right file, removing vocals with AI, checking the result, changing the key and exporting in the right format. | how to make a backing track from an existing song, make an instrumental version of a song |
| 3 | `musical-theatre-backing-tracks` | Musical Theatre Backing Tracks: What to Do When You Can't Find One | Audition or exam coming up and no backing track? Check what is required, find an official track, record a pianist, or make a practice track from a cast recording. | musical theatre backing tracks, musical theatre accompaniment tracks |
| 4 | `worship-backing-tracks` | Worship Backing Tracks for Songs That Don't Have One | Official tracks and multitracks first, church licences second, and when nothing exists, how to make a rehearsal track for your worship team from a studio recording. | worship backing tracks |
| 5 | `instrumental-version-copyright` | Is an Instrumental Version of a Song Copyrighted? A Plain-English Guide | Removing the vocals doesn't make a song free to use. A plain-English look at composition and recording rights, practice vs. public use, and common myths. Not legal advice. | is an instrumental version of a song copyrighted |

## 법무 검토 2026-12-06: 고친 곳 요약

법률 자문이 아니라 쟁점 정리다. 원칙: "합법이다/괜찮다"처럼 우리가 보증하는 문장을 없애고, 나라별 차이를 한 나라 기준으로 뭉뚱그린 곳을 풀고, 약관(권리 있는 음원만 업로드, 업로드 24시간 뒤 삭제, 결과 품질·처리 시간 보장 안 함)과 맞췄다.

**5번 `instrumental-version-copyright` (주 검토)**
- "Yes. 반주판은 언제나 원곡 저작권 대상" → "대부분 그렇다. 원곡·음원이 아직 보호 중이면"(보호기간 끝난 곡·음원 예외). 맺음말 "legally speaking 원곡 그 자체"도 "대개 원곡 권리가 그대로 걸린다"로.
- 음원 권리: 미국은 음반 자체의 저작권, 한국 등은 음반제작자·실연자의 저작인접권이라는 차이를 한 단락 추가. 실연자 권리도 언급.
- 사용별 표: (1) 집에서 연습 — 한국은 비영리·개인/가정 범위 사적복제 예외(저작권법 제30조)가 있고, 미국은 일반적 사적이용 예외 없이 공정이용 개별 판단이라는 차이를 명시. (2) 선생님·합창 연습 — "연습과 비슷하게 취급" 삭제, 사적복제가 개인·가정 범위에 그치는 나라에서는 단체 연습이 밖일 수 있다고. (3) 공개 공연 — "보통 허락 필요" 일반화를 고침: 비영리 공연(한국 제29조), 예배 중 공연(미국 17 U.S.C. §110(3)) 같은 좁은 예외가 있으나 곡 공연에 관한 것이고 트랙 복제는 별개. (4) 판매 "Requires" → "Normally requires".
- 오해 목록: 공정이용 — 한국도 2011년 일반 공정이용 조항을 넣었다(현행 제35조의5), 어느 나라든 포괄 허락이 아님. 옛 노래 — 새 녹음뿐 아니라 새 편곡도 보호될 수 있고 보호기간은 나라·종류마다 다름.
- 우리 서비스 단락: "업로드 권리" 예시를 약관 제8조(직접 만든 음원, 허락받은 음원)에 맞춤, 결과 사용 권리는 사용자 책임(약관 제8조 2항), 서비스 이용이 원곡 권리를 주지 않음(같은 조), "24시간 뒤" → "업로드 24시간 뒤"(약관 제10조), 약관 링크 `/en/terms` 추가. 머리말에 "특정 사용이 허용되는지 우리는 판단할 수 없다" 추가.

**1~4번 공통**
- "구입한 음원이면 써도 된다"는 인상을 주던 문장(1 "A recording you bought... is a good start", 2 "such as a track you bought", 3 "a cast recording you own", 4 "a recording your church owns")을 "복사본을 가졌다고 모든 권리가 생기지 않는다, 사는 곳의 규칙을 확인"으로. 5번 글의 "샀다고 마음대로 못 쓴다"와 서로 어긋나던 부분이고, 약관 제8조 예시(직접 만든 것·허락받은 것)와도 맞춘 것.
- "연습용으로는 괜찮다(fine... in most situations)"류 보증 문장 삭제 → "연습용으로만 두는 게 낫고, 그것도 나라마다 다르다". 각 글 저작권 단락 끝에 "일반 정보이며 법률 자문 아님" 한 줄.
- 비교 주장 소지: "many tools remove part of the accompaniment"(1), "Many vocal removers take part of the orchestra away"(3) → "분리 과정에서 반주가 함께 빠질 수 있다"로 다른 도구 품질 평가를 빼고 현상만 서술.

**개별**
- 2번: "most songs... in a few minutes" → "many songs... often in a few minutes", 처리 시간 "보통 몇 분, 대기열이 붐비면 더 걸림"(약관 제6조 4항·제7조: 처리 시간 보장 안 함), "결과는 곡마다 다름" 추가, "24시간 뒤" → "업로드 24시간 뒤".
- 3번: 셀프테이프를 "심사위원에게만 보내면 괜찮다"로 읽히던 문장 수정, 공식 트랙도 약관이 셀프테이프·공연을 허용하는지 확인하라는 한 줄.
- 4번: "공식 트랙은 원본 세션으로 만든다" 단정 → "흔히"; 예배 중 공연 예외가 일부 나라에 있지만 좁고 녹음 복제는 별개라는 문장 추가; 체크리스트 5번을 "허락 없이 예배·중계·게시에 쓰지 말 것"으로.

**근거(1차 출처)**
- 17 U.S.C. §106(배타적 권리, 2차적저작물·복제), §107(공정이용), §110(3)(예배 중 공연 예외), §114(a)(음반 저작권은 일반 공연권 없음, 디지털 송신만 §106(6)): https://www.law.cornell.edu/uscode/text/17/106 , https://www.law.cornell.edu/uscode/text/17/110 , https://www.law.cornell.edu/uscode/text/17/114
- 한국 저작권법 제29조(비영리 공연)·제30조("공표된 저작물을 영리를 목적으로 하지 아니하고 개인적으로 이용하거나 가정 및 이에 준하는 한정된 범위 안에서 이용하는 경우에는 그 이용자는 이를 복제할 수 있다")·제78조(음반제작자 복제권) 원문은 WIPO Lex 수록본(2009년 개정판)으로 확인: https://www.wipo.int/wipolex/zh/text/497876 . 현행 조문은 국가법령정보센터 https://www.law.go.kr/법령/저작권법 (자동 열람이 안 돼 현행 문구 직접 대조는 **확인 못 함**).
- 공정이용 일반조항 제35조의5(2011년 도입, 이후 조번호 변경): 한국저작권위원회 상담 사례 https://www.copyright.or.kr/business/counsel/auto-advice-service/practice/detail.do?counselSeq=3578 (검색 결과 요약으로 확인, 원문 직접 열람은 확인 못 함).
- 우리 약관·저작권 안내: `web/content/legal/en/terms.md`(제6·7·8·9·10조), `web/content/legal/en/copyright.md`.

**변호사 확인이 필요한 지점(게시를 막지는 않음)**
- 한국 사용자가 산 음원을 제3자 서버(우리 서비스)에 올려 반주를 만드는 것이 제30조 사적복제에 드는지(복제 주체 문제). 글은 "사는 곳의 규칙 확인"으로만 써 두었다.
- 미국에서 연습용 반주 만들기가 공정이용에 드는지는 판례로 정해진 바 확인 못 함. 글에서 단정하지 않았다.
