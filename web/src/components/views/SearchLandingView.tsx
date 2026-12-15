import { LandingView } from "@/components/views/LandingView";
import type { Lang } from "@/lib/i18n";
import { LANDINGS, relatedLinks, startHref, type LandingKey } from "@/lib/landing-pages";

/** 검색용 랜딩 하나(문구는 landing-pages의 문구 파일에서). app/<주소>/page.tsx는 이것만 부른다. */
export function SearchLandingView({ lang, page }: { lang: Lang; page: LandingKey }) {
  const l = LANDINGS[page];
  const c = l.content(lang);
  return (
    <LandingView
      lang={lang}
      path={l.path}
      content={c}
      notes={c.notes}
      startHref={startHref(page, lang)}
      related={relatedLinks(page, lang)}
    />
  );
}
