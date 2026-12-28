import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { GUIDE_PATHS, GUIDES, guideBase } from "@/lib/guide-list";
import { guideFile } from "@/lib/guides";
import { localePath } from "@/lib/i18n";
import { PUBLIC_PATHS } from "@/lib/site";

describe("가이드 글", () => {
  it("모든 글은 한국어·영어 본문과 두 언어 페이지가 다 있다(언어 이동이 404가 되지 않게)", () => {
    for (const g of GUIDES) {
      expect(existsSync(guideFile(g.slug, "ko")), `${g.slug} ko`).toBe(true);
      expect(existsSync(guideFile(g.slug, "en")), `${g.slug} en`).toBe(true);
      expect(existsSync(path.join("src", "app", "(ko)", "guides", g.slug, "page.tsx")), `${g.slug} ko page`).toBe(true);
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

  it("영어 가이드 5편(12-06 법무 검토본)이 한/영으로 올라가 있다", () => {
    const slugs = GUIDES.map((g) => g.slug);
    for (const s of [
      "choir-backing-track-from-recording",
      "backing-track-from-existing-song",
      "musical-theatre-backing-tracks",
      "worship-backing-tracks",
      "instrumental-version-copyright",
    ]) {
      expect(slugs, s).toContain(s);
    }
  });

  it("본문 내부 링크는 그 언어의 실제 주소로 간다(한국어 글은 /en 없이, 영어 글은 /en으로)", () => {
    const known = new Set([...PUBLIC_PATHS, ...GUIDE_PATHS]);
    for (const g of GUIDES) {
      for (const lang of ["ko", "en"] as const) {
        const md = readFileSync(guideFile(g.slug, lang), "utf-8");
        // 그림(![..](/guides/..svg))은 언어 주소가 아니라 public 파일이라 따로 검사한다.
        const links = [...md.matchAll(/(!?)\[[^\]]*\]\((\/[^)\s]*)\)/g)].filter((m) => !m[1]).map((m) => m[2]);
        for (const href of links) {
          expect(href, `${g.slug} ${lang} ${href}`).toBe(localePath(href, lang));
          expect(known.has(localePath(href, "ko")), `${g.slug} ${lang} ${href} 없는 주소`).toBe(true);
        }
      }
    }
  });

  it("글마다 도식이 있고, 그림 파일이 public에 있으며, 언어에 맞는 파일(.ko.svg/.en.svg)과 설명(alt)을 쓴다", () => {
    for (const g of GUIDES) {
      for (const lang of ["ko", "en"] as const) {
        const md = readFileSync(guideFile(g.slug, lang), "utf-8");
        const images = [...md.matchAll(/!\[([^\]]*)\]\(([^)\s]+)\)/g)];
        expect(images.length, `${g.slug} ${lang} 도식 없음`).toBeGreaterThan(0);
        for (const [, alt, src] of images) {
          expect(alt.trim().length, `${g.slug} ${lang} ${src} alt 비어 있음`).toBeGreaterThan(10);
          expect(src, `${g.slug} ${lang} ${src}`).toMatch(new RegExp(`^/guides/${g.slug}-\\d+\\.${lang}\\.svg$`));
          expect(existsSync(path.join("public", src)), `${src} 파일 없음`).toBe(true);
        }
      }
    }
  });

  it("글마다 맨 위에 요약 상자(이 글 요약 / In short)가 있다", () => {
    for (const g of GUIDES) {
      for (const lang of ["ko", "en"] as const) {
        const md = readFileSync(guideFile(g.slug, lang), "utf-8");
        const label = lang === "ko" ? "> **이 글 요약**" : "> **In short**";
        expect(md.startsWith(label), `${g.slug} ${lang}`).toBe(true);
      }
    }
  });

  it("12-14: 영어 저작권 가이드는 검색어 그대로의 제목·답이 먼저인 설명·요약 상자", () => {
    const g = GUIDES.find((x) => x.slug === "instrumental-version-copyright")!;
    expect(g.en.title).toBe("Are Instrumentals Copyrighted? Short Answer: Usually, Yes");
    expect(g.en.description.startsWith("Usually, yes.")).toBe(true);
    expect(g.en.description).not.toContain("fine");
    expect(g.ko.title.startsWith("MR에도 저작권이 있을까? 짧은 답: 대부분 있어요")).toBe(true);
    const en = readFileSync(guideFile(g.slug, "en"), "utf-8").replace(/\r\n/g, "\n");
    expect(en.startsWith("> **In short**\n>\n> - **Short answer: usually, yes.**")).toBe(true);
    expect(en).toContain("## Is instrumental music copyright-free?");
    // 12-28 /mr-copyright Q&A를 이 글로 합침(같은 검색어를 두고 두 페이지가 경쟁)
    expect(en).not.toContain("/mr-copyright");
    expect(en).toContain("## Situation by situation: practising, performing, posting online");
    expect(en).toContain("## Frequently asked questions");
    expect(en).toContain("(/en/wedding-mr)");
    expect(en).toContain("(/en/hymn-mr)");
    const ko = readFileSync(guideFile(g.slug, "ko"), "utf-8");
    expect(ko).toContain("**짧은 답: 대부분 있습니다.**");
    expect(ko).not.toContain("/mr-copyright");
    expect(ko).toContain("## 상황별 답: 연습·공연·온라인");
    expect(ko).toContain("## 자주 묻는 질문");
    expect(ko).toContain("(/wedding-mr)");
  });
});
