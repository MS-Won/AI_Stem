# 구글·네이버 검색 색인·노출 전략 (2026-12-14, 마케팅팀)

> 대표 지시(12-14): "네이버/구글 색인 관련해서 마케팅팀은 전략을 짜도록."
> 이번 회차 수치 기록: `docs/company/marketing/search/2026-12-14.md` (직전 `search/2026-12-12.md`).
> 지키는 결정: 메인 메시지 '음원 복구를 통한 고퀄리티 Stem', 비교 문구 금지, 네이버 블로그 안 만듦(12-06), 지식iN은 링크 없이 이름만(12-06), 유튜브 추출 안 함, 쇼츠 영문판 안 만듦, 사업자등록 보류.
> 표기: **[확인]** = 이번에 직접 본 것(코드·서치콘솔 수치·자동완성), **[2차]** = 남의 글·검색 요약, **[추정]** = 마케팅팀 가정.

## 요약
1. **가장 싼 기회는 영어 저작권 가이드다.** 28일 노출 394 중 288이 이 글 하나이고 순위 7.7인데 클릭이 0이다. 제목·설명이 질문의 답("Usually, yes")을 보여 주지 않고, 첫 줄이 면책 문구라서 생긴 문제로 본다. 제목·설명·첫 문단을 고치고 /en/mr-copyright는 '상황별 Q&A'로 역할을 나눈다. 다만 이 검색어를 치는 사람은 대부분 영상용 무료 음악을 찾는 해외 크리에이터다. **클릭은 늘어도 사용자는 거의 늘지 않을 것**이라는 점을 미리 적어 둔다.
2. **사용자를 데려올 검색은 한국어다.** 지금 한국 노출은 42뿐이고, 클릭 8개가 모두 한국에서 났다. 4주 동안 노릴 말은 ① 'MR 저작권' 상황별(유튜브·축가·결혼식) ② 'MR 뜻·AR 뜻·AR MR 차이' ③ 'MR 키 조절·축가 MR 키 낮추기' 세 묶음이다. 네이버는 대표 캡처 6장을 받아 현황부터 잡는다.
3. **색인 미생성 12개와 외부 링크 0은 같은 문제다.** 새 도메인이라 신뢰 신호가 없다. 12-28까지 재검사 결과를 기다리면서 무료로 링크를 모은다. 이미 제출한 도구 모음 3곳의 게재 확인, PH·r/choir, 프로필 링크 3곳, GeekNews·디스콰이엇·Show HN 순서다. 개발팀은 /login·/app noindex 등 6건을 맡는다(9절).

---

## 0. 이 전략의 한계 (먼저 읽을 것)
- **데이터가 아주 작다.** 28일 클릭 8, 노출 394다. 검색어 표에 보이는 노출은 50뿐이고, 나머지 약 344는 구글이 숨긴 드문 검색어다. 순위·CTR은 하루 노출 몇 개로도 크게 흔들린다. 아래 판단은 모두 **방향을 잡는 가설**이고, 4주 뒤(01-11) 수치로 다시 검증한다.
- 서치콘솔 실적은 12-11까지다. 12-12 보강은 아직 수치에 반영되지 않았다.
- **네이버 수치는 0건이다.** 크롬 확장 안전 제한으로 접근하지 못했다. 그래서 네이버 판단은 캡처를 받은 뒤 다시 한다.
- 월간 검색 수는 확인 못 함. 검색 수요 근거는 구글 자동완성(12-14 직접 조회 [확인])과 서치콘솔 노출뿐이다. 네이버 키워드 도구는 쓰지 못했다.
- 미국 구글 결과 화면에 AI 개요나 강조 스니펫이 뜨는지 **확인 못 함**(이 도구로 미국 결과 화면을 볼 수 없다).

## 1. 현황 수치 (요점만, 전체 표는 기록 문서)
| 지표 | 값 | 읽는 법 |
|---|---|---|
| 28일 클릭·노출·CTR·순위 | 8 · 394 · 2% · 11.8 | 12-12 캡처(3개월 노출 약 210)보다 노출이 늘었다. 최근 며칠에 몰렸다 |
| 한국 | 클릭 8 · 노출 42 · CTR 19% | 클릭은 거의 이름 검색으로 추정(홈 클릭 5/노출 8) |
| 영어권(미·영·필·캐 등) | 클릭 0 · 노출 약 250 이상 | 대부분 저작권 가이드 |
| 영어 저작권 가이드 | 0 / 288, 순위 7.7 | 사이트 노출의 73% |
| /mr-meaning | 0 / 23, 순위 10.7 | 한국어 검색어 '노래 ar'(9.3), 'mr'(4.5) |
| 색인 | 색인 17 / 미색인 15 / 보고서에 아직 없는 주소 10 | 사이트맵 42 기준 |
| 외부 링크 | 0 | 서치콘솔 링크 보고서는 반영이 몇 주 늦다 [2차, 일반적으로 알려진 특성] |
| 실제 사용자 | 2주 신규 14명 중 작업 6, 구글 유입 4명(작업 3) | **검색이 이미 가장 큰 유입원이다**(작은 수지만) |

---

## 2. 가장 큰 기회 — 영어 저작권 가이드 (노출 288, 순위 7.7, 클릭 0)

### 2-1. 클릭 0의 원인 가설
기대치부터 본다. 6~10위의 평균 CTR은 약 4.4%~1.6%다(First Page Sage 조사, Semrush 정리 [2차]). 288 × 1.6~4.4%이면 **5~13클릭**을 기대할 수 있다. 0이 나올 확률은 기대 5클릭일 때 1% 안쪽이라 우연만으로 설명하기 어렵다. 다만 AI 개요가 뜨는 검색어는 클릭률이 크게 줄어든다(1위 기준 −58%, Ahrefs 2025-12 [2차]). 기대치가 절반이 되면 0이 나올 확률이 약 8%로 올라가서, 불운일 가능성도 남는다.

