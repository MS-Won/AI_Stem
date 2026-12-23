import { ScoreView } from "@/components/views/PublicPages";
import { pageMetadata } from "@/lib/page-meta";

export const metadata = pageMetadata("score", "ko");

export default function Page() {
  return <ScoreView lang="ko" />;
}
