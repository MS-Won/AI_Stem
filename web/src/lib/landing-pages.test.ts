import { inlineLinks } from "@/lib/inline-links";
import { describe, expect, it } from "vitest";
import sitemap from "@/app/sitemap";
import { DICTS } from "@/lib/dict";
import { langOfPath, localePath } from "@/lib/i18n";
import { LANDINGS, LANDING_KEYS, startHref, NEW_LANDING_KEYS, footerLandingLinks, homeLandingLinks, relatedLinks, type LandingKey } from "@/lib/landing-pages";
import { faqJsonLd } from "@/lib/landing-page";
import { pageMetadata } from "@/lib/page-meta";
import { LANDING_EXTRA, LANDING_UPDATED } from "@/lib/landing-extra";

const all = (k: LandingKey, lang: "ko" | "en" = "ko") => JSON.stringify(LANDINGS[k].content(lang));

describe("검색용 페이지 4개(/wedding-mr, /bass-extract, /mr-meaning, /hymn-mr) 공통", () => {
  it.each(NEW_LANDING_KEYS)("%s: 두 언어 주소·sitemap·메타(canonical·hreflang·OG)", (k) => {
    const { path } = LANDINGS[k];
    expect(langOfPath(path)).toBe("ko");
    expect(localePath(path, "en")).toBe(`/en${path}`);
    const urls = sitemap().map((e) => e.url);
    expect(urls).toContain(`https://ladidalab.com${path}`);
    expect(urls).toContain(`https://ladidalab.com/en${path}`);
    const m = pageMetadata(k, "ko");
    expect(m.title).toEqual({ absolute: `${LANDINGS[k].content("ko").title} | Ladida Lab` });
    expect(m.description).toBe(LANDINGS[k].content("ko").description);
    expect(m.alternates).toEqual({ canonical: path, languages: { ko: path, en: `/en${path}`, "x-default": `/en${path}` } });
    expect(m.openGraph).toMatchObject({ locale: "ko_KR", url: path });
    expect(pageMetadata(k, "en").alternates?.canonical).toBe(`/en${path}`);
  });

  it.each(NEW_LANDING_KEYS)("%s: FAQ 5~9개, 두 언어 같은 개수, FAQPage JSON-LD", (k) => {
    const ko = LANDINGS[k].content("ko").faq;
    expect(ko.length).toBeGreaterThanOrEqual(5);
    expect(ko.length).toBeLessThanOrEqual(9);
    expect(LANDINGS[k].content("en").faq.length).toBe(ko.length);
    const ld = faqJsonLd(ko, "ko");
    expect(ld["@type"]).toBe("FAQPage");
    expect(ld.mainEntity).toHaveLength(ko.length);
  });

  it.each(NEW_LANDING_KEYS)("%s: 3단계, 영어판에 한글 없음, 저작권 한 줄은 /copyright로", (k) => {
    for (const lang of ["ko", "en"] as const) {
      const c = LANDINGS[k].content(lang);
      expect(c.steps).toHaveLength(3);
      expect(c.rightsHref).toBe("/copyright");
      expect(c.rights.length).toBeGreaterThan(20);
    }
    expect(all(k, "en")).not.toMatch(/[가-힣]/);
  });

  it.each(NEW_LANDING_KEYS)("%s: 관련 페이지 링크가 있고 모두 실제 공개 주소다", (k) => {
    const sm = new Set(sitemap().map((e) => e.url));
    for (const lang of ["ko", "en"] as const) {
      const links = relatedLinks(k, lang);
      expect(links.length).toBeGreaterThanOrEqual(2);
      for (const l of links) {
        expect(sm.has(`https://ladidalab.com${l.href}`)).toBe(true);
        expect(l.label.length).toBeGreaterThan(3);
      }
      for (const n of LANDINGS[k].content(lang).notes) {
        if (n.link) expect(sm.has(`https://ladidalab.com${localePath(n.link.href, lang)}`)).toBe(true);
        for (const href of n.items.flatMap(inlineLinks)) expect(sm.has(`https://ladidalab.com${localePath(href, lang)}`)).toBe(true);
      }
    }
  });

  it("얇은 복붙이 아니다: 새 페이지의 FAQ 질문·제목·설명은 다른 검색용 페이지와 겹치지 않는다", () => {
    for (const lang of ["ko", "en"] as const) {
      for (const k of NEW_LANDING_KEYS) {
        const mine = LANDINGS[k].content(lang);
        for (const other of LANDING_KEYS.filter((o) => o !== k)) {
          const o = LANDINGS[other].content(lang);
          expect(o.title).not.toBe(mine.title);
          expect(o.description).not.toBe(mine.description);
          const oq = new Set(o.faq.map((f) => f.q));
          for (const f of mine.faq) expect(oq.has(f.q), `${k}/${lang}: "${f.q}"가 ${other}와 겹침`).toBe(false);
        }
      }
    }
  });

  it("홈 하단 '더 알아보기'에 검색용 페이지가 모두 있다", () => {
    expect(DICTS.ko.home.moreTitle).toBeTruthy();
    expect(DICTS.en.home.moreTitle).toBeTruthy();
    const ko = homeLandingLinks("ko").map((l) => l.href);
    for (const k of LANDING_KEYS) expect(ko).toContain(LANDINGS[k].path);
    expect(homeLandingLinks("en").map((l) => l.href)).toContain("/en/wedding-mr");
  });
});

