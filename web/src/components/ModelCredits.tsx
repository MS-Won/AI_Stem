import Link from "next/link";
import { dict } from "@/lib/dict";
import { localePath, type Lang } from "@/lib/i18n";
import { LEGAL_DOCS } from "@/lib/legal";

/** 사이트 하단: Beta 문서 링크와 분리 모델 출처 표기 (engine/MODELS.md, UVR의 크레딧 요청). */
export function ModelCredits({ lang }: { lang: Lang }) {
  const t = dict(lang).footer;
  return (
    <footer lang={lang} className="mx-auto flex w-full max-w-[1120px] flex-col gap-2 px-4 pb-10 text-xs text-ink-dimmer sm:px-8">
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
