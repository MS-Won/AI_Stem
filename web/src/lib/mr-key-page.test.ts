import { describe, expect, it } from "vitest";
import sitemap from "@/app/sitemap";
import { DICTS } from "@/lib/dict";
import { langOfPath, localePath } from "@/lib/i18n";
import { MR_KEY_PATH, mrKeyContent, mrKeyFaqJsonLd } from "@/lib/mr-key-page";
import { pageMetadata } from "@/lib/page-meta";

describe("MR 키 조절 검색용 페이지(/mr-key)", () => {
  it("한국어 제목·설명·H1에 핵심 검색어가 들어 있다", () => {
    const c = mrKeyContent("ko");
    expect(c.title).toContain("MR 키 조절");
    expect(c.title).toContain("키 낮추기");
    expect(c.description).toContain("MR");
    expect(c.description).toContain("키");
    expect(c.h1).toContain("MR 키 조절");
  });

  it("메타: canonical·hreflang·OG", () => {
    const m = pageMetadata("mrKey", "ko");
    expect(m.title).toEqual({ absolute: `${mrKeyContent("ko").title} | Ladida Lab` });
    expect(m.alternates).toEqual({
      canonical: "/mr-key",
      languages: { ko: "/mr-key", en: "/en/mr-key", "x-default": "/en/mr-key" },
    });
    expect(m.openGraph).toMatchObject({ locale: "ko_KR", url: "/mr-key" });
    const en = pageMetadata("mrKey", "en");
    expect(en.alternates?.canonical).toBe("/en/mr-key");
  });

  it("두 언어 주소가 있다", () => {
    expect(MR_KEY_PATH).toBe("/mr-key");
    expect(langOfPath("/mr-key")).toBe("ko");
    expect(localePath("/mr-key", "en")).toBe("/en/mr-key");
  });

  it("sitemap에 한국어·영어 주소로 들어간다", () => {
    const urls = sitemap().map((e) => e.url);
    expect(urls).toContain("https://ladidalab.com/mr-key");
    expect(urls).toContain("https://ladidalab.com/en/mr-key");
  });

  it("FAQ는 5~7개, 두 언어 같은 개수, FAQPage JSON-LD로 나간다", () => {
    const ko = mrKeyContent("ko").faq;
    expect(ko.length).toBeGreaterThanOrEqual(5);
    expect(ko.length).toBeLessThanOrEqual(7);
    expect(mrKeyContent("en").faq.length).toBe(ko.length);
    const ld = mrKeyFaqJsonLd("ko");
    expect(ld["@type"]).toBe("FAQPage");
    expect(ld.mainEntity).toHaveLength(ko.length);
    expect(ld.mainEntity[0]).toEqual({
      "@type": "Question",
      name: ko[0].q,
      acceptedAnswer: { "@type": "Answer", text: ko[0].a },
    });
  });

  it("사용법은 3단계, 영어판에 한글이 없다", () => {
    expect(mrKeyContent("ko").steps).toHaveLength(3);
    expect(mrKeyContent("en").steps).toHaveLength(3);
    expect(JSON.stringify(mrKeyContent("en"))).not.toMatch(/[가-힣]/);
  });

  it("홈과 결과 화면 키 조절 영역에서 이 페이지로 가는 문구가 있다", () => {
    expect(DICTS.ko.home.keyLink).toContain("키");
    expect(DICTS.ko.keyChange.guide).toBeTruthy();
    expect(DICTS.en.home.keyLink).toBeTruthy();
  });
});
