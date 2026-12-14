# 현재 상태 (짧게 유지: 끝난 일은 docs/company/archive/로)

지난 기록: `docs/company/archive/STATE-2026-12-14.md`, 끝난 할 일: `docs/company/archive/todo-done-2026-12-14.md`

## 지금 하는 일 (12-15)
- **/wedding 웹 화면 개발 중**(대표 승인 12-14). 코드: `web/src/app/(ko)/wedding/`(홈 = 시안을 옮긴 정적 HTML, `make/` 올리기, `make/[id]/` 조정·완성본·받기), 로직 `web/src/lib/wedding.ts`(+테스트). 시안 → 코드 변환 `python web/scripts/wedding-from-mockup.py`.
- 빌드·테스트 통과. **남은 확인:** 로컬 실제 흐름(올리기 → 조정 → 완성본 → 받기)을 브라우저로 끝까지. 개발 서버는 127.0.0.1을 막으니 `next build && next start` 사용. 그 뒤 push(배포), sitemap에 /wedding 추가, 워커 재시작(엔진 페이드 인 반영).
- 엔진: 축가 완성본에 페이드 인 추가(커밋됨, 워커 재시작 전).

## 확정된 웨딩 결정 (자세히는 decisions.md)
- 요금제: Basic 9,900(보컬 제거 MR·연습용 MR·자르기·간주·페이드, 재편집 1회·14일) / Advanced 14,900(키 조절 무제한·빠르기 ±10%·연습용 보컬 크기·재편집 무제한·30일·우선 처리) / Pro 19,900(최대 2곡·두 곡 이어 붙이기·맞춤 수작업). 편집 화면은 같고 받을 때 쓴 기능으로 요금제. 지금은 Beta 무료. Lab 키 조절도 결제 오픈 때 유료.
- 문구: 보컬을 제거하다·컨디션·식장 담당자·재생하다(틀다 금지).

## 대표 할 일·대기
- 후원 링크(토스/카카오페이), 12-15 r/choir 게시, 12-16 Product Hunt, 12-17 서치콘솔, 1월 사업자등록·토스 결제.
