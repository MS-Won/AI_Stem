import { LandingView } from "@/components/views/LandingView";
import type { Lang } from "@/lib/i18n";
import { MR_KEY_PATH, mrKeyContent } from "@/lib/mr-key-page";

/** 검색용 랜딩 "MR 키 조절 / 축가 MR 키 낮추기"(/mr-key, /en/mr-key). */
export function MrKeyView({ lang }: { lang: Lang }) {
  const c = mrKeyContent(lang);
  return (
    <LandingView
      lang={lang}
      path={MR_KEY_PATH}
      content={c}
      notes={[
        { title: c.howMuchTitle, items: c.howMuch },
        { title: c.genderTitle, items: c.gender },
      ]}
      startHref="/app"
    />
  );
}
