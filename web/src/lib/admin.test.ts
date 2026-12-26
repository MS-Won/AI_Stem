import { describe, expect, it } from "vitest";
import { adminName, jobKind, remaining, statusText } from "./admin";

describe("admin helpers", () => {
  it("keeps names, strips old prefix", () => {
    expect(adminName("(삭제됨) 선물.mp3")).toBe("선물.mp3");
    expect(adminName("(삭제됨).mp3")).toBe("(이름 보관 안 함 · 12-16 이전 작업)");
    expect(adminName("선물.mp3")).toBe("선물.mp3");
  });
  it("labels jobs", () => {
    expect(jobKind({ tool: "mr", settings: null, pro_requests: 0, is_test: false })).toBe("MR 분리");
    expect(jobKind({ tool: "stem", settings: null, pro_requests: 0, is_test: true })).toBe("악기 분리 (test)");
    expect(jobKind({ tool: "wedding", settings: null, pro_requests: 0, is_test: false })).toBe("Basic");
    expect(jobKind({ tool: "score", settings: null, pro_requests: 0, is_test: false })).toBe("악보");
    expect(jobKind({ tool: "wedding", settings: null, pro_requests: 1, is_test: true })).toBe("Pro (test)");
  });
  it("marks deleted status", () => {
    expect(statusText("done", true)).toBe("완료(삭제)");
    expect(statusText("failed", true)).toBe("실패(삭제)");
    expect(statusText("done", false)).toBe("완료");
  });
  it("shows remaining time", () => {
    const now = Date.parse("2026-12-16T00:00:00Z");
    expect(remaining("2026-12-16T05:30:00Z", now)).toBe("5시간 남음");
    expect(remaining("2026-12-18T01:00:00Z", now)).toBe("2일 1시간 남음");
    expect(remaining("2026-12-15T00:00:00Z", now)).toMatch(/기한 지남/);
  });
});