| # | 가설 | 근거 | 가능성 | 우리가 고칠 수 있나 |
|---|---|---|---|---|
| A | **검색 결과에서 답이 안 보인다.** 질문은 예/아니요인데, 설명이 "Removing the vocals doesn't make a song free to use"로 시작해 결론('대체로 있다')이 바로 안 보이고, 끝은 "Not legal advice"다 | `guide-list.ts` en.description [확인] | 높음 | **예. 0원** |
| B | **제목이 잘린다.** 실제 제목은 "Is an Instrumental Version of a Song Copyrighted? A Plain-English Guide \| Ladida Lab"(약 86자)다. 데스크톱에서 약 60자 뒤로 잘린다. 검색어의 핵심 말인 'instrumentals', 'copyright free'가 제목에 없다 | `page-meta.ts` guideMetadata가 " \| Ladida Lab"을 붙임 [확인] | 중간 | **예. 0원** |
| C | **구글이 답을 먼저 보여 준다.** 법률 예/아니요 질문은 AI 개요, 강조 스니펫, '다른 사람들이 함께 묻는 질문'이 위에 뜨기 쉽다. 7~8위면 모바일에서는 두세 번 내려야 보인다 | 일반 경향 [2차]. 실제 화면 **확인 못 함** | 중간~높음 | 일부. 첫 문단에 40~60단어짜리 직접 답을 두면 스니펫이나 AI 개요의 출처로 뽑힐 가능성이 생긴다 [추정] |
| D | **찾는 것이 다르다.** 'is instrumental music copyright free'를 치는 사람은 대개 영상 배경음악을 찾는 크리에이터다. 우리 결과 줄(보컬 제거 도구의 가이드)이 그 사람에게 쓸모 있어 보이지 않는다 | 검색어 문구 [확인], 의도는 [추정] | 높음 | 일부. '저작권 없는 반주는 어디서 구하나' 절을 더하면 그 의도에 답할 수 있다. **그래도 우리 도구의 사용자는 거의 아니다** |
| E | 평균 7.7은 여러 검색어의 평균이다. 3위에도, 20위에도 뜬 노출이 섞여 있다(예: 'are instrumentals copyrighted' 19.7) | 검색어 표 [확인] | — | 순위는 본문·링크로 올린다(3·4절) |

**결론:** A·B는 확실히 고칠 수 있고 비용이 0이다. C·D는 일부만 손쓸 수 있다. 그래서 **제목·설명·첫 문단을 고치고 '무료 반주' 절을 하나 더한다.** 효과는 4주 뒤 CTR로 본다. 목표는 0% → 2% 이상, 28일 5클릭 이상이다.

### 2-2. 수정안 — 영어 가이드 (개발팀에 그대로 넘김)
**① 제목** (`web/src/lib/guide-list.ts` → `instrumental-version-copyright` → `en.title`)
```
Are Instrumentals Copyrighted? Short Answer: Usually, Yes
```
- 57자. " | Ladida Lab"이 붙어 잘려도 앞 57자는 보인다. 'Are instrumentals copyrighted'(검색어 그대로)를 맨 앞에 두고, 결론을 제목에 넣었다.
- 예비안(4주 뒤 CTR이 1% 미만이면 바꿔 본다): `Can Instrumental Music Be Copyrighted? (Usually, Yes — Here's Why)`

**② 설명** (`en.description`)
```
Usually, yes. Removing the vocals doesn't make a song copyright-free: the composition and the original recording are still protected. Here's when practice is fine and when you need permission.
```
- 첫 두 단어가 답이다. 'copyright-free'를 넣어 'is instrumental music copyright free' 계열과 맞췄다. 면책 문구는 본문 첫 상자와 페이지 하단에 이미 있어 설명에서는 뺐다(법무팀이 설명에도 꼭 있어야 한다고 하면 끝에 ` Not legal advice.`를 붙인다).

**③ 본문 맨 위 '요약 상자' 교체** (`web/content/guides/en/instrumental-version-copyright.md` 1~5행)
지금은 첫 줄이 "This is general information, not legal advice"다. 답을 맨 위로 올린다.
```
> **Short answer: usually, yes.** An instrumental version made from a protected song and recording is still covered by copyright. Removing the vocals doesn't create a new, free work; it's a modified copy of the original.
>
> - Two layers of rights stay in place: the composition (melody, harmony, lyrics) and the sound recording.
> - Private practice is generally the lowest-risk use. Public, shared or paid use usually needs permission.
> - This is general information, not legal advice. Copyright law differs from country to country.
```
- 7행 도입 문단은 그대로 둔다. 9~11행 '## The short answer' 절은 위 상자와 겹치므로, 제목을 `## Why removing the vocals doesn't change this`로 바꾸고 본문은 그대로 둔다.

**④ 새 절 추가** — '## Two layers of rights…' 바로 앞에 넣는다. 가설 D의 의도에 답하는 절이다.
```
## Is instrumental music copyright-free?

Not by default. Music without lyrics is still a protected composition, and every recording has its own rights. Instrumental music is free to use only when:

- **Protection has expired (public domain).** For compositions this is typically decades after the composer's death, and an old piece can still sit inside a protected modern recording or arrangement.
- **The rights holder lets you use it under a licence,** such as a Creative Commons licence (check conditions like attribution or non-commercial use) or a royalty-free licence. "Royalty-free" usually means you pay once or not at all; it doesn't mean the music has no copyright.
- **A platform provides it for use on that platform,** such as a video platform's own audio library, within that platform's terms.

If you need background music for a video, those sources are the safe route. A vocal-removed version of a commercial song is not.
```

**⑤ 문맥 링크 2개 추가** (본문 안, 꼬리 링크 묶음이 아닌 문장 속)
- 'What to do if you want to use a track publicly' 절 끝에:
```
For situation-by-situation answers (weddings, church services, choir rehearsals, YouTube covers and livestreams), see our [backing track copyright Q&A](/en/mr-copyright).
```
- 같은 절의 'Use a live accompanist or record your own.' 항목 뒤에:
```
- **Planning a wedding or a service?** See [wedding song backing tracks](/en/wedding-mr) and [hymn backing tracks](/en/hymn-mr) for practical steps.
```
→ 노출이 가장 많은 이 글에서 미색인 페이지(/en/wedding-mr, /en/hymn-mr)로 링크가 흐른다(3절과 연결).

**법무팀 확인:** ④의 새 절과 ⑤는 기존 입장(일반 정보, 법률 자문 아님)과 같다. 게시 전에 법무팀이 한 번 훑어보는 것을 권한다(30분 이내).

