import { WEDDING_GUIDES } from "@/lib/wedding-guides";
import { describe, expect, it } from "vitest";
import robots from "@/app/robots";
import { GUIDE_PATHS } from "@/lib/guide-list";
import sitemap from "@/app/sitemap";
import { NAVER_SITE_VERIFICATION, NOINDEX_PATHS, PUBLIC_PATHS, SITE_KEYWORDS, SITE_NAME, SITE_TITLE, siteUrl } from "@/lib/site";

describe("검색 노출 기본", () => {
  it("사이트 주소는 환경변수가 없으면 ladidalab.com", () => {
    expect(siteUrl({})).toBe("https://ladidalab.com");
    expect(siteUrl({ NEXT_PUBLIC_SITE_URL: "https://example.com/" })).toBe("https://example.com");
  });

  it("서비스 이름은 Ladida Lab(대표 확정 2026-12-03)", () => {
    expect(SITE_NAME).toBe("Ladida Lab");
    expect(SITE_TITLE.endsWith("| Ladida Lab")).toBe(true);
    expect(SITE_KEYWORDS).toContain("Ladida Lab");
  });

  it("메인 키워드는 보컬제거, 서브로 합창 MR", () => {
    expect(SITE_KEYWORDS[0]).toBe("보컬제거");
    expect(SITE_KEYWORDS).toContain("합창 MR");
  });

  it("sitemap은 공개 페이지를 한국어·영어 두 주소로 담는다", () => {
    const entries = sitemap();
    const urls = entries.map((e) => e.url);
    expect(urls).toContain("https://ladidalab.com/");
    expect(urls).toContain("https://ladidalab.com/en");
    // 12-28 얇은 페이지(준비 중·짧은 도구 소개)는 검색 제외라 sitemap에서도 뺀다
    expect(urls).not.toContain("https://ladidalab.com/voice-cut");
    expect(urls).not.toContain("https://ladidalab.com/en/balance");
    expect(urls).not.toContain("https://ladidalab.com/stem");
    expect(urls).not.toContain("https://ladidalab.com/mr-copyright");
    expect(urls).toHaveLength((PUBLIC_PATHS.length - NOINDEX_PATHS.length + GUIDE_PATHS.length) * 2 + 1 + 1 + WEDDING_GUIDES.length); // + 한국어 전용 /wedding, /wedding/guide 목록과 글
    expect(urls).toContain("https://ladidalab.com/wedding");
    expect(urls.some((u) => u.includes("/wedding/make"))).toBe(false);
    expect(urls).toContain("https://ladidalab.com/guides");
    expect(urls).toContain("https://ladidalab.com/en/guides/choir-mr-sounds-empty");
    expect(urls).toContain("https://ladidalab.com/guides/instrumental-version-copyright");
    expect(urls).toContain("https://ladidalab.com/en/guides/worship-backing-tracks");
    expect(urls.some((u) => u.includes("/app") || u.includes("/admin"))).toBe(false);
    const vc = entries.find((e) => e.url === "https://ladidalab.com/mr-key");
    expect(vc?.alternates?.languages).toEqual({
      ko: "https://ladidalab.com/mr-key",
      en: "https://ladidalab.com/en/mr-key",
    });
  });

  it("robots는 개인 작업·관리 화면을 막고 sitemap을 알린다", () => {
    const r = robots();
    const rule = Array.isArray(r.rules) ? r.rules[0] : r.rules;
    expect(rule.allow).toBe("/");
    expect(rule.disallow).toEqual(expect.arrayContaining(["/app/", "/admin", "/auth/"]));
    expect(r.sitemap).toBe("https://ladidalab.com/sitemap.xml");
  });

  it("네이버 서치어드바이저 소유 확인 값", () => {
    expect(NAVER_SITE_VERIFICATION).toBe("93214f8700a510bf0630deb7abf876e43b1d1326");
  });
});
