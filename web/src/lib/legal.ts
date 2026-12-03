import { readFile } from "node:fs/promises";
import path from "node:path";

/** Beta 문서 3종. 원문은 web/content/legal/*.md (법무팀 문안, 대표 확정). */
export const LEGAL_DOCS = [
  { slug: "terms", href: "/terms", label: "이용약관" },
  { slug: "privacy", href: "/privacy", label: "개인정보 처리방침" },
  { slug: "copyright", href: "/copyright", label: "저작권 침해 신고" },
] as const;

export type LegalSlug = (typeof LEGAL_DOCS)[number]["slug"];

export async function readLegalDoc(slug: LegalSlug): Promise<string> {
  return readFile(path.join(process.cwd(), "content", "legal", `${slug}.md`), "utf-8");
}