### 2-3. /en/mr-copyright와의 역할 분담 — **결론: 합치지 않고, 질문을 나눠 서로 링크한다**
지금 두 페이지는 같은 검색어를 노린다. /en/mr-copyright 제목이 "Are Instrumental Versions of Songs Copyrighted? …"이고, FAQ 첫 두 문항도 가이드의 핵심 질문과 같다(`mr-copyright-page.ts` 135·203·207행 [확인]). 새 도메인에서 같은 질문에 페이지 두 개가 있으면 구글이 둘 중 어느 쪽을 올릴지 정하지 못해 둘 다 약해질 수 있다(카니발).

| | 가이드 `/en/guides/instrumental-version-copyright` | Q&A `/en/mr-copyright` |
|---|---|---|
| 받는 질문 | **"반주에 저작권이 있나? 무료인가?"**(일반 질문) | **"내 상황에 써도 되나?"**(결혼식·교회·합창단·유튜브 커버·라이브 방송) |
| 근거 | 이미 288 노출, 순위 7.7. 구글이 이 질문의 답으로 이 글을 골랐다 | 아직 데이터 없음. 자동완성에 상황별 질문이 많다(7절) |
| 서로 링크 | 2-2 ⑤ | 아래 lead 첫 문장 |

**왜 합치지 않나:** 합치면(301) 한 페이지에 힘이 모인다는 장점이 있다. 하지만 ① 가이드는 이미 순위를 얻었으니 건드리지 않는 편이 안전하고 ② 상황별 질문은 검색어 자체가 다르다('wedding', 'church', 'youtube cover'). **01-11 점검 때 Q&A가 상황별 검색어로 노출되지 않고 가이드 순위만 떨어졌다면** 그때 Q&A를 가이드로 301 합치는 안을 낸다.

**/en/mr-copyright 수정 문안** (`web/src/lib/mr-copyright-page.ts` EN)
- title:
```
Backing Track Copyright Q&A: Weddings, Church, YouTube Covers
```
- description:
```
Can you play a vocal-removed backing track at a wedding, in church or under a YouTube cover? Situation-by-situation answers, from private practice to performing, posting and selling. Not legal advice.
```
- h1:
```
Can I use this backing track? Answers for weddings, church, YouTube and more
```
- lead(첫 문장에 가이드 링크. 화면에서 링크가 되는 방식은 개발팀이 정한다):
```
Are instrumentals copyrighted at all? Usually, yes, and our guide explains why. This page answers the next question: can you use a vocal-removed backing track in your situation? Below are the situations people ask about most, from private practice to performing, posting and selling. This is general information, not legal advice, and the law differs by country.
```
- FAQ: 첫 두 문항("Are instrumental versions of songs copyrighted?", "Is instrumental music copyright free?")은 **빼고**, 아래 한 문항을 맨 앞에 넣는다(답은 법무팀 확인 뒤 게시).
```
Q: Can I play a backing track on a livestream (YouTube Live, Twitch)?
A: It depends on the platform. Some platforms have agreements that cover certain uses of songs, but those often don't cover the original sound recording. A vocal-removed version of the original still contains that recording, so it can be detected and muted, claimed or blocked. Check the platform's music policy, or use a backing track you recorded yourself or one licensed for streaming.
```
- related 맨 앞은 이미 가이드다(`related[0]`). 그대로 둔다.

**/mr-copyright(한국어)도 같은 원칙으로 나눈다.**
한국어 가이드 = 'MR 저작권'(일반), Q&A = '유튜브·축가·예배 MR 저작권'(상황별). 자동완성 근거는 7절.
- 한국어 가이드 title(`guide-list.ts` ko.title):
```
MR에도 저작권이 있을까? 짧은 답: 대부분 있어요 — MR 저작권 쉽게 정리
```
- 한국어 가이드 description:
```
대부분 있습니다. 보컬을 지워도 곡(작사·작곡)과 음원(녹음)의 권리는 그대로 남아요. '저작권 없는 MR'은 언제인지, 연습과 공개 사용은 어떻게 다른지 쉽게 정리했습니다. 법률 자문이 아닙니다.
```
- 한국어 가이드 본문 맨 위 요약 상자 첫 줄(지금 면책 문구 자리, `content/guides/instrumental-version-copyright.md` 3행 앞에 넣음):
```
> - **짧은 답: 대부분 있습니다.** 보호받는 곡·음원으로 만든 MR에는 곡과 음원의 권리가 그대로 걸려요. 보컬을 지운다고 자유롭게 쓸 수 있는 새 작품이 되지 않습니다.
```
- 한국어 Q&A title:
```
유튜브·축가·예배 MR 저작권 Q&A — 보컬 지운 MR, 어디까지 써도 될까?
```
- 한국어 Q&A description:
```
유튜브 커버·라이브 방송, 결혼식 축가, 예배·합창단 연습, 개인 연습까지. 보컬을 지운 MR을 상황별로 어디까지 써도 되는지, 자주 묻는 질문에 쉬운 말로 답합니다. 일반 정보이며 법률 자문이 아닙니다.
```
- 한국어 Q&A h1:
```
이 MR, 여기에 써도 될까? 유튜브·축가·예배 상황별 답
```
- 한국어 Q&A lead:
```
"MR에도 저작권이 있나?"의 짧은 답은 "대부분 있다"입니다(자세한 이유는 MR 저작권 쉽게 정리 글에 있어요). 이 페이지는 그다음 질문, 내 상황에서 써도 되는지를 다룹니다. 혼자 하는 연습부터 축가·예배, 유튜브 게시, 판매까지 차례로 정리했습니다. 일반 정보이며 법률 자문이 아니고, 법은 나라마다 다릅니다.
```
- 한국어 Q&A FAQ: 첫 두 문항("노래의 반주(Inst.) 버전에도 저작권이 있나요?", "가사가 없는 연주곡은 저작권이 없나요?")을 빼고, 아래 두 문항을 넣는다. 자동완성의 '치지직 mr 저작권', '노래방 mr 저작권'에 대응한다. **답은 법무팀 확인 뒤 게시한다.**
```
Q: 라이브 방송(유튜브 라이브·치지직 등)에서 MR을 틀어도 되나요?
A: 플랫폼마다 다릅니다. 일부 플랫폼은 음악 저작권 단체와 계약해 곡 사용을 처리하지만, 음원(녹음)까지 포함하는지는 플랫폼 안내에서 확인해야 해요. 원곡에서 보컬만 지운 MR에는 원곡 음원이 그대로 들어 있어 자동 감지로 소리가 꺼지거나 방송 다시보기가 막힐 수 있습니다. 직접 녹음한 반주나 방송 사용을 허락하는 공식 MR이 안전합니다.

Q: 노래방 반주를 녹음해서 MR로 써도 되나요?
A: 노래방 반주도 반주를 만든 회사의 음원이라 권리가 따로 있습니다. 혼자 연습하는 것과 달리, 녹음한 반주를 영상에 쓰거나 공유하려면 허락이 필요할 수 있어요.
```

