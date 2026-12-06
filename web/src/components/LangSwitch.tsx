"use client";

import { usePathname } from "next/navigation";
import { AuthLink } from "@/components/AuthLink";
import { DICTS } from "@/lib/dict";
import { LANG_COOKIE, LANGS, localePath, type Lang } from "@/lib/i18n";

function saveLang(lang: Lang) {
  document.cookie = `${LANG_COOKIE}=${lang}; path=/; max-age=31536000; samesite=lax`;
}

/** 오른쪽 위 언어 선택. 고른 언어는 1년 동안 기억하고, 같은 페이지의 그 언어 주소로 옮긴다. */
export function LangSwitch({ lang }: { lang: Lang }) {
  const pathname = usePathname();
  function choose(next: Lang) {
    if (next === lang) return;
    saveLang(next);
    window.location.assign(localePath(pathname, next) + window.location.search);
  }
  return (
    <div role="group" aria-label="Language" className="flex items-center gap-1 rounded-full border border-line p-1 text-xs">
      <svg width="14" height="14" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.8" className="ml-1.5 text-ink-dim">
        <circle cx="12" cy="12" r="9" />
        <path d="M3 12h18M12 3c2.5 2.7 3.8 5.7 3.8 9s-1.3 6.3-3.8 9c-2.5-2.7-3.8-5.7-3.8-9S9.5 5.7 12 3z" />
      </svg>
      {LANGS.map((l) => (
        <button
          key={l}
          type="button"
          lang={l}
          aria-pressed={l === lang}
          onClick={() => choose(l)}
          className={`min-h-8 rounded-full px-3 font-semibold ${l === lang ? "bg-text text-bg" : "text-ink-dim hover:text-text"}`}
        >
          {DICTS[l].langName}
        </button>
      ))}
    </div>
  );
}

/** 헤더가 없는 공개 페이지의 맨 위 줄(오른쪽 로그인·언어 선택). */
export function TopBar({ lang }: { lang: Lang }) {
  return (
    <div className="mx-auto flex w-full max-w-[1120px] items-center justify-end gap-4 px-4 pt-4 sm:px-8">
      <AuthLink lang={lang} />
      <LangSwitch lang={lang} />
    </div>
  );
}
