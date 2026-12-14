import { VoiceCutView } from "@/components/views/PublicPages";
import { pageMetadata } from "@/lib/page-meta";

export const metadata = pageMetadata("voiceCut", "ko");

export default function Page() {
  return <VoiceCutView lang="ko" />;
}
