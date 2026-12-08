import Link from "next/link";
import { ModelCredits } from "@/components/ModelCredits";
import { SiteHeader } from "@/components/SiteHeader";
import { localePath, type Lang } from "@/lib/i18n";
import { MR_KEY_PATH, mrKeyContent, mrKeyFaqJsonLd } from "@/lib/mr-key-page";
import { SITE_NAME, siteUrl } from "@/lib/site";

/** 업로드 화면(/app)으로 가는 큰 버튼. */
function StartButton({ label }: { label: string }) {
  return (
    <a
      href="/app"
      className="inline-flex min-h-12 w-full items-center justify-center rounded-full bg-accent px-7 text-center font-bold text-on-accent no-underline sm:w-auto"
    >
      {label}
    </a>
  );
}

/** 검색용 랜딩 "MR 키 조절 / 축가 MR 키 낮추기"(/mr-key, /en/mr-key). */
export function MrKeyView({ lang }: { lang: Lang }) {
  const c = mrKeyContent(lang);
  const appLd = {
    "@context": "https://schema.org",
    "@type": "WebApplication",
    name: SITE_NAME,
    url: `${siteUrl()}${localePath(MR_KEY_PATH, lang)}`,
    description: c.description,
    applicationCategory: "MultimediaApplication",
    operatingSystem: "Web",
    inLanguage: lang,
    offers: { "@type": "Offer", price: "0", priceCurrency: lang === "en" ? "USD" : "KRW" },
  };
  const h2 = "m-0 text-xl font-bold sm:text-2xl";
  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(appLd) }} />
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(mrKeyFaqJsonLd(lang)) }} />
      <SiteHeader lang={lang} />
      <main lang={lang} className="mx-auto flex w-full max-w-[760px] flex-1 flex-col gap-14 px-5 py-10 sm:px-8">
        <section className="flex flex-col gap-5">
          <p className="m-0 font-mono text-xs tracking-[0.12em] text-accent">{c.eyebrow}</p>
          <h1 className="m-0 text-3xl font-bold leading-tight tracking-tight sm:text-4xl">{c.h1}</h1>
          <p className="m-0 text-base leading-relaxed text-ink-dim sm:text-lg">{c.lead}</p>
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:gap-4">
            <StartButton label={c.cta} />
            <span className="font-mono text-xs text-ink-dimmer">{c.ctaNote}</span>
          </div>
        </section>

        <section className="flex flex-col gap-5">
          <h2 className={h2}>{c.stepsTitle}</h2>
          <ol className="m-0 flex list-none flex-col gap-3 p-0">
            {c.steps.map((s, i) => (
              <li key={s.title} className="flex gap-4 rounded-xl border border-line bg-surface px-5 py-4">
                <span className="font-mono text-2xl font-bold text-accent">{i + 1}</span>
                <div className="flex flex-col gap-1">
                  <span className="font-semibold">{s.title}</span>
                  <span className="text-sm leading-relaxed text-ink-dim">{s.text}</span>
                </div>
              </li>
            ))}
          </ol>
        </section>

        <section className="flex flex-col gap-5">
          <h2 className={h2}>{c.whyTitle}</h2>
          <ul className="m-0 grid list-none grid-cols-1 gap-3 p-0 sm:grid-cols-2">
            {c.why.map((w) => (
              <li key={w.title} className="flex flex-col gap-1 rounded-xl border border-line px-5 py-4">
                <span className="font-semibold">{w.title}</span>
                <span className="text-sm leading-relaxed text-ink-dim">{w.text}</span>
              </li>
            ))}
          </ul>
        </section>

        <section className="flex flex-col gap-3">
          <h2 className={h2}>{c.howMuchTitle}</h2>
          <ul className="m-0 flex list-disc flex-col gap-2 pl-5 text-sm leading-relaxed text-ink-dim sm:text-base">
            {c.howMuch.map((t) => (
              <li key={t}>{t}</li>
            ))}
          </ul>
        </section>

        <section className="flex flex-col gap-3">
          <h2 className={h2}>{c.genderTitle}</h2>
          <ul className="m-0 flex list-disc flex-col gap-2 pl-5 text-sm leading-relaxed text-ink-dim sm:text-base">
            {c.gender.map((t) => (
              <li key={t}>{t}</li>
            ))}
          </ul>
        </section>

        <section className="flex flex-col gap-4">
          <h2 className={h2}>{c.faqTitle}</h2>
          <div className="flex flex-col gap-2">
            {c.faq.map((f) => (
              <details key={f.q} className="rounded-xl border border-line px-5 py-4">
                <summary className="cursor-pointer font-semibold">{f.q}</summary>
                <p className="m-0 mt-2 text-sm leading-relaxed text-ink-dim">{f.a}</p>
              </details>
            ))}
          </div>
        </section>

        <section className="flex flex-col items-start gap-4 rounded-xl border border-line bg-surface px-6 py-6">
          <p className="m-0 text-lg font-bold">{c.bottomTitle}</p>
          <StartButton label={c.cta} />
          <p className="m-0 text-xs leading-relaxed text-ink-dimmer">
            {c.rights}{" "}
            <Link href={localePath("/terms", lang)} className="underline hover:text-accent">
              {c.rightsLink}
            </Link>
          </p>
        </section>
      </main>
      <ModelCredits lang={lang} />
    </>
  );
}
