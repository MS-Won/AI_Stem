// 검색용 랜딩 페이지(/mr-key, /drum-mr …)가 함께 쓰는 문구 틀과 FAQPage 구조화 데이터.
import type { Lang } from "@/lib/i18n";

export type Faq = { q: string; a: string };

/** 모든 검색용 랜딩에 공통인 문구. 페이지마다 다른 덧붙임 절은 각 페이지 파일이 따로 갖는다. */
export type LandingContent = {
  title: string;
  description: string;
  eyebrow: string;
  h1: string;
  lead: string;
  cta: string;
  ctaNote: string;
  stepsTitle: string;
  steps: { title: string; text: string }[];
  whyTitle: string;
  why: { title: string; text: string }[];
  faqTitle: string;
  faq: Faq[];
  rights: string;
  rightsLink: string;
  bottomTitle: string;
};

/** 화면에 목록으로 나가는 덧붙임 절(제목 + 문장들). */
export type LandingNote = { title: string; items: string[] };

/** 검색 결과에 질문·답이 펼쳐질 수 있게 FAQPage 구조화 데이터. 화면의 FAQ와 같은 데이터에서 만든다. */
export function faqJsonLd(faq: Faq[], lang: Lang) {
  return {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    inLanguage: lang,
    mainEntity: faq.map((f) => ({
      "@type": "Question",
      name: f.q,
      acceptedAnswer: { "@type": "Answer", text: f.a },
    })),
  };
}
