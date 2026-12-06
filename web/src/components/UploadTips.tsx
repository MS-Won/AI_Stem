import { dict } from "@/lib/dict";
import type { Lang } from "@/lib/i18n";

/** 업로드 가이드: 어떤 파일을 올려야 결과가 좋은지. 접어 두고 필요할 때 펼친다. */
export function UploadTips({ lang }: { lang: Lang }) {
  const t = dict(lang).tips;
  return (
    <details className="group rounded-[14px] border border-line px-5 py-4 text-sm leading-relaxed text-text-sub">
      <summary className="cursor-pointer list-none font-semibold text-text marker:hidden">
        <span className="mr-2 inline-block text-accent transition-transform group-open:rotate-90" aria-hidden>
          ▸
        </span>
        {t.title}
      </summary>
      <ul className="m-0 mt-3 flex list-disc flex-col gap-2 pl-5">
        {t.items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </details>
  );
}
