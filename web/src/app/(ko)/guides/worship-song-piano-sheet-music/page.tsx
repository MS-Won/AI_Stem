import { GuideArticle } from "@/components/GuidePages";
import { findGuide } from "@/lib/guide-list";
import { guideMetadata } from "@/lib/page-meta";

const SLUG = "worship-song-piano-sheet-music";
export const metadata = guideMetadata(findGuide(SLUG)!, "ko");

export default function Page() {
  return <GuideArticle slug={SLUG} lang="ko" />;
}
