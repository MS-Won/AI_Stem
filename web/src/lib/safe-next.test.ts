import { expect, it } from "vitest";
import { safeNextPath } from "@/lib/safe-next";

it("없으면 /app", () => expect(safeNextPath(null)).toBe("/app"));
it("내부 경로는 그대로", () => {
  expect(safeNextPath("/app")).toBe("/app");
  expect(safeNextPath("/app?x=1")).toBe("/app?x=1");
});
it("외부로 가는 경로는 /app으로 바꾼다", () => {
  expect(safeNextPath("https://evil.com")).toBe("/app");
  expect(safeNextPath("//evil.com")).toBe("/app");
  expect(safeNextPath("/\\evil.com")).toBe("/app");
  expect(safeNextPath("app")).toBe("/app");
});
