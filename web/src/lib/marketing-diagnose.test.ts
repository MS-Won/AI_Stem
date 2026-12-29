import { describe, expect, it } from "vitest";
import { GUIDES } from "@/lib/guide-list";
import {
  bodyTextLength,
  canonicalHref,
  droppedFromIndex,
  hasNoindex,
  hreflangLangs,
  impressionsDropAlert,
  isoWeekKey,
  pageIssues,
  textSimilarity,
  weeksOverCap,
  zeroVisitorStreak,
  // 순수 JS 스크립트(.mjs): diagnose.mjs와 같이 쓰는 판단 로직이라 여기서 그대로 검증한다.
} from "../../scripts/marketing/rules.mjs";

describe("마케팅 진단기 — 사이트 상태 파싱", () => {
  it("noindex가 있는 robots·googlebot meta를 찾는다", () => {
    expect(hasNoindex('<meta name="robots" content="noindex, follow">')).toBe(true);
    expect(hasNoindex('<meta name="googlebot" content="noindex">')).toBe(true);
    expect(hasNoindex('<meta name="robots" content="index, follow">')).toBe(false);
    expect(hasNoindex("<html></html>")).toBe(false);
  });

  it("canonical 주소를 찾는다", () => {
    expect(canonicalHref('<link rel="canonical" href="https://ladidalab.com/guides">')).toBe(
      "https://ladidalab.com/guides",
    );
    expect(canonicalHref("<html></html>")).toBeNull();
  });

  it("hreflang alternate 언어 목록", () => {
    expect(
      hreflangLangs(
        '<link rel="alternate" hreflang="ko" href="/x"><link rel="alternate" hreflang="en" href="/en/x">',
      ),
    ).toEqual(["ko", "en"]);
  });

  it("본문 글자 수: 태그·스크립트·스타일을 빼고 센다", () => {
    const html = "<html><body><script>var x=1</script><style>.a{}</style><p>안녕 세상</p></body></html>";
    expect(bodyTextLength(html)).toBe("안녕 세상".length);
  });

  it("응답 코드가 200이 아니거나 의도하지 않은 noindex면 이상으로 본다", () => {
    expect(pageIssues({ url: "/a", status: 404, noindex: false })).toEqual(["/a: 응답 404"]);
    expect(pageIssues({ url: "/a", status: 200, noindex: true })).toEqual(["/a: 의도하지 않은 noindex"]);
    expect(pageIssues({ url: "/a", status: 200, noindex: false })).toEqual([]);
  });
});

describe("마케팅 진단기 — 이상 감지 규칙 (설계 §5-A)", () => {
  it("직전 7일 대비 노출이 50% 이상 줄면 경보", () => {
    expect(impressionsDropAlert(40, 100)).toBe(true);
    expect(impressionsDropAlert(50, 100)).toBe(true); // 정확히 50%도 포함
    expect(impressionsDropAlert(51, 100)).toBe(false);
    expect(impressionsDropAlert(0, 0)).toBe(false); // 직전도 0이면 비교 의미 없음
  });

  it("어제 색인된 주소가 오늘 빠지면 그 주소를 알려준다", () => {
    expect(droppedFromIndex(["/a", "/b"], ["/a"])).toEqual(["/b"]);
    expect(droppedFromIndex(["/a"], ["/a", "/b"])).toEqual([]); // 늘어난 건 이상 아님
  });

  it("끝에서 3일 연속 방문자 0이면 경보, 데이터 3일 미만이면 판단 보류", () => {
    expect(zeroVisitorStreak([5, 0, 0, 0])).toBe(true);
    expect(zeroVisitorStreak([0, 0, 1])).toBe(false);
    expect(zeroVisitorStreak([0, 0])).toBe(false);
  });
});

describe("마케팅 진단기 — 품질 관문 (설계 §C)", () => {
  it("ISO 주차 키는 같은 주(월~일)에 같다", () => {
    // 2026-12-28은 월요일, 2027-01-03은 그 주 일요일(같은 주). 다음 월요일(01-04)은 다음 주.
    expect(isoWeekKey("2026-12-28")).toBe(isoWeekKey("2027-01-03"));
    expect(isoWeekKey("2026-12-28")).not.toBe(isoWeekKey("2027-01-04"));
  });

  it("주 상한을 넘는 주만 찾는다", () => {
    expect(weeksOverCap(["2026-12-28", "2026-12-30", "2026-12-31", "2027-01-01", "2027-01-02"], 4)).toEqual([
      [isoWeekKey("2026-12-28"), 5],
    ]);
    expect(weeksOverCap(["2026-12-28", "2026-12-30"], 4)).toEqual([]);
  });

  it("주 4편 상한(2026-12-29 발효) 이후에 올린 글은 상한을 넘지 않는다", () => {
    // 상한 발효 전(12-06에 한 주에 5·6편)은 초기 구축 단계라 셈에서 뺀다(설계 §0-3 비고).
    const CAP_EFFECTIVE = "2026-12-29";
    const after = GUIDES.filter((g) => g.date >= CAP_EFFECTIVE).map((g) => g.date);
    const over = weeksOverCap(after, 4);
    expect(over, JSON.stringify(over)).toEqual([]);
  });

  it("글 유사도: 같은 문장은 1, 전혀 다른 단어는 0에 가깝다", () => {
    expect(textSimilarity("보컬 제거로 MR 만들기", "보컬 제거로 MR 만들기")).toBe(1);
    expect(textSimilarity("보컬 제거로 MR 만들기", "완전히 다른 내용의 글입니다")).toBeLessThan(0.2);
  });

  it("실제 가이드 글끼리 제목+설명 유사도가 0.5를 넘지 않는다(품질 관문 1번)", () => {
    for (let i = 0; i < GUIDES.length; i++) {
      for (let j = i + 1; j < GUIDES.length; j++) {
        const a = `${GUIDES[i].ko.title} ${GUIDES[i].ko.description}`;
        const b = `${GUIDES[j].ko.title} ${GUIDES[j].ko.description}`;
        const sim = textSimilarity(a, b);
        expect(sim, `${GUIDES[i].slug} vs ${GUIDES[j].slug}: ${sim}`).toBeLessThan(0.5);
      }
    }
  });
});
