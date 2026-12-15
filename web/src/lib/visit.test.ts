import { describe, expect, it } from "vitest";
import { VISIT_DAY_KEY, INTERNAL_KEY, internalWho, kstDay, isBot, visitArgs, visitorLine } from "@/lib/visit";

describe("방문자 집계(브라우저당 하루 1명, 개인 식별 정보 없음)", () => {
  it("저장 키 이름", () => {
    expect(VISIT_DAY_KEY).toBe("ll_visit_day");
    expect(INTERNAL_KEY).toBe("ll_internal");
  });

  it("날짜는 한국 시간 기준", () => {
    expect(kstDay(new Date("2026-12-11T14:59:00Z"))).toBe("2026-12-11");
    expect(kstDay(new Date("2026-12-11T15:00:00Z"))).toBe("2026-12-12");
  });

  it("로봇·자동화 브라우저는 세지 않는다", () => {
    expect(isBot("Mozilla/5.0 (compatible; Googlebot/2.1)", false)).toBe(true);
    expect(isBot("Mozilla/5.0 Yeti/1.1 (Naver Corp)", false)).toBe(true);
    expect(isBot("Mozilla/5.0 HeadlessChrome/120", false)).toBe(true);
    expect(isBot("Mozilla/5.0 (Windows NT 10.0) Chrome/131 Safari/537.36", true)).toBe(true);
    expect(isBot("Mozilla/5.0 (iPhone) Safari/604.1", false)).toBe(false);
  });

  it("오늘 처음이면 새 방문자, 같은 날 다시 오면 페이지뷰만", () => {
    expect(visitArgs("/mr-key", null, "2026-12-11")).toEqual({ p_path: "/mr-key", p_new: true, p_src: null, p_ref: null });
    expect(visitArgs("/mr-key", "2026-12-10", "2026-12-11")?.p_new).toBe(true);
    expect(visitArgs("/app", "2026-12-11", "2026-12-11")?.p_new).toBe(false);
  });

  it("유입 경로는 첫 방문 쿠키에서", () => {
    expect(visitArgs("/", null, "d", { source: "youtube", ref: null })).toMatchObject({ p_src: "youtube", p_ref: null });
    expect(visitArgs("/", null, "d", { source: null, ref: "google.com" })).toMatchObject({ p_src: null, p_ref: "google.com" });
  });

  it("경로는 쿼리를 떼고 안전한 글자만, 관리 화면은 세지 않는다", () => {
    expect(visitArgs("/mr-key?utm_source=x", null, "d")?.p_path).toBe("/mr-key");
    expect(visitArgs("/en/stem#top", null, "d")?.p_path).toBe("/en/stem");
    expect(visitArgs("/admin", null, "d")).toBeNull();
    expect(visitArgs("/admin/quality", null, "d")).toBeNull();
  });

  it("관리 화면 한 줄", () => {
    expect(visitorLine({ today: 3, d7: 20, total: 150, views_total: 400 })).toBe(
      "방문자 오늘 3명 · 최근 7일 20명 · 누적 150명 (페이지뷰 누적 400)",
    );
    expect(visitorLine(null)).toBe("방문자: 확인 못 함");
  });
});

describe("축가 방문 경로", () => {
  it("작업 번호는 하나로 묶고 관리 화면은 세지 않는다", () => {
    expect(visitArgs("/wedding/make/89351382-bd63-4296-aae3-e81f4deb0671", null, "2026-12-16")?.p_path).toBe("/wedding/make/id");
    expect(visitArgs("/wedding/admin", null, "2026-12-16")).toBeNull();
  });
});

describe("내부 방문 구분(12-16)", () => {
  it("localhost는 개발, 관리 표시가 있으면 대표, 아니면 손님", () => {
    expect(internalWho("localhost", false)).toBe("dev");
    expect(internalWho("127.0.0.1", true)).toBe("dev");
    expect(internalWho("ladidalab.com", true)).toBe("admin");
    expect(internalWho("ladidalab.com", false)).toBeNull();
  });
});
