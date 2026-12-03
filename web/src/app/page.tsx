import { FeatureBox } from "@/components/FeatureBox";
import { ModelCredits } from "@/components/ModelCredits";
import { BetaBadge } from "@/components/SiteHeader";
import { SITE_DESCRIPTION, SITE_NAME, siteUrl } from "@/lib/site";

// 검색엔진용 구조화 데이터(무료 웹 앱)
const jsonLd = {
  "@context": "https://schema.org",
  "@type": "WebApplication",
  name: SITE_NAME,
  url: siteUrl(),
  description: SITE_DESCRIPTION,
  applicationCategory: "MultimediaApplication",
  operatingSystem: "Web",
  inLanguage: "ko",
  offers: { "@type": "Offer", price: "0", priceCurrency: "KRW" },
};

export default function Home() {
  return (
    <>
    <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }} />
    <main className="flex-1 flex flex-col items-center px-6 py-16 gap-16">
      <div className="flex flex-col items-center gap-6 text-center max-w-2xl">
        <div className="flex items-center gap-2 font-mono text-sm text-ink-dim">
          <svg width="20" height="16" viewBox="0 0 20 16" fill="none">
            <rect x="0" y="6" width="3" height="4" fill="var(--wave-plain)" />
            <rect x="5.5" y="2" width="3" height="12" fill="var(--wave-plain-2)" />
            <rect x="11" y="0" width="3" height="16" fill="var(--accent)" />
            <rect x="16.5" y="4" width="3" height="8" fill="var(--wave-plain)" />
          </svg>
          Ladida Lab
          <BetaBadge />
        </div>
        <p className="m-0 font-mono text-xs tracking-[0.14em] text-accent">AI VOICE REMOVAL · RECOVERY · STEM</p>
        <p className="m-0 -mt-3 text-sm text-ink-dim">보컬제거 · 반주 복구 · 음원 분리(Stem)</p>
        <h1 className="text-3xl sm:text-5xl font-bold leading-tight tracking-tight">
          AI Voice Removal,
          <br />
          더 강력하게.
        </h1>
        <p className="text-ink-dim text-base sm:text-lg leading-relaxed">
          보컬은 지우고, 함께 비어 버린 반주는 원곡에서 되살립니다.
          <br />
          지금은 Beta — 로그인 없이 무료로 써 보세요.
        </p>
        <a
          href="/app"
          className="inline-flex min-h-12 items-center rounded-full bg-accent px-7 font-bold text-on-accent no-underline"
        >
          지금 MR 만들기
        </a>
      </div>

      <div className="w-full max-w-5xl flex flex-col sm:flex-row gap-5">
        <FeatureBox
          href="/voice-cut"
          badge="사용 가능"
          variant="cut"
          title="보컬 제거"
          subtitle="AI Voice Removal · Recovery"
          description="AI가 보컬을 분리하고, 그 자리에서 함께 사라진 반주를 원곡 믹스에서 다시 채웁니다. 남은 보컬도 한 번 더 찾아 줄여 더 깨끗한 MR을 만듭니다."
          button="보컬 제거 시작"
        />
        <FeatureBox
          href="/stem"
          badge="준비 중"
          variant="stem"
          title="악기 분리"
          subtitle="Stem Separation"
          description="보컬·드럼·베이스·그 밖의 악기로 나누고, 손상된 부분은 같은 복원 엔진으로 다듬어 편집과 믹싱의 폭을 넓힙니다."
          button="준비 중"
        />
        <FeatureBox
          href="/balance"
          badge="준비 중"
          variant="balance"
          title="볼륨 밸런싱"
          subtitle="Volume Balancing"
          description="다수의 오디오 파일을 분석해 음량 차이를 자동으로 보정하고, 전체 파일을 일관된 볼륨으로 정돈합니다."
          button="준비 중"
        />
      </div>
    </main>
    <ModelCredits />
    </>
  );
}
