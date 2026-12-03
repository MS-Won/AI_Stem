import { StemView } from "@/components/views/PublicPages";
import { pageMetadata } from "@/lib/page-meta";

export const metadata = pageMetadata("stem", "en");

export default function Page() {
  return <StemView lang="en" />;
}
