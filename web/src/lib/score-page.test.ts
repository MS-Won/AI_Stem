import { describe, expect, it } from "vitest";
import { pageMetadata } from "@/lib/page-meta";
import { LOCALIZED_PATHS } from "@/lib/i18n";
import { PUBLIC_PATHS } from "@/lib/site";
import { dict } from "@/lib/dict";

describe("Ladida Score 소개 페이지 /score (12-23)", () => {
  it("두 언어 주소·sitemap 목록에 있다", () => {
    expect(PUBLIC_PATHS).toContain("/score");
    expect(LOCALIZED_PATHS).toContain("/score");
  });
  it("언어별 제목·설명·hreflang", () => {
    const ko = pageMetadata("score", "ko");
    const en = pageMetadata("score", "en");
    expect(String((ko.title as { absolute: string }).absolute)).toContain("피아노 악보");
    expect(String((ko.title as { absolute: string }).absolute)).toContain("드럼 악보");
    expect(String((en.title as { absolute: string }).absolute)).toContain("Piano");
    expect(ko.alternates?.canonical).toBe("/score");
    expect(en.alternates?.canonical).toBe("/en/score");
  });
  it("홈 카테고리 이름은 Ladida Sound / Score / Wedding", () => {
    const h = dict("ko").home;
    expect([h.soundLabel, h.scoreLabel, h.weddingLabel]).toEqual(["Ladida Sound", "Ladida Score", "Ladida Wedding"]);
  });
});
