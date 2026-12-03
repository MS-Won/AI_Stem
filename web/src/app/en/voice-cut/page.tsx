import { VoiceCutView } from "@/components/views/PublicPages";
import { pageMetadata } from "@/lib/page-meta";

export const metadata = pageMetadata("voiceCut", "en");

export default function Page() {
  return <VoiceCutView lang="en" />;
}
