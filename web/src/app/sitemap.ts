import type { MetadataRoute } from "next";
import { GUIDE_PATHS } from "@/lib/guide-list";
import { LANGS, localePath } from "@/lib/i18n";
import { PUBLIC_PATHS, siteUrl } from "@/lib/site";

export default function sitemap(): MetadataRoute.Sitemap {
  const base = siteUrl();
  const abs = (p: string) => `${base}${p}`;
  return [...PUBLIC_PATHS, ...GUIDE_PATHS].flatMap((p) => {
    const languages = { ko: abs(localePath(p, "ko")), en: abs(localePath(p, "en")) };
    return LANGS.map((lang) => ({
      url: abs(localePath(p, lang)),
      changeFrequency: p === "/" ? ("weekly" as const) : ("monthly" as const),
      priority: p === "/" ? 1 : p === "/voice-cut" ? 0.9 : p.startsWith("/guides") ? 0.7 : 0.5,
      alternates: { languages },
    }));
  });
}
