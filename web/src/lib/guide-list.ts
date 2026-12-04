// 가이드(글) 목록. 파일을 읽지 않는 순수 데이터라 어디서나 가져다 쓸 수 있다.
// 글을 하나 늘릴 때: ① 여기 GUIDES에 한 줄 ② content/guides/<slug>.md(한국어)와 content/guides/en/<slug>.md(영어)
// ③ app/guides/<slug>/page.tsx와 app/en/guides/<slug>/page.tsx (두 줄짜리, 기존 글을 복사). 모든 글은 두 언어 모두 있어야 한다(테스트가 확인).

import type { Lang } from "@/lib/i18n";

export type GuideText = { title: string; description: string };
export type Guide = {
  slug: string;
  /** 처음 올린 날(YYYY-MM-DD). */
  date: string;
  ko: GuideText;
  en: GuideText;
};

/** 새 글이 위로 오게 쌓는다. */
export const GUIDES: readonly Guide[] = [
  {
    slug: "choir-mr-sounds-empty",
    date: "2026-12-04",
    ko: {
      title: "합창이 나오는 곡은 왜 MR이 텅 비어 들릴까 — 합창 구간까지 꽉 찬 MR 만들기",
      description:
        "보컬제거로 MR을 만들면 합창·코러스 구간에서 반주까지 같이 빠져 텅 비어 들립니다. 왜 그런지, 그리고 원곡에 있던 반주를 되살려 합창 MR·성가대 MR을 꽉 차게 만드는 방법을 정리했습니다.",
    },
    en: {
      title: "Why Backing Tracks Sound Empty When the Choir Comes In — and How to Fix It",
      description:
        "Vocal removers often strip the accompaniment along with a choir, leaving a hollow backing track. Here is why it happens and how to restore the instruments from the original mix for a full choir backing track.",
    },
  },
];

export const GUIDES_BASE = "/guides";

export function guideBase(slug: string): string {
  return `${GUIDES_BASE}/${slug}`;
}

/** 한국어 기준 주소(목록 + 글마다). sitemap에 싣는다. */
export const GUIDE_PATHS: readonly string[] = [GUIDES_BASE, ...GUIDES.map((g) => guideBase(g.slug))];

export function findGuide(slug: string): Guide | undefined {
  return GUIDES.find((g) => g.slug === slug);
}

export function guideText(g: Guide, lang: Lang): GuideText {
  return g[lang];
}
