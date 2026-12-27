import Link from "next/link";
import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";
import { ModelCredits } from "@/components/ModelCredits";
import { SiteHeader } from "@/components/SiteHeader";
import { dict } from "@/lib/dict";
import { findGuide, guideBase, guideText, GUIDES, GUIDES_BASE } from "@/lib/guide-list";
import { readGuide } from "@/lib/guides";
import { localePath, type Lang } from "@/lib/i18n";
import { SITE_NAME, siteUrl } from "@/lib/site";

async function loadGuide(slug: string, lang: Lang) {
  "use cache";
  return readGuide(slug, lang);
}

// 표는 감싸서 좁은 화면에서 가로로 밀어 볼 수 있게 한다(본문 폭을 넘기지 않게).
const MD_COMPONENTS: Components = {
  table: ({ children }) => (
    <div className="table-wrap">
      <table>{children}</table>
    </div>
  ),
};

function CtaBox({ lang, cta }: { lang: Lang; cta?: "score" }) {
  const t = dict(lang).guides;
  const score = cta === "score";
  return (
    <aside className="mt-12 flex flex-col gap-3 rounded-xl border border-line bg-surface px-6 py-6">
      <p className="m-0 text-base font-semibold text-text">{t.ctaTitle}</p>
      <p className="m-0 text-sm text-ink-dim">{t.ctaText}</p>
      <Link
        href={score ? "/app?tool=score" : localePath("/voice-cut", lang)}
        className="self-start rounded-full bg-accent px-4 py-2 font-mono text-xs font-semibold text-accent-ink no-underline"
      >
        [ {score ? t.ctaScoreButton : t.ctaButton} ]
      </Link>
    </aside>
  );
}

/** 가이드 목록(/guides, /en/guides). */
export function GuideIndex({ lang }: { lang: Lang }) {
  const t = dict(lang).guides;
  return (
    <>
      <SiteHeader lang={lang} />
      <main lang={lang} className="mx-auto flex w-full max-w-[760px] flex-1 flex-col gap-8 px-4 py-10 sm:px-8">
        <div className="flex flex-col gap-2">
          <h1 className="m-0 text-2xl font-extrabold">{t.h1}</h1>
          <p className="m-0 text-sm text-ink-dim">{t.lead}</p>
        </div>
        <ul className="m-0 flex list-none flex-col gap-4 p-0">
          {GUIDES.map((g) => {
            const text = guideText(g, lang);
            return (
              <li key={g.slug} className="rounded-xl border border-line px-5 py-5 hover:border-accent/60">
                <Link href={localePath(guideBase(g.slug), lang)} className="flex flex-col gap-2 text-text no-underline">
                  <span className="text-lg font-bold leading-snug">{text.title}</span>
                  <span className="text-sm text-ink-dim">{text.description}</span>
                  <time dateTime={g.date} className="font-mono text-xs text-ink-dimmer">
                    {g.date}
                  </time>
                </Link>
              </li>
            );
          })}
        </ul>
      </main>
      <ModelCredits lang={lang} />
    </>
  );
}

/** 가이드 글 하나. 본문은 content/guides/(en/)<slug>.md. */
export async function GuideArticle({ slug, lang }: { slug: string; lang: Lang }) {
  const g = findGuide(slug);
  if (!g) throw new Error(`unknown guide: ${slug}`);
  const t = dict(lang).guides;
  const text = guideText(g, lang);
  const md = await loadGuide(slug, lang);
  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "Article",
    headline: text.title,
    description: text.description,
    datePublished: g.date,
    inLanguage: lang,
    url: `${siteUrl()}${localePath(guideBase(slug), lang)}`,
    author: { "@type": "Organization", name: SITE_NAME },
    publisher: { "@type": "Organization", name: SITE_NAME },
  };
  return (
    <>
      <SiteHeader lang={lang} />
      <main lang={lang} className="mx-auto w-full max-w-[760px] flex-1 px-4 py-10 sm:px-8">
        <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }} />
        <Link href={localePath(GUIDES_BASE, lang)} className="font-mono text-xs text-ink-dim hover:text-accent">
          {t.all}
        </Link>
        <article className="legal guide mt-6">
          <h1>{text.title}</h1>
          <p className="font-mono text-xs">
            {t.published} <time dateTime={g.date}>{g.date}</time>
          </p>
          <ReactMarkdown remarkPlugins={[remarkGfm]} components={MD_COMPONENTS}>
            {md}
          </ReactMarkdown>
        </article>
        <CtaBox lang={lang} cta={g.cta} />
      </main>
      <ModelCredits lang={lang} />
    </>
  );
}