describe("페이지별 내용", () => {
  it("축가 MR: 검색어, 준비 순서(USB·리허설), 키는 /mr-key 한 단락+링크", () => {
    const c = LANDINGS.weddingMr.content("ko");
    expect(LANDINGS.weddingMr.path).toBe("/wedding-mr");
    expect(c.title).toContain("축가 MR");
    for (const w of ["축가 MR 만들기", "축가 MR 준비", "USB", "리허설"]) expect(all("weddingMr")).toContain(w);
    expect(c.notes.some((n) => n.link?.href === "/mr-key")).toBe(true);
    expect(LANDINGS.weddingMr.content("en").title.toLowerCase()).toContain("wedding");
    expect(startHref("weddingMr", "en")).toBe("/app");
  });

  it("베이스 추출: 4트랙 솔로·받기, 악보는 만들지 않는다고 밝힌다, 시작은 악기 분리", () => {
    expect(LANDINGS.bassExtract.path).toBe("/bass-extract");
    expect(LANDINGS.bassExtract.content("ko").title).toContain("베이스 추출");
    const ko = all("bassExtract");
    for (const w of ["음원 베이스 추출", "솔로", "베이스 · MP3", "음소거"]) expect(ko).toContain(w);
    expect(ko).toContain("악보는 만들지 않");
    expect(all("bassExtract", "en").toLowerCase()).toContain("sheet music");
    expect(LANDINGS.bassExtract.start).toBe("/app?tool=stem");
  });

  it("MR 뜻 정리: MR·AR·보컬 제거·Stem, 'MR 제거'는 보컬 제거", () => {
    expect(LANDINGS.mrMeaning.path).toBe("/mr-meaning");
    const ko = all("mrMeaning");
    for (const w of ["MR 제거", "노래방 MR", "AR", "스템 분리", "보컬 제거"]) expect(ko).toContain(w);
    expect(LANDINGS.mrMeaning.content("ko").title).toContain("뜻");
    // 12-14 검색 전략: 'AR MR 차이'를 제목에, 설명 첫 문장이 바로 답
    expect(LANDINGS.mrMeaning.content("ko").title).toContain("AR MR 차이");
    // 미색인 페이지로 가는 문장 속 링크(12-14 전략 3절)
    for (const lang of ["ko", "en"] as const) {
      const hrefs = LANDINGS.mrMeaning.content(lang).notes.flatMap((n) => n.items.flatMap(inlineLinks));
      for (const h of ["/wedding-mr", "/hymn-mr", "/drum-mr"]) expect(hrefs).toContain(h);
    }
    expect(LANDINGS.mrMeaning.content("ko").description.startsWith("MR은 노래(목소리)를 뺀 반주")).toBe(true);
  });

  it("성가 MR: 가톨릭 성가·복음성가, 공식 반주 먼저, 공개 영상 권리 주의, 유튜브 주소로는 못 만든다", () => {
    expect(LANDINGS.hymnMr.path).toBe("/hymn-mr");
    const ko = all("hymnMr");
    for (const w of ["가톨릭 성가", "복음성가", "공식 반주", "영상"]) expect(ko).toContain(w);
    expect(ko).toContain("유튜브 주소");
    expect(LANDINGS.hymnMr.content("ko").title).toContain("성가 MR");
  });
});

