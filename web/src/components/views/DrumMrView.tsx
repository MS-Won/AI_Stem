import { SearchLandingView } from "@/components/views/SearchLandingView";
import type { Lang } from "@/lib/i18n";

/** 검색용 랜딩 "드럼 연습용 MR 만들기 / 드럼 빼고 듣기"(/drum-mr, /en/drum-mr). */
export function DrumMrView({ lang }: { lang: Lang }) {
  return <SearchLandingView lang={lang} page="drumMr" />;
}
