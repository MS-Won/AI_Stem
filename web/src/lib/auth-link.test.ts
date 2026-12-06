import { describe, expect, it } from "vitest";
import { authLinkKind } from "./auth-link";

describe("authLinkKind", () => {
  it("로그인 안 함 → 로그인 링크", () => {
    expect(authLinkKind(null)).toBe("login");
  });
  it("Beta 익명 계정 → 로그인 링크(구글 계정에 연결하도록)", () => {
    expect(authLinkKind({ is_anonymous: true })).toBe("login");
  });
  it("구글 로그인 계정 → 내 작업 링크", () => {
    expect(authLinkKind({ is_anonymous: false })).toBe("app");
    expect(authLinkKind({})).toBe("app");
  });
});
