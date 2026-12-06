import Link from "next/link";
import type { ReactNode } from "react";
import { AuthLink } from "@/components/AuthLink";
import { LangSwitch } from "@/components/LangSwitch";
import { localePath, type Lang } from "@/lib/i18n";

/** 로고 L1 "디·다 음표"(대표 결정 12-06): 이음줄로 묶인 8분음표 두 개 = 소문자 d 두 개. 64 격자, 직선·원만 써서 16px에서도 뭉개지지 않는다. */
export function LogoMark({ size = 24 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true" shapeRendering="geometricPrecision">
      <polygon points="20,13.5 51,6 51,15 20,22.5" fill="var(--text)" />
      <rect x="20" y="15" width="6.5" height="33" fill="var(--text)" />
      <rect x="44.5" y="9" width="6.5" height="33" fill="var(--text)" />
      <circle cx="17.5" cy="47.5" r="9" fill="var(--text)" />
      <circle cx="42" cy="41.5" r="9" fill="var(--accent)" />
    </svg>
  );
}

export function BetaBadge() {
  return (
    <span className="rounded-full border border-accent px-2 py-0.5 font-mono text-[11px] tracking-wide text-accent">
      Beta
    </span>
  );
}

/** 시안 v1 상단 줄: 로고(→ 랜딩)와 오른쪽 영역. 계정 링크를 직접 넣는 화면(/app)은 showAuth={false}. */
export function SiteHeader({ lang, children, showAuth = true }: { lang: Lang; children?: ReactNode; showAuth?: boolean }) {
  return (
    <header className="mx-auto flex w-full max-w-[1120px] flex-wrap items-center justify-between gap-4 border-b border-line px-4 py-5 sm:px-8">
      <Link href={localePath("/", lang)} className="flex items-center gap-2.5 text-text no-underline">
        <LogoMark size={26} />
        <span className="text-lg font-extrabold tracking-tight">Ladida Lab</span>
        <BetaBadge />
      </Link>
      <div className="flex flex-wrap items-center gap-4 text-sm">
        {children}
        {showAuth && <AuthLink lang={lang} />}
        <LangSwitch lang={lang} />
      </div>
    </header>
  );
}