**덧붙임(개발팀·기획실 참고):** `mr-copyright-page.ts` 2~4행 주석에 "FAQPage로 검색 결과에 바로 펼쳐지게"라고 적혀 있다. 하지만 구글은 2023-08부터 FAQ 리치 결과를 **잘 알려진 정부·보건 사이트에만** 보여 준다(Google 공식 [2차 확인, 공식 블로그·문서]). 구조화 데이터는 해롭지 않으니 그대로 두되, 주석은 "FAQ 리치 결과는 기대하지 않음, 내용 이해용"으로 고치고 기대 효과에서 뺀다.

---

## 3. 미색인 12개 ("크롤링됨 - 현재 색인이 생성되지 않음")

**이미 한 것:** 12-12에 페이지마다 고유 절 2개와 질문 2개를 넣었고, 하단 내부 링크·수정일·dateModified를 더했다. 12-13에 '수정 결과 확인'을 눌렀다.

**판단:** 기술 오류가 아니다(자기 canonical 있음, noindex 없음, 사이트맵에 있음). 새 도메인 신뢰도와 페이지 간 차별성에 대한 구글의 판단이다. 재검사는 보통 1~2주, 길면 그 이상 걸린다 [2차]. **12-21까지는 새 조치를 더하지 않고 기다린다.** 한꺼번에 여러 가지를 바꾸면 무엇이 효과를 냈는지 알 수 없다.

**추가로 할 일 (단계별)**
| 단계 | 언제 | 할 일 | 담당 |
|---|---|---|---|
| 1 | 12-15~16 | 2-2 ⑤처럼 **노출이 가장 많은 저작권 가이드 본문에서 미색인 페이지로 문맥 링크**를 건다(/en/wedding-mr, /en/hymn-mr). 한국어 가이드·/mr-meaning 본문에서도 /hymn-mr·/wedding-mr·/drum-mr로 문장 속 링크 1개씩 건다. 하단 링크 묶음보다 본문 속 링크가 페이지의 중요도를 더 잘 전한다 [2차, 일반 SEO 지침] | 개발 |
| 2 | 12-21(월) | 기획실이 미색인 목록과 'URL 예시'의 마지막 크롤링 날짜를 다시 본다. 12-13 이후 다시 크롤링됐는데도 미색인이면 '판단 유지'다 | 기획실 → 마케팅 |
| 3 | 12-21 | 남은 주소 중 **우선 3개**만 대표가 URL 검사 → '색인 생성 요청'을 누른다(하루 요청 한도가 있으니 많이 누르지 않는다 [2차]). 우선순위: /mr-key(실제 클릭 있음) → /hymn-mr(합창·찬양 서브 메시지) → /drum-mr(Stem 메인 메시지) | 대표 |
| 4 | 12-28(월) 최종 | 그래도 미색인인 **영어판 중 한국 전용 개념 페이지**(/en/mr-meaning: 영어권은 'MR'이라는 말을 거의 쓰지 않음, /en/hymn-mr 등)는 두 길 중 하나를 대표가 고른다. (a) 영어 제목을 영어권 검색어로 바꾼다(예: 'Instrumental vs. Backing Track vs. Karaoke Track') (b) 영어판에 noindex를 걸어 사이트 전체 품질 평균을 지킨다. 마케팅팀은 그날 수치를 보고 추천을 붙인다 | 대표 결정 |
| — | 계속 | 4절 외부 링크. 링크가 생기면 구글이 사이트 전체를 더 믿게 되어 미색인이 풀리는 경우가 많다 [2차] | 대표·마케팅 |

**재확인 날짜: 12-21(월) 1차, 12-28(월) 최종.** 12-17(목)에는 변화만 기록한다.

---

## 4. 외부 링크 0 — 현실적인 링크 확보 경로 (비용 0~소액, 1인 개발자 기준)

먼저 솔직하게 적는다. 아래 링크는 대부분 **nofollow**(검색 순위 점수를 직접 넘기지 않는 링크)다. 그래도 ① 구글·네이버 로봇이 우리 페이지를 더 자주 발견하게 되고 ② 실제 방문자가 오고 ③ 이름 검색('라디다랩', 'ladida lab')이 늘면 브랜드 신호가 된다. 대가를 주고 사는 링크, 링크 교환, 댓글 도배는 하지 않는다(구글 스팸 정책 위반이고 회사 원칙에도 어긋남).

