import { describe, expect, it } from "vitest";
import { SOURCE_GROUPS, groupOf, buildSeries, RANGES, type DailyRow } from "@/lib/traffic";

describe("유입 경로 묶음(그래프 범례)", () => {
  it("고정 순서·이름(색은 순서를 따름)", () => {
    expect(SOURCE_GROUPS.map((g) => g.key)).toEqual(["google", "youtube", "naver", "huggingface", "reddit", "producthunt", "other", "direct"]);
    expect(SOURCE_GROUPS.find((g) => g.key === "google")?.label).toBe("구글");
  });

  it("utm이 먼저, 없으면 referrer 도메인", () => {
    expect(groupOf("youtube", "google.com")).toBe("youtube");
    expect(groupOf(null, "google.co.kr")).toBe("google");
    expect(groupOf(null, "m.search.naver.com")).toBe("naver");
    expect(groupOf("naver_kin", null)).toBe("naver");
    expect(groupOf(null, "youtube.com")).toBe("youtube");
    expect(groupOf(null, "huggingface.co")).toBe("huggingface");
    expect(groupOf("reddit_choir", null)).toBe("reddit");
    expect(groupOf(null, "producthunt.com")).toBe("producthunt");
    expect(groupOf(null, "example.org")).toBe("other");
    expect(groupOf(null, null)).toBe("direct");
  });
});

describe("일별 그래프 자료", () => {
  const rows: DailyRow[] = [
    { day: "2026-12-10", source: "google", visitors: 3, views: 5, new_users: 1, jobs: 1 },
    { day: "2026-12-12", source: "google", visitors: 2, views: 2, new_users: 0, jobs: 0 },
    { day: "2026-12-12", source: "youtube", visitors: 1, views: 1, new_users: 1, jobs: 2 },
    { day: "2026-12-01", source: "naver", visitors: 9, views: 9, new_users: 0, jobs: 0 },
  ];

  it("기간 선택지", () => {
    expect(RANGES.map((r) => r.days)).toEqual([7, 28, 90, 365]);
  });

  it("빈 날은 0으로 채우고, 기간 밖은 뺀다", () => {
    const s = buildSeries(rows, "2026-12-12", 3, "visitors");
    expect(s.dates).toEqual(["2026-12-10", "2026-12-11", "2026-12-12"]);
    expect(s.series.map((x) => x.key)).toEqual(["google", "youtube"]); // 기간 안에 값 있는 경로만, 고정 순서
    expect(s.series[0].values).toEqual([3, 0, 2]);
    expect(s.series[1].values).toEqual([0, 0, 1]);
  });

  it("지표별 합계(카드)", () => {
    const s = buildSeries(rows, "2026-12-12", 3, "jobs");
    expect(s.totals).toEqual({ visitors: 6, views: 8, new_users: 2, jobs: 3 });
    expect(s.series.map((x) => x.values)).toEqual([[1, 0, 0], [0, 0, 2]]);
  });
});
