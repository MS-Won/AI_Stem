import type { Metadata } from "next";
import { dict } from "@/lib/dict";
import { localePath, type Lang } from "@/lib/i18n";
import { guideBase, guideText, type Guide } from "@/lib/guide-list";
import { LANDINGS, type LandingKey } from "@/lib/landing-pages";
import { NOINDEX_PATHS, SITE_NAME } from "@/lib/site";

export type PageKey = "home" | "voiceCut" | "stem" | "score" | "balance" | LandingKey | "guides" | "terms" | "privacy" | "copyright";

const PATH: Record<PageKey, string> = {
  home: "/",
  voiceCut: "/voice-cut",
  stem: "/stem",
  score: "/score",
  balance: "/balance",
  mrKey: "/mr-key",
  drumMr: "/drum-mr",
  weddingMr: "/wedding-mr",
  bassExtract: "/bass-extract",
  mrMeaning: "/mr-meaning",
  hymnMr: "/hymn-mr",
  guides: "/guides",
  terms: "/terms",
  privacy: "/privacy",
  copyright: "/copyright",
};

/** 검색에 나올 필요 없는 화면(로그인·작업 화면): 색인 제외, 링크는 따라가게. 루트의 홈 대표 주소를 물려받지 않도록 자기 제목만 둔다. */
export function privateMetadata(title: string): Metadata {
  return { title, robots: { index: false, follow: true } };
}

/** 언어별 제목·설명과 hreflang(같은 페이지의 다른 언어 주소). 영어가 아닌 나라 사람도 영어를 보므로 x-default는 영어. */
export function pageMetadata(page: PageKey, lang: Lang): Metadata {
  const m = dict(lang).meta;
  const landing = page in LANDINGS ? LANDINGS[page as LandingKey].content(lang) : null;
  const [title, description] = landing
    ? [`${landing.title} | ${SITE_NAME}`, landing.description]
    : page === "home"
      ? [m.title, m.description]
      : page === "voiceCut"
        ? [`${m.voiceCutTitle} | ${SITE_NAME}`, m.voiceCutDesc]
        : page === "stem"
          ? [`${m.stemTitle} | ${SITE_NAME}`, m.stemDesc]
          : page === "score"
          ? [`${m.scoreTitle} | ${SITE_NAME}`, m.scoreDesc]
          : page === "balance"
            ? [`${m.balanceTitle} | ${SITE_NAME}`, m.balanceDesc]
            : page === "guides"
              ? [`${m.guidesTitle} | ${SITE_NAME}`, m.guidesDesc]
              : [`${m[page as "terms" | "privacy" | "copyright"]} | ${SITE_NAME}`, m.description];
  const base = PATH[page];
  const url = localePath(base, lang);
  const en = localePath(base, "en");
  return {
    title: { absolute: title },
    description,
    ...(NOINDEX_PATHS.includes(base) ? { robots: { index: false, follow: true } } : {}),
    alternates: { canonical: url, languages: { ko: base, en, "x-default": en } },
    openGraph: { type: "website", locale: lang === "en" ? "en_US" : "ko_KR", siteName: SITE_NAME, title, description, url },
    twitter: { card: "summary_large_image", title, description },
  };
}

/** 가이드 글 하나의 제목·설명·hreflang. 글은 언제나 두 언어로 있다. */
export function guideMetadata(g: Guide, lang: Lang): Metadata {
  const { title, description } = guideText(g, lang);
  const base = guideBase(g.slug);
  const url = localePath(base, lang);
  const en = localePath(base, "en");
  const full = `${title} | ${SITE_NAME}`;
  return {
    title: { absolute: full },
    description,
    alternates: { canonical: url, languages: { ko: base, en, "x-default": en } },
    openGraph: {
      type: "article",
      locale: lang === "en" ? "en_US" : "ko_KR",
      siteName: SITE_NAME,
      title: full,
      description,
      url,
      publishedTime: g.date,
    },
    twitter: { card: "summary_large_image", title: full, description },
  };
}
