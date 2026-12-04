import { existsSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { GUIDE_PATHS, GUIDES, guideBase } from "@/lib/guide-list";
import { guideFile } from "@/lib/guides";

describe("가이드 글", () => {
  it("모든 글은 한국어·영어 본문과 두 언어 페이지가 다 있다(언어 이동이 404가 되지 않게)", () => {
    for (const g of GUIDES) {
      expect(existsSync(guideFile(g.slug, "ko")), `${g.slug} ko`).toBe(true);
      expect(existsSync(guideFile(g.slug, "en")), `${g.slug} en`).toBe(true);
      expect(existsSync(path.join("src", "app", "guides", g.slug, "page.tsx")), `${g.slug} ko page`).toBe(true);
      expect(existsSync(path.join("src", "app", "en", "guides", g.slug, "page.tsx")), `${g.slug} en page`).toBe(true);
    }
  });

  it("주소 이름은 영어 소문자·숫자·하이픈만, 겹치지 않는다", () => {
    const slugs = GUIDES.map((g) => g.slug);
    expect(new Set(slugs).size).toBe(slugs.length);
    for (const s of slugs) expect(s).toMatch(/^[a-z0-9]+(-[a-z0-9]+)*$/);
  });

  it("영어 제목·설명에 한글이 없고, 설명은 검색 결과에 맞는 길이", () => {
    for (const g of GUIDES) {
      expect(/[가-힣]/.test(g.en.title + g.en.description)).toBe(false);
      for (const t of [g.ko, g.en]) {
        expect(t.title.length).toBeGreaterThan(10);
        expect(t.description.length).toBeLessThanOrEqual(240);
      }
    }
  });

  it("목록 주소는 /guides와 글마다 하나", () => {
    expect(GUIDE_PATHS[0]).toBe("/guides");
    expect(GUIDE_PATHS).toContain(guideBase(GUIDES[0].slug));
    expect(GUIDE_PATHS).toHaveLength(GUIDES.length + 1);
  });
});
