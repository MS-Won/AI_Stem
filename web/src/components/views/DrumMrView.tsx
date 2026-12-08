import { LandingView } from "@/components/views/LandingView";
import { DRUM_MR_PATH, DRUM_MR_START, drumMrContent } from "@/lib/drum-mr-page";
import type { Lang } from "@/lib/i18n";

/** 검색용 랜딩 "드럼 연습용 MR 만들기 / 드럼 빼고 듣기"(/drum-mr, /en/drum-mr). */
export function DrumMrView({ lang }: { lang: Lang }) {
  const c = drumMrContent(lang);
  return (
    <LandingView
      lang={lang}
      path={DRUM_MR_PATH}
      content={c}
      notes={[
        { title: c.tipsTitle, items: c.tips },
        { title: c.limitsTitle, items: c.limits },
      ]}
      startHref={DRUM_MR_START}
    />
  );
}
