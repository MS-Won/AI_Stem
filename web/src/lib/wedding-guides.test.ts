import { describe, expect, it } from "vitest";
import sitemap from "@/app/sitemap";
import robots from "@/app/robots";
import { WEDDING_GUIDES, weddingGuide, weddingGuideMetadata, WEDDING_GUIDE_BASE } from "@/lib/wedding-guides";

describe("축가 안내 글(/wedding/guide/*)", () => {
  it("3편, 주소가 겹치지 않고 /wedding/guide/ 아래", () => {
    expect(WEDDING_GUIDES).toHaveLength(3);
    const slugs = WEDDING_GUIDES.map((g) => g.slug);
    expect(new Set(slugs).size).toBe(3);
    for (const s of slugs) expect(s).toMatch(/^[a-z0-9-]+$/);
    expect(weddingGuide(slugs[0])?.slug).toBe(slugs[0]);
    expect(weddingGuide("없는글")).toBeUndefined();
  });

  it.each(WEDDING_GUIDES.map((g) => [g.slug, g] as const))("%s: 제목·설명 길이, 본문 절 3개 이상, FAQ 4~8개", (_, g) => {
    expect(g.title.length).toBeGreaterThan(8);
    expect(g.title.length).toBeLessThanOrEqual(40);
    expect(g.description.length).toBeGreaterThanOrEqual(50);
    expect(g.description.length).toBeLessThanOrEqual(160);
    expect(g.sections.length).toBeGreaterThanOrEqual(3);
    expect(g.faq.length).toBeGreaterThanOrEqual(4);
    expect(g.faq.length).toBeLessThanOrEqual(8);
    // 제품에 없는 약속을 하지 않는다: 키는 −6~+6, 빠르기는 ±10%만
    const text = JSON.stringify(g);
    expect(text).not.toMatch(/[−-](7|8|9|1\d)키|\+(7|8|9|1\d)키/);
    expect(text).not.toMatch(/±(1[1-9]|[2-9]\d)%/);
  });

  it("sitemap에 목록과 3편이 있고 robots가 막지 않는다", () => {
    const urls = sitemap().map((e) => e.url);
    expect(urls).toContain(`https://ladidalab.com${WEDDING_GUIDE_BASE}`);
    for (const g of WEDDING_GUIDES) expect(urls).toContain(`https://ladidalab.com${WEDDING_GUIDE_BASE}/${g.slug}`);
    const rules = robots().rules;
    const disallow = (Array.isArray(rules) ? rules : [rules]).flatMap((r) => (Array.isArray(r.disallow) ? r.disallow : r.disallow ? [r.disallow] : []));
    for (const d of disallow) expect(`${WEDDING_GUIDE_BASE}/x`.startsWith(d)).toBe(false);
  });

  it("메타: 한국어 전용 canonical, OG", () => {
    const g = WEDDING_GUIDES[0];
    const m = weddingGuideMetadata(g);
    expect(m.alternates).toEqual({ canonical: `${WEDDING_GUIDE_BASE}/${g.slug}` });
    expect(m.description).toBe(g.description);
    expect(m.openGraph).toMatchObject({ locale: "ko_KR", url: `${WEDDING_GUIDE_BASE}/${g.slug}` });
  });
});
