import Link from "next/link";
import type { ReactNode } from "react";
import { AuthLink } from "@/components/AuthLink";
import { LangSwitch } from "@/components/LangSwitch";
import { localePath, type Lang } from "@/lib/i18n";

export function LogoMark({ size = 24 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 28 28" aria-hidden="true">
      <rect x="2" y="10" width="3" height="8" rx="1.5" fill="var(--text)" />
      <rect x="8" y="5" width="3" height="18" rx="1.5" fill="var(--text)" />
      <rect x="14" y="2" width="3" height="24" rx="1.5" fill="var(--accent)" />
      <rect x="20" y="7" width="3" height="14" rx="1.5" fill="var(--text)" />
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
        <LogoMark />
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
