import type { MetadataRoute } from "next";
import { GUIDE_PATHS } from "@/lib/guide-list";
import { LANGS, localePath } from "@/lib/i18n";
import { PUBLIC_PATHS, siteUrl } from "@/lib/site";
import { LANDING_UPDATED } from "@/lib/landing-extra";
import { LANDINGS } from "@/lib/landing-pages";

const LANDING_PATHS = new Set(Object.values(LANDINGS).map((l) => l.path));

export default function sitemap(): MetadataRoute.Sitemap {
  const base = siteUrl();
  const abs = (p: string) => `${base}${p}`;
  // 축가(Ladida Wedding)는 한국 한정이라 한국어 한 페이지만
  const wedding = { url: abs("/wedding"), changeFrequency: "weekly" as const, priority: 0.9 };
  return [wedding, ...[...PUBLIC_PATHS, ...GUIDE_PATHS].flatMap((p) => {
    const languages = { ko: abs(localePath(p, "ko")), en: abs(localePath(p, "en")) };
    return LANGS.map((lang) => ({
      url: abs(localePath(p, lang)),
      changeFrequency: p === "/" ? ("weekly" as const) : ("monthly" as const),
      priority: p === "/" ? 1 : p === "/voice-cut" ? 0.9 : p.startsWith("/guides") ? 0.7 : 0.5,
      ...(LANDING_PATHS.has(p) ? { lastModified: LANDING_UPDATED } : {}),
      alternates: { languages },
    }));
  })];
}
