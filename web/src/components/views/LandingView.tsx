import Link from "next/link";
import { splitInlineLinks } from "@/lib/inline-links";
import { ModelCredits } from "@/components/ModelCredits";
import { SiteHeader } from "@/components/SiteHeader";
import { localePath, type Lang } from "@/lib/i18n";
import { faqJsonLd, type LandingContent, type LandingNote } from "@/lib/landing-page";
import { SITE_NAME, siteUrl } from "@/lib/site";
import { LANDING_UPDATED } from "@/lib/landing-extra";

/** 업로드 화면으로 가는 큰 버튼. */
function StartButton({ label, href }: { label: string; href: string }) {
  return (
    <a
      href={href}
      className="inline-flex min-h-12 w-full items-center justify-center rounded-full bg-accent px-7 text-center font-bold text-on-accent no-underline sm:w-auto"
    >
      {label}
    </a>
  );
}

type Props = {
  lang: Lang;
  /** 한국어 기준 주소(예: "/mr-key"). 구조화 데이터의 url에 쓴다. */
  path: string;
  content: LandingContent;
  /** 장점 다음, FAQ 앞에 나가는 덧붙임 절. */
  notes: LandingNote[];
  /** 시작 버튼이 가는 곳(예: "/app", "/app?tool=stem"). */
  startHref: string;
  /** FAQ 아래 '더 알아보기'에 거는 관련 페이지(이미 언어 주소로 바꾼 것). */
  related?: { href: string; label: string }[];
};

/** 검색용 랜딩 공통 화면: 첫 화면 → 3단계 → 장점 → 덧붙임 절 → FAQ → 시작 버튼·저작권. */
export function LandingView({ lang, path, content: c, notes, startHref, related = [] }: Props) {
  const appLd = {
    "@context": "https://schema.org",
    "@type": "WebApplication",
    name: SITE_NAME,
    url: `${siteUrl()}${localePath(path, lang)}`,
    description: c.description,
    applicationCategory: "MultimediaApplication",
    operatingSystem: "Web",
    inLanguage: lang,
    offers: { "@type": "Offer", price: "0", priceCurrency: lang === "en" ? "USD" : "KRW" },
  };
  const pageLd = {
    "@context": "https://schema.org",
    "@type": "WebPage",
    name: c.h1,
    url: appLd.url,
    inLanguage: lang,
    dateModified: LANDING_UPDATED,
    publisher: { "@type": "Organization", name: SITE_NAME, url: siteUrl() },
  };
  const h2 = "m-0 text-xl font-bold sm:text-2xl";
  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(appLd) }} />
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(faqJsonLd(c.faq, lang)) }} />
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(pageLd) }} />
      <SiteHeader lang={lang} />
      <main lang={lang} className="mx-auto flex w-full max-w-[760px] flex-1 flex-col gap-14 px-5 py-10 sm:px-8">
        <section className="flex flex-col gap-5">
          <p className="m-0 font-mono text-xs tracking-[0.12em] text-accent">{c.eyebrow}</p>
          <h1 className="m-0 text-3xl font-bold leading-tight tracking-tight sm:text-4xl">{c.h1}</h1>
          <p className="m-0 text-base leading-relaxed text-ink-dim sm:text-lg">{c.lead}</p>
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:gap-4">
            <StartButton label={c.cta} href={startHref} />
            <span className="font-mono text-xs text-ink-dimmer">{c.ctaNote}</span>
          </div>
          <p className="m-0 font-mono text-xs text-ink-dimmer">
            {lang === "en" ? "Updated" : "최종 수정"} <time dateTime={LANDING_UPDATED}>{LANDING_UPDATED}</time>
          </p>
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

        {notes.map((n) => (
          <section key={n.title} className="flex flex-col gap-3">
            <h2 className={h2}>{n.title}</h2>
            <ul className="m-0 flex list-disc flex-col gap-2 pl-5 text-sm leading-relaxed text-ink-dim sm:text-base">
              {n.items.map((t) => (
                <li key={t}>
                  {splitInlineLinks(t).map((p, i) =>
                    p.href ? (
                      <Link key={i} href={localePath(p.href, lang)} className="text-accent underline underline-offset-4">
                        {p.text}
                      </Link>
                    ) : (
                      <span key={i}>{p.text}</span>
                    ),
                  )}
                </li>
              ))}
            </ul>
            {n.link && (
              <Link href={localePath(n.link.href, lang)} className="self-start text-sm text-accent underline underline-offset-4">
                {n.link.label}
              </Link>
            )}
          </section>
        ))}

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

        {related.length > 0 && (
          <nav aria-label={lang === "en" ? "Learn more" : "더 알아보기"} className="flex flex-col gap-3">
            <h2 className={h2}>{lang === "en" ? "Learn more" : "더 알아보기"}</h2>
            <ul className="m-0 flex list-none flex-col gap-2 p-0">
              {related.map((r) => (
                <li key={r.href}>
                  <Link href={r.href} className="text-sm text-ink-dim underline underline-offset-4 hover:text-accent sm:text-base">
                    {r.label} →
                  </Link>
                </li>
              ))}
            </ul>
          </nav>
        )}

        <section className="flex flex-col items-start gap-4 rounded-xl border border-line bg-surface px-6 py-6">
          <p className="m-0 text-lg font-bold">{c.bottomTitle}</p>
          <StartButton label={c.cta} href={startHref} />
          <p className="m-0 text-xs leading-relaxed text-ink-dimmer">
            {c.rights}{" "}
            <Link href={localePath(c.rightsHref ?? "/terms", lang)} className="underline hover:text-accent">
              {c.rightsLink}
            </Link>
          </p>
        </section>
      </main>
      <ModelCredits lang={lang} />
    </>
  );
}
