import { ScoreView } from "@/components/views/PublicPages";
import { pageMetadata } from "@/lib/page-meta";

export const metadata = pageMetadata("score", "en");

export default function Page() {
  return <ScoreView lang="en" />;
}
