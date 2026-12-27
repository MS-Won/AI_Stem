import Link from "next/link";
import { FeatureBox } from "@/components/FeatureBox";
import { TopBar } from "@/components/LangSwitch";
import { ModelCredits } from "@/components/ModelCredits";
import { BetaBadge, LogoMark } from "@/components/SiteHeader";
import { UploadTips } from "@/components/UploadTips";
import { dict } from "@/lib/dict";
import { findGuide, guideBase } from "@/lib/guide-list";
import { localePath, type Lang } from "@/lib/i18n";
import { homeLandingLinks } from "@/lib/landing-pages";
import { SITE_NAME, siteUrl } from "@/lib/site";
import { KAKAOPAY_URL } from "@/lib/donate";

export function HomeView({ lang }: { lang: Lang }) {
  const t = dict(lang);
  const h = t.home;
  const p = (path: string) => localePath(path, lang);
  // 검색엔진용 구조화 데이터(무료 웹 앱)
  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "WebApplication",
    name: SITE_NAME,
    url: `${siteUrl()}${p("/") === "/" ? "" : p("/")}`,
    description: t.meta.description,
    applicationCategory: "MultimediaApplication",
    operatingSystem: "Web",
    inLanguage: lang,
    offers: { "@type": "Offer", price: "0", priceCurrency: lang === "en" ? "USD" : "KRW" },
  };
  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }} />
      <TopBar lang={lang} />
      <main lang={lang} className="flex-1 flex flex-col items-center px-6 pt-10 pb-16 gap-16">
        <div className="flex flex-col items-center gap-6 text-center max-w-2xl">
          <div className="flex items-center gap-2 font-mono text-sm text-ink-dim">
            <LogoMark size={18} />
            Ladida Lab
            <BetaBadge />
          </div>
          <p className="m-0 font-mono text-xs tracking-[0.14em] text-accent">AI VOICE REMOVAL · RECOVERY · STEM</p>
          <p className="m-0 -mt-3 text-sm text-ink-dim">{h.keywords}</p>
          <h1 className="text-3xl sm:text-5xl font-bold leading-tight tracking-tight">
            {h.h1a}
            <br />
            {h.h1b}
          </h1>
          <p className="text-ink-dim text-base sm:text-lg leading-relaxed">
            {h.lead1}
            <br />
            {h.lead2}
          </p>
          <a
            href="/app"
            className="inline-flex min-h-12 items-center rounded-full bg-accent px-7 font-bold text-on-accent no-underline"
          >
            {h.cta}
          </a>
        </div>

        {/* 메인 카테고리(대표 12-19): Ladida Sound / Ladida Score / Ladida Wedding */}
        <section className="w-full max-w-5xl flex flex-col gap-4">
          <CategoryHead label={h.soundLabel} desc={h.soundDesc} />
          <div className="w-full flex flex-col sm:flex-row gap-5">
          <FeatureBox
            href="/app"
            badge={h.available}
            available
            variant="cut"
            title={h.cutTitle}
            subtitle="AI Voice Removal · Recovery"
            description={h.cutDesc}
            button={h.cutButton}
          />
          <FeatureBox
            href="/app?tool=stem"
            badge={h.available}
            available
            variant="stem"
            title={h.stemTitle}
            subtitle="Stem Separation"
            description={h.stemDesc}
            button={h.stemButton}
          />
          <FeatureBox
            href={p("/balance")}
            badge={h.soon}
            available={false}
            variant="balance"
            title={h.balanceTitle}
            subtitle="Volume Balancing"
            description={h.balanceDesc}
            button={h.soon}
          />
          </div>
        </section>
        <div className="w-full max-w-5xl grid grid-cols-1 gap-10 sm:grid-cols-2 sm:gap-5">
          <section className="flex flex-col gap-4">
            <CategoryHead label={h.scoreLabel} />
            <FeatureBox
              href="/app?tool=score"
              badge="Beta"
              available
              variant="score"
              title={h.scoreTitle}
              subtitle="AI Piano Transcription"
              description={h.scoreDesc}
              button={h.scoreButton}
            />
          </section>
          {lang === "ko" && (
            <section className="flex flex-col gap-4">
              <CategoryHead label={h.weddingLabel} />
              <FeatureBox
                href="/wedding"
                badge={h.available}
                available
                variant="wedding"
                title={h.weddingTitle}
                subtitle="Wedding Song MR"
                description={h.weddingDesc}
                button={h.weddingButton}
              />
            </section>
          )}
        </div>

        <nav aria-label={h.moreTitle} className="w-full max-w-5xl flex flex-col gap-3">
          <h2 className="m-0 font-mono text-xs tracking-[0.12em] text-ink-dim">{h.moreTitle}</h2>
          <ul className="m-0 flex list-none flex-wrap gap-x-5 gap-y-2 p-0">
            {homeLandingLinks(lang).map((l) => (
              <li key={l.href}>
                <Link href={l.href} className="text-sm text-ink-dim underline underline-offset-4 hover:text-accent">
                  {l.label}
                </Link>
              </li>
            ))}
          </ul>
        </nav>

        {lang === "ko" && (
          <section className="flex w-full max-w-5xl flex-wrap items-center justify-between gap-3 border-t border-line pt-6">
            <p className="m-0 text-sm text-ink-dim">
              <b className="text-text">괜찮으셨다면, 응원해 주세요.</b> 지금은 Beta 기간이라 모든 서비스가 무료로 제공됩니다. 작은 후원금은 제가 더 좋은 서비스를 개발하는 데 너무나도 큰 도움이 됩니다.
            </p>
            <a href={KAKAOPAY_URL} target="_blank" rel="noopener noreferrer" className="inline-flex min-h-12 items-center rounded-full border border-text px-6 font-semibold text-text no-underline">
              카카오페이로 후원하기
            </a>
          </section>
        )}
      </main>
      <ModelCredits lang={lang} />
    </>
  );
}

