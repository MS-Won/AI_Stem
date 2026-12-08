import { MrKeyView } from "@/components/views/MrKeyView";
import { pageMetadata } from "@/lib/page-meta";

export const metadata = pageMetadata("mrKey", "ko");

export default function Page() {
  return <MrKeyView lang="ko" />;
}
