import type { Metadata } from "next";
import { dict } from "@/lib/dict";
import { localePath, type Lang } from "@/lib/i18n";
import { SITE_NAME } from "@/lib/site";

export type PageKey = "home" | "voiceCut" | "stem" | "balance" | "terms" | "privacy" | "copyright";

const PATH: Record<PageKey, string> = {
  home: "/",
  voiceCut: "/voice-cut",
  stem: "/stem",
  balance: "/balance",
  terms: "/terms",
  privacy: "/privacy",
  copyright: "/copyright",
};

/** 언어별 제목·설명과 hreflang(같은 페이지의 다른 언어 주소). 영어가 아닌 나라 사람도 영어를 보므로 x-default는 영어. */
export function pageMetadata(page: PageKey, lang: Lang): Metadata {
  const m = dict(lang).meta;
  const [title, description] =
    page === "home"
      ? [m.title, m.description]
      : page === "voiceCut"
        ? [`${m.voiceCutTitle} | ${SITE_NAME}`, m.voiceCutDesc]
        : page === "stem"
          ? [`${m.stemTitle} | ${SITE_NAME}`, m.stemDesc]
          : page === "balance"
            ? [`${m.balanceTitle} | ${SITE_NAME}`, m.balanceDesc]
            : [`${m[page]} | ${SITE_NAME}`, m.description];
  const base = PATH[page];
  const url = localePath(base, lang);
  const en = localePath(base, "en");
  return {
    title: { absolute: title },
    description,
    alternates: { canonical: url, languages: { ko: base, en, "x-default": en } },
    openGraph: { type: "website", locale: lang === "en" ? "en_US" : "ko_KR", siteName: SITE_NAME, title, description, url },
    twitter: { card: "summary_large_image", title, description },
  };
}