describe("MR·반주 저작권 Q&A(/mr-copyright, 12-12)", () => {
  const k = "mrCopyright" as const;

  it("두 언어 주소·sitemap·메타", () => {
    expect(LANDINGS[k].path).toBe("/mr-copyright");
    const urls = sitemap().map((e) => e.url);
    expect(urls).toContain("https://ladidalab.com/mr-copyright");
    expect(urls).toContain("https://ladidalab.com/en/mr-copyright");
    expect(pageMetadata(k, "en").alternates?.canonical).toBe("/en/mr-copyright");
  });

  it("12-14 역할 분담: 일반 질문(저작권 있나?)은 가이드, Q&A는 상황별(결혼식·교회·유튜브·라이브 방송)", () => {
    const en = LANDINGS[k].content("en");
    const ko = LANDINGS[k].content("ko");
    const qs = en.faq.map((f) => f.q.toLowerCase());
    expect(en.title).toBe("Backing Track Copyright Q&A: Weddings, Church, YouTube Covers");
    expect(qs).not.toContain("are instrumental versions of songs copyrighted?");
    expect(qs).not.toContain("is instrumental music copyright free?");
    expect(qs[0]).toContain("livestream");
    expect(qs.some((q) => q.includes("youtube"))).toBe(true);
    expect(ko.title.startsWith("유튜브·축가·예배 MR 저작권 Q&A")).toBe(true);
    expect(ko.faq[0].q).toContain("라이브 방송");
    expect(ko.faq.some((f) => f.q.includes("노래방"))).toBe(true);
    expect(ko.faq.map((f) => f.q)).not.toContain("노래의 반주(Inst.) 버전에도 저작권이 있나요?");
    // 직접 녹음한 반주도 곡의 권리는 남는다(법무팀 12-14)
    expect(en.faq[0].a).toContain("the song itself is still protected");
  });

  it("FAQ 10~12개, 두 언어 같은 개수, 영어판에 한글 없음, 법률 자문 아님을 밝힌다", () => {
    const ko = LANDINGS[k].content("ko");
    const en = LANDINGS[k].content("en");
    expect(ko.faq.length).toBeGreaterThanOrEqual(10);
    expect(ko.faq.length).toBeLessThanOrEqual(12);
    expect(en.faq.length).toBe(ko.faq.length);
    expect(ko.steps).toHaveLength(3);
    expect(all(k, "en")).not.toMatch(/[가-힣]/);
    expect(ko.lead + ko.rights).toContain("법률 자문이 아닙니다");
    expect(en.lead + en.rights).toContain("not legal advice");
    expect(ko.rightsHref).toBe("/copyright");
  });

  it("다른 검색용 페이지와 FAQ 질문·제목이 겹치지 않고, 관련 링크는 실제 주소", () => {
    const sm = new Set(sitemap().map((e) => e.url));
    for (const lang of ["ko", "en"] as const) {
      const mine = LANDINGS[k].content(lang);
      for (const o of LANDING_KEYS.filter((x) => x !== k)) {
        const other = LANDINGS[o].content(lang);
        expect(other.title).not.toBe(mine.title);
        for (const f of mine.faq) expect(other.faq.map((x) => x.q)).not.toContain(f.q);
      }
      for (const l of relatedLinks(k, lang)) expect(sm.has(`https://ladidalab.com${l.href}`)).toBe(true);
    }
  });
});

describe("미색인 12개 보강(12-12): 페이지마다 고유 절·질문, 사이트 전체 하단 링크, 수정일", () => {
  const BOOSTED: LandingKey[] = ["weddingMr", "mrMeaning", "hymnMr", "bassExtract", "drumMr", "mrKey"];

  it.each(BOOSTED)("%s: 덧붙임 절 2개·질문 2개가 두 언어 모두 들어가고, 영어판에 한글이 없다", (k) => {
    for (const lang of ["ko", "en"] as const) {
      const c = LANDINGS[k].content(lang);
      const x = LANDING_EXTRA[k][lang];
      for (const n of x.notes) expect(c.notes.map((m) => m.title)).toContain(n.title);
      for (const f of x.faq) expect(c.faq.map((g) => g.q)).toContain(f.q);
      expect(x.notes.length).toBeGreaterThanOrEqual(2);
      expect(x.faq.length).toBeGreaterThanOrEqual(2);
      if (lang === "en") expect(JSON.stringify(x)).not.toMatch(/[가-힣]/);
    }
  });

  it("모든 검색용 페이지의 절 제목·질문은 다른 페이지와 겹치지 않는다", () => {
    for (const lang of ["ko", "en"] as const) {
      const seen = new Map<string, LandingKey>();
      for (const k of LANDING_KEYS) {
        const c = LANDINGS[k].content(lang);
        for (const s of [...c.notes.map((n) => n.title), ...c.faq.map((f) => f.q)]) {
          expect(seen.get(s), `${lang}: "${s}" ${k}와 ${seen.get(s)} 겹침`).toBeUndefined();
          seen.set(s, k);
        }
      }
    }
  });

  it("사이트 하단 링크 묶음에 검색용 페이지가 모두 있다", () => {
    for (const lang of ["ko", "en"] as const) {
      const hrefs = footerLandingLinks(lang).map((l) => l.href);
      for (const k of LANDING_KEYS) expect(hrefs).toContain(localePath(LANDINGS[k].path, lang));
    }
  });

  it("sitemap의 검색용 페이지에 수정일이 붙는다", () => {
    const row = sitemap().find((r) => r.url.endsWith("/wedding-mr"));
    expect(String(row?.lastModified)).toContain(LANDING_UPDATED);
  });
});

describe("축가 MR 페이지 → 축가 화면(12-16)", () => {
  it("한국어 시작 버튼은 /wedding/make, 영어는 /app", () => {
    expect(startHref("weddingMr", "ko")).toBe("/wedding/make");
    expect(startHref("weddingMr", "en")).toBe("/app");
    expect(startHref("mrKey", "ko")).toBe("/app");
  });
  it("한국어 문구가 지금 축가 화면 기능과 맞다", () => {
    const c = LANDINGS.weddingMr.content("ko");
    const all = JSON.stringify(c);
    expect(all).not.toContain("아직 없습니다");
    expect(all).toContain("페이드");
    expect(all).toContain("빠르기");
    expect(all).toContain("연습용 MR");
  });
});
