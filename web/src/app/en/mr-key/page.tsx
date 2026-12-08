import { MrKeyView } from "@/components/views/MrKeyView";
import { pageMetadata } from "@/lib/page-meta";

export const metadata = pageMetadata("mrKey", "en");

export default function Page() {
  return <MrKeyView lang="en" />;
}