| 순위 | 경로 | 비용·대표 손 | 기대 | 규칙 | 상태 |
|---|---|---|---|---|---|
| 1 | **이미 제출한 도구 모음 3곳 게재 확인**: AlternativeTo·Future Tools·SaaSHub(12-06 제출, 무료 대기) | 0원, 5분(메일함 확인) | 게재되면 링크 3개. 해외 노출 | 제출 때 확인 | 게재 여부 확인 못 함 |
| 2 | **Product Hunt 12-16**(정해짐) | 0원, 당일 응대 | 상품 페이지 링크 1 + 방문. PH 페이지가 다른 집계 사이트로 퍼지는 경우가 많다 [2차] | 공식 도움말 확인(12-06) | 예약됨 |
| 3 | **r/choir 12-15**(정해짐) | 0원, 15분 | 합창 사용자. 링크는 nofollow | 자기 홍보 1회 허용(12-08 문서) | 예정 |
| 4 | **프로필 '웹사이트' 칸 3곳**: 유튜브 채널(프로필 링크), GitHub 프로필, Hugging Face 프로필 | 0원, 각 2분 | 작지만 영구 링크. **허깅페이스에서 이미 1명이 들어왔다** → 그 출처 페이지를 찾으면 거기에 맞는 다음 행동이 보인다 | 각 사이트 본인 프로필이라 규칙 문제 없음 | 유튜브는 12-12 채널 개설 때 링크 넣음(확인 필요). GitHub·HF는 확인 못 함 |
| 5 | **GeekNews Show GN** | 0원, 30분 | 한국어 링크, 네이버·구글 모두 잘 긁어 간다. 개발자 독자라 핵심 사용자는 아니다 | 자기 서비스는 Show로, 같은 프로젝트 반복 게시 제한(가이드라인 12-03 확인) | **대표 결정 대기**(12-03·12-08부터) |
| 6 | **디스콰이엇 제품 등록 + 메이커로그 1개** | 0원, 30분 | 한국어 제품 페이지 링크(영구) | 메이커가 자기 제품을 올리는 곳. 운영 규칙 원문 확인 못 함(12-03) | **대표 결정 대기**(GeekNews와 묶음) |
| 7 | **Show HN** | 0원, 당일 응대 | 해외 개발자 방문, HN 글이 다른 사이트로 퍼짐 | 공식 규칙 확인(12-06): 바로 써 볼 수 있어야 하고 로그인이 없으면 좋음(우리와 맞음), 지인에게 추천 부탁 금지 | 12-06 결정상 "Stem 배포 뒤". Stem v2가 12-11 배포됨 → **12-22(화) 제안**, 제목 초안은 12-06 문서 |
| 8 | **영어 저작권 질문 답변**(Quora, Reddit 음악 제작 게시판에 실제로 있는 질문) | 0원, 건당 15분 | 저작권 가이드로 오는 방문. 우리 도구 사용자는 거의 아님 | 커뮤니티마다 규칙 다름, **확인 못 함** → 대표가 사이드바를 확인한 뒤 답 중심, 링크는 근거로만 1개 | 1월 이후(낮음) |
| 9 | 합창·교회음악 자료 모음 페이지에 '합창 MR 가이드' 소개 요청 메일(hello@ladidalab.com) | 0원, 건당 10분 | 주제가 맞는 링크(가치가 가장 큼), 응답률은 낮음 [추정] | 1:1 정중한 제안, 대량 발송 금지 | 1월 이후. 대상 목록은 마케팅팀이 조사 |
| 보류 | 유료 도구 모음(There's An AI For That 49달러 등) | 49달러~ | 해외 노출 | — | 사용자 반응을 본 뒤. 지금은 제안하지 않음 |

**목표:** 01-11까지 서치콘솔 '외부 링크'에 링크 걸린 사이트 3곳 이상. 단, 링크 보고서는 반영이 몇 주 늦으므로 **12-28 전에는 0이어도 실패로 보지 않는다.**

---

## 5. 색인이 필요 없는 페이지 처리 (개발팀 할 일)

코드에서 확인한 것 [확인]:
- `web/src/app/layout.tsx` 18행: 루트 레이아웃이 `alternates: { canonical: "/" }`를 갖고 있다. 자기 메타데이터가 없는 화면(/login, /app, /app?tool=stem, 404 등)은 **모두 canonical이 홈("/")이고 제목도 홈 제목**이 된다.
- `web/src/app/robots.ts`: `disallow: ["/app/", "/admin", "/auth/"]`. `/app/`은 슬래시가 붙어 있어 `/app`, `/app?tool=stem`은 막히지 않는다. `/login`도 열려 있다.
- 서치콘솔에 /app이 노출 9·클릭 1로 잡혀 있다. /login?next=/app이 내부 링크 최다(12개)인 것은 모든 페이지 머리글의 로그인 링크(`components/AuthLink.tsx`) 때문이다.

| # | 할 일 | 이유 |
|---|---|---|
| 5-1 | `/login`에 `robots: { index: false, follow: true }` 메타데이터를 넣는다. robots.txt로 막지는 **않는다**(막으면 구글이 noindex 태그를 읽지 못한다) | 검색에 나올 이유가 없는 화면 |
| 5-2 | `/app`에도 자기 메타데이터를 넣는다. `robots: { index: false, follow: true }`와 자기 제목(`MR·Stem 만들기 작업 화면 \| Ladida Lab`) | 검색 입구는 설명이 있는 /voice-cut·/stem·검색용 페이지가 맡는다. /app은 글이 거의 없어 품질 평균을 낮출 수 있다 [추정]. **대가:** /app의 지금 클릭(28일 1회)은 잃을 수 있다. 그 1회는 /voice-cut이 받을 것으로 본다 |
| 5-3 | 루트 레이아웃의 `alternates: { canonical: "/" }`를 지운다. canonical은 `pageMetadata`·`guideMetadata`처럼 페이지마다 둔다(홈은 이미 `pageMetadata("home")`로 "/"를 가짐) | 앞으로 새 화면을 만들 때 실수로 '홈의 복제'가 되는 것을 막는다 |
| 5-4 | 머리글 로그인 링크는 **그대로 둔다** | 사용자에게 필요하다. noindex만으로 충분하고, 내부 링크에 nofollow를 붙일 필요는 없다(구글 권고 [2차]) |
| 5-5 | (확인 뒤) `web/src/lib/i18n.ts` 58행 로봇 정규식에 `google-inspectiontool|googleother`를 더한다 | 서치콘솔 'URL 검사 → 실제 URL 테스트'를 하는 구글 도구는 이름에 'bot'이 없어 사람으로 취급된다. 미국 IP라서 한국어 주소를 /en으로 307 이동시킬 수 있다 [추정]. **실제 색인(Googlebot)에는 영향 없음.** 기획실이 /mr-meaning을 '실제 URL 테스트'로 돌려 '리디렉션'이 뜨는지 먼저 본다 |
| 5-6 | (낮음) /en 페이지의 `<html lang>`이 "ko"로 고정돼 있다(`layout.tsx` 33행, 본문 `main`에는 lang이 있음) | 구글은 lang 속성을 언어 판단에 거의 쓰지 않는다 [2차]. 급하지 않다. 손이 남을 때 고친다 |

---

## 6. 네이버

### 6-1. 캡처 없이 지금 할 수 있는 것
| 할 일 | 담당 | 비고 |
|---|---|---|
| 네이버 로봇(Yeti)은 robots.txt에서 막혀 있지 않고, 언어 자동 이동에서도 빠져 있다(`i18n.ts` 58행 'yeti') [확인] | — | 기술 문제 없음 |
| 소유 확인 메타 태그가 있다(`site.ts` NAVER_SITE_VERIFICATION) [확인] | — | 지우면 안 됨 |
| **'요청 → 웹 페이지 수집'으로 한국어 핵심 5개 주소 수집 요청**(2-3·7절 수정이 배포된 뒤) | 대표 | 아래 8절 실행표 12-17 |
| **네이버용 RSS 피드**(`/rss.xml`: 가이드 6편 + 검색용 페이지, 제목·설명·수정일) → '요청 → RSS 제출' | 개발(낮음) → 대표 | RSS 제출이 새 글 수집을 빠르게 한다는 안내가 여러 곳에 있다 [2차, 공식 문서 아님]. 개발 30분 안팎 [추정] |
| 지식iN 답변(이름만, 링크 없음) 계속 | 대표 | 12-08 달력대로. 네이버 통합검색 상단은 블로그·카페·지식iN 같은 네이버 안 문서가 많이 차지한다 [2차·일반 관찰]. 새 외부 사이트의 웹문서가 바로 위로 올라가기는 어렵다 |
| 네이버 블로그 | — | **12-06 결정대로 만들지 않는다.** 12-28 네이버 수치를 보고, 웹문서 노출이 계속 0에 가까우면 그때 다시 검토할 재료만 적어 둔다 |

### 6-2. 대표에게 받을 캡처 6장 (네이버 서치어드바이저 → 웹마스터 도구 → ladidalab.com)
화면 이름이 조금 다르면 가장 가까운 메뉴를 찍으면 된다. 기간을 고를 수 있으면 **가장 긴 기간**으로 둔다.
1. **리포트 → 검색 노출**(노출·클릭 그래프, 아래 검색어 목록까지 한 장 또는 두 장)
2. **리포트 → 수집 현황**(수집된 페이지 수 그래프)
3. **리포트 → 수집 보류**(보류된 주소와 이유가 있으면 목록까지)
4. **리포트 → 사이트 최적화**(또는 '사이트 진단', 경고 항목)
5. **요청 → 사이트맵 제출**(제출한 주소와 상태. 비어 있으면 그대로 찍으면 된다)
6. **요청 → 웹 페이지 수집**(최근 요청 목록과 결과)

캡처를 받으면 마케팅팀이 12-17 점검 기록에 기준값을 넣는다. 사이트맵이 제출돼 있지 않으면 대표 할 일 하나가 생긴다(붙여 넣을 주소: `https://ladidalab.com/sitemap.xml`).

---

## 7. 한국어 검색어 확보 (지금 한국 노출 42)

근거: 서치콘솔(28일) [확인] + 구글 자동완성 `hl=ko&gl=kr`, 12-14 직접 조회 [확인]. **월간 검색 수와 네이버 수치는 확인 못 함.** 자동완성 10개가 꽉 차면 '자주 찾는 말'의 신호로만 본다.

| 순위 | 노릴 검색어 | 근거 | 받는 페이지 | 할 일 |
|---|---|---|---|---|
| **1** | **MR 저작권, 유튜브 MR 저작권, 축가 MR 저작권, 결혼식 MR 저작권, 저작권 없는 MR**, 노래방 MR 저작권, 치지직 MR 저작권 | 'mr 저작권' 자동완성 10개가 꽉 참(위 말이 전부 들어 있음). **같은 주제의 영어판이 이미 7.7위**라 구글이 우리 저작권 글을 믿고 있다는 신호다 | 일반 = 한국어 가이드, 상황별 = /mr-copyright | 2-3 한국어 문안 |
| **2** | **MR 뜻, AR 뜻, AR MR 차이, 노래 AR** | 서치콘솔: '노래 ar' 9.3위, 'mr' 4.5위, /mr-meaning 노출 23·10.7위. 자동완성: 'mr 뜻 노래', 'mr 뜻 노래방', 'ar mr 뜻', '노래 ar mr 차이', '노래 ar 뜻' | /mr-meaning | 아래 제목 수정. **이미 10위 안팎이라 가장 빨리 1페이지 상단으로 올라올 후보** |
| **3** | **MR 키 조절, 축가 MR 키 낮추기** | /mr-key 실제 클릭 1. 12-08 자동완성 '축가 키 낮추기', '축가 mr 키 낮추기' | /mr-key | 미색인이면 12-21 색인 요청 1순위 |
| 4(바탕) | MR 만들기(무료·ai·노래·음원) | 자동완성 10개 꽉 참. 메인 키워드지만 경쟁이 세서 4주 안에는 기대하지 않는다 | /, /voice-cut | 새 작업 없음. 위 1~3에서 내부 링크로 힘을 보탠다 |
| 5(바탕) | 합창 MR, 성가 MR, 성가대 MR | 서브 메시지. 자동완성 붙은 말이 거의 없다(12-08). 수요는 작지만 우리만 정확히 답하는 말 | 합창 가이드 2편, /hymn-mr | 새 작업 없음. 지식iN(이름만)·지인 경로가 더 맞다 |

**/mr-meaning 수정 문안** (`web/src/lib/mr-meaning-page.ts` KO)
- title:
```
MR 뜻 · AR 뜻 · AR MR 차이 — 노래방 MR, 'MR 제거'까지 한 번에 정리
```
- description(첫 문장에 바로 답):
```
MR은 노래(목소리)를 뺀 반주, AR은 목소리까지 들어간 원곡이에요. AR과 MR의 차이, 노래방 MR·인스트(Inst.)·스템 분리 뜻, 'MR 제거'로 검색했을 때 실제로 필요한 것까지 쉽게 정리하고 가진 노래로 MR을 만드는 법을 안내합니다.
```
- h1은 그대로 둔다(이미 'MR 제거' 의도를 잘 받는다).

---

## 8. 실행표

대표 할 일은 하루 하나다. 정해진 일정(r/choir 12-15, PH 12-16)과 겹치는 날에는 검색 관련 일을 넣지 않았다.

| 날짜 | 할 일 | 담당 | 기대 효과 |
|---|---|---|---|
| 12-14(월) | **네이버 캡처 6장**(6-2 목록) → 기획실 | 대표 | 네이버 기준값 확보 |
| 12-15(화) | 2-2 영어 가이드 수정 + 2-3 /mr-copyright 한·영 + 한국어 가이드 제목·요약(법무팀 훑어본 뒤 배포) | 개발(법무 30분) | 영어 가이드 CTR 0→2%+, 카니발 정리 |
| 12-15(화) | r/choir 게시(정해짐) | 대표 | 링크·합창 사용자 |
| 12-16(수) | 5-1·5-2·5-3(noindex, canonical), 7절 /mr-meaning 제목, 3절 1단계 문맥 링크 | 개발 | 색인 품질 정리, 한국어 2순위 검색어 |
| 12-16(수) | Product Hunt(정해짐) | 대표 | 링크·해외 방문 |
| 12-17(목) | **정기 점검**: 리디렉션 예시 3개, 미색인 변화, 5-5 '실제 URL 테스트' 확인, 네이버 캡처 분석 | 기획실 → 마케팅 | — |
| 12-17(목) | **구글 URL 검사 → 영어 가이드 색인 생성 요청**(12-15 배포 확인 뒤). 붙여 넣을 주소 [A] | 대표 | 새 제목·설명 반영을 앞당김 |
| 12-18(금) | **네이버 '요청 → 웹 페이지 수집'**: 주소 [B] 5개 | 대표 | 한국어 핵심 페이지 수집 |
| 12-19(토) | **도구 모음 3곳 게재 확인**(메일함에서 AlternativeTo·Future Tools·SaaSHub 검색) → 결과만 기획실에 한 줄 | 대표 | 링크 1~3 |
| 12-20(일) | **GitHub·Hugging Face 프로필 웹사이트 칸**에 `https://ladidalab.com` 넣기(유튜브 채널 링크도 있는지 확인) | 대표 | 영구 링크 2~3 |
| 12-21(월) | **정기 점검 + 재검사 1차 판정**. 남은 미색인 중 3개 색인 요청(/mr-key → /hymn-mr → /drum-mr), 주소 [C] | 기획실·대표 | 미색인 12 → 8 이하 목표 |
| 12-22(화) | Show HN(12-06 결정 범위, 제목 초안은 `2026-12-06-launch-channels.md` 5절). 워커 하루 종일 켜기 | 대표 | 해외 방문·링크 |
| 12-23(수) | (결정 2가 '예'이면) GeekNews Show GN, 다음 주에 디스콰이엇 | 대표 | 한국어 링크 |
| 12-18(금) 이후 | 네이버 RSS(6-1), 5-5 로봇 정규식(12-17 확인 결과에 따라) | 개발 | 네이버 수집 속도 |
| 12-24(목) | 정기 점검 | 기획실 → 마케팅 | — |
| 12-28(월) | **정기 점검 + 미색인 최종 판정**, 3절 4단계 영어판 정리안(대표 결정), 네이버 2회차 캡처 | 기획실·마케팅·대표 | — |
| 01-11(월) | **4주 결산**: 10절 지표, 저작권 Q&A 합칠지 판단(2-3) | 마케팅 | 다음 4주 전략 |

**붙여 넣을 것**

[A] 구글 서치콘솔 → 위쪽 'URL 검사' 칸 → 붙여 넣고 Enter → '색인 생성 요청'
```
https://ladidalab.com/en/guides/instrumental-version-copyright
```

[B] 네이버 서치어드바이저 → 요청 → 웹 페이지 수집 → 하나씩 붙여 넣고 확인
```
https://ladidalab.com/mr-copyright
https://ladidalab.com/guides/instrumental-version-copyright
https://ladidalab.com/mr-meaning
https://ladidalab.com/mr-key
https://ladidalab.com/hymn-mr
```

[C] 구글 서치콘솔 URL 검사(12-21, 아직 미색인인 것만, 하루에 3개까지)
```
https://ladidalab.com/mr-key
https://ladidalab.com/hymn-mr
https://ladidalab.com/drum-mr
```

---

## 9. 개발팀에 넘길 수정 목록 (기획실 경유)

| # | 파일 | 내용 | 우선 | 기한 |
|---|---|---|---|---|
| D1 | `web/src/lib/guide-list.ts`(en), `web/content/guides/en/instrumental-version-copyright.md` | 2-2 ①제목 ②설명 ③요약 상자 교체와 'The short answer' 절 제목 변경 ④'Is instrumental music copyright-free?' 절 추가 ⑤문맥 링크 2개 | 1 | 12-15 |
| D2 | `web/src/lib/mr-copyright-page.ts`(EN·KO), `web/src/lib/guide-list.ts`(ko), `web/content/guides/instrumental-version-copyright.md` | 2-3 title·description·h1·lead, FAQ 첫 두 문항 교체(새 문항은 법무팀 확인 뒤), 한국어 가이드 제목·설명·요약 첫 줄. 2~4행 주석의 FAQ 리치 결과 기대 문구 수정 | 1 | 12-15 |
| D3 | `web/src/app/login/page.tsx`, `web/src/app/app/page.tsx`(또는 각 layout) | `robots: { index: false, follow: true }`. /app 제목 `MR·Stem 만들기 작업 화면 \| Ladida Lab`. robots.txt는 바꾸지 않음 | 2 | 12-16 |
| D4 | `web/src/app/layout.tsx` 18행 | 루트 `alternates.canonical: "/"` 제거(페이지별 canonical만 남김). 테스트로 홈·검색용 페이지·가이드의 canonical이 그대로인지 확인 | 2 | 12-16 |
| D5 | `web/src/lib/mr-meaning-page.ts`(KO) | 7절 title·description | 2 | 12-16 |
| D6 | `web/content/guides/*.md`, 검색용 페이지 문구 | 3절 1단계: 가이드·/mr-meaning 본문 속 문맥 링크(→ /hymn-mr, /wedding-mr, /drum-mr, 영어판 대응 주소) | 2 | 12-16 |
| D7 | `web/src/lib/i18n.ts` 58행 | 로봇 정규식에 `google-inspectiontool|googleother` 추가(12-17 기획실 확인에서 리디렉션이 보이면) | 3 | 12-18 |
| D8 | 새 `web/src/app/rss.xml/route.ts` 등 | 네이버 제출용 RSS(가이드 + 검색용 페이지, 한국어) | 3 | 12-19 |
| D9 | `web/src/app/layout.tsx` 33행 | /en 페이지 `<html lang="en">`(낮음) | 4 | 손이 남을 때 |

---

## 10. 성공 지표와 다음 점검

**점검 날짜(주 2회 월·목 루틴):** 12-17(목), 12-21(월), 12-24(목), 12-28(월), 12-31(목), 01-04(월), 01-07(목), **01-11(월) 4주 결산.**

| 지표 | 지금(12-14, 데이터 ~12-11) | 12-28 중간 | 01-11 목표 | 어디서 |
|---|---|---|---|---|
| 색인된 페이지 | 17 / 42 | 22 이상 | 28 이상 | 서치콘솔 페이지 |
| 크롤링됨-미생성 | 12 | 8 이하 | 5 이하 | 같음 |
| 영어 저작권 가이드 CTR(28일) | 0% (0/288) | 1% 이상 | 2% 이상(5클릭+) | 서치콘솔 페이지 필터 |
| 한국 노출 / 클릭(28일) | 42 / 8 | 60 / 8 | 100 / 15 | 서치콘솔 국가 |
| 한국어 검색어 중 10위 안 | 'mr'(4.5), '노래 ar'(9.3) | 3개 | 5개 | 서치콘솔 검색어 |
| 외부 링크 사이트 | 0 | (반영 지연, 판단 안 함) | 3 이상 | 서치콘솔 링크 |
| 네이버 수집 페이지 | 확인 못 함 | 기준값 확보 | 기준값 + 5 | 네이버 수집 현황 |
| **검색 유입으로 작업한 사람** | 2주 3명 | — | 2주 6명 | `/admin` 유입 경로(구글·네이버) |

**맨 아래 줄이 진짜 지표다.** 노출과 클릭은 그 앞 단계일 뿐이다. 수치가 작아 2주 사이 차이는 운일 수 있다. 4주 결산에서 방향만 판단한다.

---

## 마케팅팀 추천
1. **D1·D2(저작권 글 정리)를 12-15에 먼저 배포한다.** 비용 0, 개발 1~2시간, 법무 30분이다. 다만 이 글로 오는 사람은 사용자가 아니라 크리에이터라는 점을 기대치에 반영한다. 사이트 신뢰를 쌓는 용도로 본다.
2. **한국어는 'MR 저작권(상황별)'과 'MR·AR 뜻'에 집중한다.** 이미 순위 신호가 있는 말들이라 4주 안에 움직일 가능성이 가장 크다.
3. **미색인은 12-21까지 기다리고, 그동안 링크를 모은다.** 같은 기간에 페이지를 더 만들지 않는다. 지금은 새 페이지를 늘리는 것보다 있는 페이지가 색인되게 하는 것이 먼저다.
4. **GeekNews·디스콰이엇 결정(12-03부터 대기)을 이번에 내려 주기를 권한다.** 한국어 외부 링크를 얻을 수 있는 무료 경로가 사실상 이 둘뿐이다.
5. 네이버는 **캡처 6장부터** 받는다. 블로그 결정은 유지한다.

## 대표 결정 필요
1. **GeekNews Show GN·디스콰이엇 게시**(12-23 이후): (a) 둘 다 함(추천) / (b) GeekNews만 / (c) 안 함.
2. **/app 검색 제외(noindex)**: 지금 /app이 28일 클릭 1을 받고 있다. 제외하면 그 1회는 /voice-cut이 받을 것으로 본다. (a) 제외(추천) / (b) /login만 제외.
3. **Show HN 12-22(화)**: 12-06 결정("Stem 배포 뒤")의 범위 안이다. 날짜만 확인해 달라. (a) 12-22 / (b) 다른 날.
(12-28에 3절 4단계 '영어판 미색인 페이지 정리'를 결정 4로 올릴 예정이다.)

## 출처
- 서치콘솔 수치: 기획실 12-14 확인(데이터 ~12-11), 기록 `docs/company/marketing/search/2026-12-14.md`
- 코드 확인: `web/src/lib/guide-list.ts`, `web/content/guides/en/instrumental-version-copyright.md`, `web/content/guides/instrumental-version-copyright.md`, `web/src/lib/mr-copyright-page.ts`, `web/src/lib/mr-meaning-page.ts`, `web/src/lib/page-meta.ts`, `web/src/app/layout.tsx`, `web/src/app/robots.ts`, `web/src/app/sitemap.ts`, `web/src/app/login/page.tsx`, `web/src/proxy.ts`, `web/src/lib/i18n.ts`, `web/src/lib/site.ts`
- 구글 자동완성(2026-12-14 직접 조회, `https://suggestqueries.google.com/complete/search?client=firefox&hl=ko&gl=kr&q=<검색어>`): 'mr 뜻', '노래 ar', 'mr 저작권', 'mr 만들기'; 영어 `hl=en&gl=us` 'are instrumentals'(copyright free / copyrighted / royalty free가 붙음)
- FAQ 리치 결과 제한: [Google Search Central 블로그, 2023-08-08](https://developers.google.com/search/blog/2023/08/howto-faq-changes), [FAQPage 문서](https://developers.google.com/search/docs/appearance/structured-data/faqpage)
- 순위별 CTR: [Semrush — click-through rate(First Page Sage 6~10위 4.4%~1.6% 인용)](https://www.semrush.com/blog/click-through-rate/), AI 개요의 영향: [Ahrefs — AI Overviews reduce clicks](https://ahrefs.com/blog/ai-overviews-reduce-clicks-update)
- 네이버 서치어드바이저 메뉴(요청 → 웹 페이지 수집·RSS 제출·사이트맵 제출, 공식 문서 아님 [2차]): [inblog 안내](https://inblog.ai/ko/docs/seo-tutorial-domain-setup/registering-with-naver-search-advisor), [extrememanual](https://extrememanual.net/5854), [NHN커머스 안내](https://marketing-help.nhn-commerce.com/traffic-growth-strategies/naver-seo/naver-searchadvisor-inspection)
- 이전 문서: `2026-12-03-keywords-communities.md`(GeekNews·디스콰이엇 규칙), `2026-12-06-launch-channels.md`(도구 모음·Show HN 규칙과 제목 초안), `2026-12-08-acquisition-sprint.md`(달력·지식iN 규칙)
