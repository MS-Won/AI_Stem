import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { ModelCredits } from "@/components/ModelCredits";
import { SiteHeader } from "@/components/SiteHeader";
import { readLegalDoc, type LegalSlug } from "@/lib/legal";

async function loadDoc(slug: LegalSlug) {
  "use cache";
  return readLegalDoc(slug);
}

/** Beta 문서(이용약관·개인정보 처리방침·저작권 신고) 공통 화면. */
export async function LegalPage({ slug }: { slug: LegalSlug }) {
  const md = await loadDoc(slug);
  return (
    <>
      <SiteHeader />
      <main className="legal mx-auto w-full max-w-[760px] flex-1 px-4 py-10 sm:px-8">
        <ReactMarkdown remarkPlugins={[remarkGfm]}>{md}</ReactMarkdown>
      </main>
      <ModelCredits />
    </>
  );
}