function CategoryHead({ label, desc }: { label: string; desc?: string }) {
  return (
    <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1 border-b border-line pb-2">
      <h2 className="m-0 font-mono text-sm font-bold tracking-[0.12em] text-text">{label}</h2>
      {desc && <span className="text-xs text-ink-dim">{desc}</span>}
    </div>
  );
}

function BackLink({ lang }: { lang: Lang }) {
  return (
    <Link href={localePath("/", lang)} className="font-mono text-xs text-ink-dim hover:text-accent">
      ← Ladida Lab
    </Link>
  );
}

function GoVoiceCut({ lang, label }: { lang: Lang; label: string }) {
  return (
    <Link
      href={localePath("/voice-cut", lang)}
      className="self-start font-mono text-xs rounded-full px-4 py-2 border border-line text-ink hover:text-accent hover:border-accent/60"
    >
      [ {label} ]
    </Link>
  );
}

export function VoiceCutView({ lang }: { lang: Lang }) {
  const v = dict(lang).voiceCut;
  return (
    <>
      <TopBar lang={lang} />
      <main lang={lang} className="flex-1 flex flex-col items-center px-6 pt-10 pb-16 gap-10">
        <div className="w-full max-w-xl flex flex-col gap-8">
          <BackLink lang={lang} />
          <div className="flex flex-col gap-2">
            <h1 className="text-2xl font-semibold">{v.h1}</h1>
            <p className="text-sm text-ink-dim leading-relaxed">
              {v.p1}
              <br />
              {v.p2}
            </p>
          </div>
          <Link
            href="/app"
            className="rounded-xl border border-dashed border-line bg-surface px-6 py-14 flex flex-col items-center gap-3 text-center no-underline hover:border-accent"
          >
            <span className="text-ink-dim text-sm">{v.drop}</span>
            <span className="font-mono text-xs rounded-full px-4 py-2 bg-accent text-accent-ink font-semibold">[ {v.upload} ]</span>
          </Link>
          <p className="font-mono text-xs text-ink-dimmer">{v.beta}</p>
          <div className="flex items-start gap-2 rounded-lg border border-line px-4 py-3">
            <span aria-hidden className="text-accent">⚠</span>
            <p className="text-sm text-ink-dim">{v.live}</p>
          </div>
          <UploadTips lang={lang} />
        </div>
      </main>
      <ModelCredits lang={lang} />
    </>
  );
}

