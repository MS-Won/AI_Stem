import Link from "next/link";
import { dict } from "@/lib/dict";
import { localePath, type Lang } from "@/lib/i18n";
import { LEGAL_DOCS } from "@/lib/legal";
import { footerLandingLinks } from "@/lib/landing-pages";

/** 사이트 하단: Beta 문서 링크와 분리 모델 출처 표기 (engine/MODELS.md, UVR의 크레딧 요청). */
export function ModelCredits({ lang }: { lang: Lang }) {
  const t = dict(lang).footer;
  return (
    <footer lang={lang} className="mx-auto flex w-full max-w-[1120px] flex-col gap-2 px-4 pb-10 text-xs text-ink-dimmer sm:px-8">
      <nav aria-label={lang === "en" ? "Guides by task" : "용도별 안내"} className="flex flex-wrap gap-x-4 gap-y-1">
        {footerLandingLinks(lang).map((l) => (
          <Link key={l.href} href={l.href} className="text-ink-dim underline-offset-2 hover:underline">
            {l.label}
          </Link>
        ))}
      </nav>
      <nav className="flex flex-wrap gap-x-4 gap-y-1">
        <Link href={localePath("/guides", lang)} className="text-ink-dim underline-offset-2 hover:underline">
          {t.guides}
        </Link>
        {LEGAL_DOCS.map((d) => (
          <Link key={d.href} href={localePath(d.href, lang)} className="text-ink-dim underline-offset-2 hover:underline">
            {t[d.slug]}
          </Link>
        ))}
      </nav>
      <p className="m-0">{t.credits}</p>
      {t.legalNote && <p className="m-0">{t.legalNote}</p>}
    </footer>
  );
}
