import { readFile } from "node:fs/promises";
import path from "node:path";
import type { Lang } from "@/lib/i18n";

/** 가이드 본문. 한국어는 content/guides/, 영어는 content/guides/en/. */
export function guideFile(slug: string, lang: Lang): string {
  const dir = lang === "ko" ? ["content", "guides"] : ["content", "guides", lang];
  return path.join(process.cwd(), ...dir, `${slug}.md`);
}

export async function readGuide(slug: string, lang: Lang): Promise<string> {
  return readFile(guideFile(slug, lang), "utf-8");
}
