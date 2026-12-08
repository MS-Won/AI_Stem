import { describe, expect, it } from "vitest";
import sitemap from "@/app/sitemap";
import { DICTS } from "@/lib/dict";
import { langOfPath, localePath } from "@/lib/i18n";
import { DRUM_MR_PATH, DRUM_MR_START, drumMrContent, drumMrFaqJsonLd } from "@/lib/drum-mr-page";
import { pageMetadata } from "@/lib/page-meta";

describe("드럼 연습용 MR 검색용 페이지(/drum-mr)", () => {
  it("한국어 제목·설명·H1에 핵심 검색어가 들어 있다", () => {
    const c = drumMrContent("ko");
    expect(c.title).toContain("드럼 연습용 MR");
    expect(c.title).toContain("드럼");
    expect(c.description).toContain("드럼");
    expect(c.h1).toContain("드럼 연습용 MR");
    const all = JSON.stringify(c);
    for (const k of ["드럼 MR 만들기", "드럼 빼고", "드럼 커버", "드럼리스", "드럼 트랙 분리"]) expect(all).toContain(k);
    expect(drumMrContent("en").title.toLowerCase()).toContain("drumless");
  });

  it("실제로 없는 '드럼만 뺀 한 파일 받기'를 있는 척하지 않는다(트랙별로 받아 합친다고 쓴다)", () => {
    const ko = JSON.stringify(drumMrContent("ko"));
    expect(ko).toContain("음소거");
    expect(ko).toContain("트랙별");
    expect(ko).toContain("한 번에 받는 버튼은 아직 없");
    expect(JSON.stringify(drumMrContent("en"))).toContain("no button yet");
  });

  it("시작 버튼은 악기 분리 업로드 화면으로 간다", () => {
    expect(DRUM_MR_START).toBe("/app?tool=stem");
  });

  it("라이브 녹음 품질 한계와 저작권 문구가 있다", () => {
    const c = drumMrContent("ko");
    expect(c.limits.join(" ")).toContain("라이브");
    expect(c.rights).toContain("권리");
    expect(drumMrContent("en").limits.join(" ").toLowerCase()).toContain("live");
  });

  it("메타: canonical·hreflang·OG", () => {
    const m = pageMetadata("drumMr", "ko");
    expect(m.title).toEqual({ absolute: `${drumMrContent("ko").title} | Ladida Lab` });
    expect(m.description).toBe(drumMrContent("ko").description);
    expect(m.alternates).toEqual({
      canonical: "/drum-mr",
      languages: { ko: "/drum-mr", en: "/en/drum-mr", "x-default": "/en/drum-mr" },
    });
    expect(m.openGraph).toMatchObject({ locale: "ko_KR", url: "/drum-mr" });
    expect(pageMetadata("drumMr", "en").alternates?.canonical).toBe("/en/drum-mr");
  });

  it("두 언어 주소가 있고 sitemap에 들어간다", () => {
    expect(DRUM_MR_PATH).toBe("/drum-mr");
    expect(langOfPath("/drum-mr")).toBe("ko");
    expect(localePath("/drum-mr", "en")).toBe("/en/drum-mr");
    const urls = sitemap().map((e) => e.url);
    expect(urls).toContain("https://ladidalab.com/drum-mr");
    expect(urls).toContain("https://ladidalab.com/en/drum-mr");
  });

  it("FAQ는 5~7개, 두 언어 같은 개수, FAQPage JSON-LD로 나간다", () => {
    const ko = drumMrContent("ko").faq;
    expect(ko.length).toBeGreaterThanOrEqual(5);
    expect(ko.length).toBeLessThanOrEqual(7);
    expect(drumMrContent("en").faq.length).toBe(ko.length);
    const ld = drumMrFaqJsonLd("ko");
    expect(ld["@type"]).toBe("FAQPage");
    expect(ld.mainEntity).toHaveLength(ko.length);
    expect(ld.mainEntity[0]).toEqual({
      "@type": "Question",
      name: ko[0].q,
      acceptedAnswer: { "@type": "Answer", text: ko[0].a },
    });
  });

  it("사용법은 3단계, 영어판에 한글이 없다", () => {
    expect(drumMrContent("ko").steps).toHaveLength(3);
    expect(drumMrContent("en").steps).toHaveLength(3);
    expect(JSON.stringify(drumMrContent("en"))).not.toMatch(/[가-힣]/);
  });

  it("홈과 악기 분리 페이지에서 이 페이지로 가는 문구가 있다", () => {
    expect(DICTS.ko.home.drumLink).toContain("드럼");
    expect(DICTS.en.home.drumLink).toBeTruthy();
    expect(DICTS.ko.stem.drumLink).toContain("드럼");
    expect(DICTS.en.stem.drumLink).toBeTruthy();
  });
});
