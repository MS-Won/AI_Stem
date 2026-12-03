import { StemView } from "@/components/views/PublicPages";
import { pageMetadata } from "@/lib/page-meta";

export const metadata = pageMetadata("stem", "ko");

export default function Page() {
  return <StemView lang="ko" />;
}
