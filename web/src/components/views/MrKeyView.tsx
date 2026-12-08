import { SearchLandingView } from "@/components/views/SearchLandingView";
import type { Lang } from "@/lib/i18n";

/** 검색용 랜딩 "MR 키 조절 / 축가 MR 키 낮추기"(/mr-key, /en/mr-key). */
export function MrKeyView({ lang }: { lang: Lang }) {
  return <SearchLandingView lang={lang} page="mrKey" />;
}
