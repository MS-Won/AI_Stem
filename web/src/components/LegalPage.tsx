import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { ModelCredits } from "@/components/ModelCredits";
import { SiteHeader } from "@/components/SiteHeader";
import type { Lang } from "@/lib/i18n";
import { readLegalDoc, type LegalSlug } from "@/lib/legal";

async function loadDoc(slug: LegalSlug, lang: Lang) {
  "use cache";
  return readLegalDoc(slug, lang);
}

/** Beta 문서(이용약관·개인정보 처리방침·저작권 신고) 공통 화면. */
export async function LegalPage({ slug, lang }: { slug: LegalSlug; lang: Lang }) {
  const md = await loadDoc(slug, lang);
  return (
    <>
      <SiteHeader lang={lang} />
      <main lang={lang} className="legal mx-auto w-full max-w-[760px] flex-1 px-4 py-10 sm:px-8">
        <ReactMarkdown remarkPlugins={[remarkGfm]}>{md}</ReactMarkdown>
      </main>
      <ModelCredits lang={lang} />
    </>
  );
}
