import { GuideIndex } from "@/components/GuidePages";
import { pageMetadata } from "@/lib/page-meta";

export const metadata = pageMetadata("guides", "ko");

export default function Page() {
  return <GuideIndex lang="ko" />;
}
