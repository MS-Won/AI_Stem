// 검색용 랜딩 페이지 모음. 페이지 하나를 늘릴 때: ① <이름>-page.ts 문구 파일 ② 여기 LANDINGS에 한 줄
// ③ app/<주소>/page.tsx와 app/en/<주소>/page.tsx(두 줄짜리) ④ i18n LOCALIZED_PATHS·site PUBLIC_PATHS에 주소. 테스트가 메타·sitemap을 확인한다.
import { bassExtractContent, BASS_EXTRACT_PATH } from "@/lib/bass-extract-page";
import { DRUM_MR_PATH, DRUM_MR_START, drumMrContent } from "@/lib/drum-mr-page";
import { findGuide, guideText } from "@/lib/guide-list";
import { hymnMrContent, HYMN_MR_PATH } from "@/lib/hymn-mr-page";
import { localePath, type Lang } from "@/lib/i18n";
import type { LandingPageContent } from "@/lib/landing-page";
import { LANDING_EXTRA } from "@/lib/landing-extra";
import { mrKeyContent, MR_KEY_PATH } from "@/lib/mr-key-page";
import { mrCopyrightContent, MR_COPYRIGHT_PATH } from "@/lib/mr-copyright-page";
import { mrMeaningContent, MR_MEANING_PATH } from "@/lib/mr-meaning-page";
import { weddingMrContent, WEDDING_MR_PATH } from "@/lib/wedding-mr-page";

export type LandingKey = "mrKey" | "drumMr" | "weddingMr" | "bassExtract" | "mrMeaning" | "hymnMr" | "mrCopyright";

type Landing = {
  /** 한국어 기준 주소. */
  path: string;
  /** 시작 버튼이 가는 곳. 언어마다 다르면 { ko, en }. */
  start: string | Record<Lang, string>;
  content: (lang: Lang) => LandingPageContent;
  /** 다른 페이지에서 이 페이지로 거는 짧은 링크 글. */
  label: Record<Lang, string>;
};

const BASE_LANDINGS: Record<LandingKey, Landing> = {
  mrKey: {
    path: MR_KEY_PATH,
    start: "/app",
    content: (lang) => {
      const c = mrKeyContent(lang);
      return {
        ...c,
        notes: [
          { title: c.howMuchTitle, items: c.howMuch },
          { title: c.genderTitle, items: c.gender },
        ],
        related: ["/wedding-mr", "/hymn-mr"],
      };
    },
    label: { ko: "MR 키 조절 · 축가 MR 키 낮추기", en: "Change the key of a backing track" },
  },
  drumMr: {
    path: DRUM_MR_PATH,
    start: DRUM_MR_START,
    content: (lang) => {
      const c = drumMrContent(lang);
      return {
        ...c,
        notes: [
          { title: c.tipsTitle, items: c.tips },
          { title: c.limitsTitle, items: c.limits },
        ],
        related: ["/bass-extract", "/stem"],
      };
    },
    label: { ko: "드럼 연습용 MR — 드럼만 빼고 듣기", en: "Drumless practice tracks" },
  },
  weddingMr: {
    path: WEDDING_MR_PATH,
    start: { ko: "/wedding/make", en: "/app" }, // 한국어는 축가 전용 화면(12-16)
    content: weddingMrContent,
    label: { ko: "축가 MR 구하는 법과 준비 순서", en: "Wedding song backing tracks" },
  },
  bassExtract: {
    path: BASS_EXTRACT_PATH,
    start: "/app?tool=stem",
    content: bassExtractContent,
    label: { ko: "노래에서 베이스만 추출하기", en: "Isolate the bass from a song" },
  },
  mrMeaning: {
    path: MR_MEANING_PATH,
    start: "/app",
    content: mrMeaningContent,
    label: { ko: "MR·AR·보컬 제거·Stem 뜻 정리", en: "MR, AR, instrumental and stems explained" },
  },
  hymnMr: {
    path: HYMN_MR_PATH,
    start: "/app",
    content: hymnMrContent,
    label: { ko: "성가 MR이 없을 때 — 가톨릭 성가·복음성가", en: "Hymn backing tracks" },
  },
  mrCopyright: {
    path: MR_COPYRIGHT_PATH,
    start: "/app",
    content: mrCopyrightContent,
    label: { ko: "MR·반주 저작권 Q&A", en: "Instrumental copyright Q&A" },
  },
};

/** 페이지마다 고유 절·질문(landing-extra)을 문구 뒤에 붙인 최종 모음. */
export const LANDINGS = Object.fromEntries(
  Object.entries(BASE_LANDINGS).map(([k, l]) => [
    k,
    {
      ...l,
      content: (lang: Lang) => {
        const c = l.content(lang);
        const x = LANDING_EXTRA[k]?.[lang];
        return x ? { ...c, notes: [...c.notes, ...x.notes], faq: [...c.faq, ...x.faq] } : c;
      },
    },
  ]),
) as Record<LandingKey, Landing>;

export const LANDING_KEYS = Object.keys(LANDINGS) as LandingKey[];
export const NEW_LANDING_KEYS: LandingKey[] = ["weddingMr", "bassExtract", "mrMeaning", "hymnMr"];

export type RelatedLink = { href: string; label: string };

const OTHER_LABELS: Record<string, Record<Lang, string>> = {
  "/voice-cut": { ko: "보컬제거 · MR 만들기", en: "Vocal remover · make an instrumental" },
  "/stem": { ko: "악기 분리(Stem) — 5트랙으로 나누기", en: "Stem separation — split into 5 tracks" },
};

/** 한국어 기준 주소 → 언어별 링크(검색용 페이지·가이드·기능 페이지). 모르는 주소는 오류로 알린다. */
function linkFor(path: string, lang: Lang): RelatedLink {
  const landing = LANDING_KEYS.map((k) => LANDINGS[k]).find((l) => l.path === path);
  const guide = path.startsWith("/guides/") ? findGuide(path.slice("/guides/".length)) : undefined;
  const label = landing?.label[lang] ?? (guide ? guideText(guide, lang).title : OTHER_LABELS[path]?.[lang]);
  if (!label) throw new Error(`관련 페이지 이름이 없습니다: ${path}`);
  return { href: localePath(path, lang), label };
}

/** 페이지 아래 '더 알아보기'에 거는 관련 페이지. */
export function startHref(key: LandingKey, lang: Lang): string {
  const st = LANDINGS[key].start;
  return typeof st === "string" ? st : st[lang];
}

export function relatedLinks(key: LandingKey, lang: Lang): RelatedLink[] {
  return LANDINGS[key].content(lang).related.map((p) => linkFor(p, lang));
}

/** 홈 하단 '더 알아보기' 묶음: 검색용 페이지 전부. */
export function homeLandingLinks(lang: Lang): RelatedLink[] {
  return LANDING_KEYS.map((k) => linkFor(LANDINGS[k].path, lang));
}

/** 사이트 하단(모든 페이지)에 거는 검색용 페이지 링크. 짧은 이름을 쓴다. */
export function footerLandingLinks(lang: Lang): RelatedLink[] {
  return LANDING_KEYS.map((k) => ({ href: localePath(LANDINGS[k].path, lang), label: LANDINGS[k].label[lang] }));
}