export function StemView({ lang }: { lang: Lang }) {
  const v = dict(lang).stem;
  return (
    <>
      <TopBar lang={lang} />
      <main lang={lang} className="flex-1 flex flex-col items-center px-6 pt-10 pb-16 gap-10">
        <div className="w-full max-w-xl flex flex-col gap-6">
          <BackLink lang={lang} />
          <h1 className="text-2xl font-semibold">{v.h1}</h1>
          <p className="text-sm text-ink-dim leading-relaxed">
            {v.p1}
            <br />
            {v.p2}
          </p>
          <Link
            href="/app?tool=stem"
            className="self-start inline-flex min-h-11 items-center rounded-full bg-accent px-6 font-bold text-on-accent no-underline"
          >
            {v.go}
          </Link>
        </div>
      </main>
      <ModelCredits lang={lang} />
    </>
  );
}

/** Ladida Score 소개(12-23). 1차는 Sound(악기 분리) 작업이 피아노 악보를 함께 만든다 → 시작은 악기 분리 올리기. */
export function ScoreView({ lang }: { lang: Lang }) {
  const v = dict(lang).score;
  return (
    <>
      <TopBar lang={lang} />
      <main lang={lang} className="flex-1 flex flex-col items-center px-6 pt-10 pb-16 gap-10">
        <div className="w-full max-w-xl flex flex-col gap-6">
          <BackLink lang={lang} />
          <span className="font-mono text-xs tracking-[0.14em] text-accent">LADIDA SCORE · BETA</span>
          <h1 className="-mt-3 text-2xl font-semibold">{v.h1}</h1>
          <p className="text-sm text-ink-dim leading-relaxed">{v.p1}</p>
          <p className="text-sm text-ink-dim leading-relaxed">{v.p2}</p>
          <p className="text-sm text-ink-dim leading-relaxed">{v.p3}</p>
          <Link
            href="/app?tool=score"
            className="self-start inline-flex min-h-11 items-center rounded-full bg-accent px-6 font-bold text-on-accent no-underline"
          >
            {v.go}
          </Link>
          <nav className="flex flex-col gap-2 border-t border-line pt-6">
            <span className="text-sm font-semibold text-text">{v.guidesTitle}</span>
            {SCORE_GUIDES.map((slug) => {
              const g = findGuide(slug);
              return g ? (
                <Link key={slug} href={localePath(guideBase(slug), lang)} className="text-sm text-ink-dim hover:text-accent">
                  {g[lang].title}
                </Link>
              ) : null;
            })}
          </nav>
        </div>
      </main>
      <ModelCredits lang={lang} />
    </>
  );
}

const SCORE_GUIDES = ["piano-sheet-music-from-audio", "drum-sheet-music-from-song"];

export function BalanceView({ lang }: { lang: Lang }) {
  const t = dict(lang);
  const v = t.balance;
  return (
    <>
      <TopBar lang={lang} />
      <main lang={lang} className="flex-1 flex flex-col items-center px-6 pt-10 pb-16 gap-10">
        <div className="w-full max-w-xl flex flex-col gap-6">
          <BackLink lang={lang} />
          <h1 className="text-2xl font-semibold">{v.h1}</h1>
          <p className="text-sm text-ink-dim leading-relaxed">
            {v.p1}
            <br />
            {v.p2}
          </p>
          <ul className="text-sm text-ink-dim leading-relaxed list-disc pl-5 flex flex-col gap-1">
            <li>{v.li1}</li>
            <li>{v.li2}</li>
          </ul>
          <GoVoiceCut lang={lang} label={t.balance.go} />
        </div>
      </main>
      <ModelCredits lang={lang} />
    </>
  );
}
