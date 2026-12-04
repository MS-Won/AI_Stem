import { GuideIndex } from "@/components/GuidePages";
import { pageMetadata } from "@/lib/page-meta";

export const metadata = pageMetadata("guides", "en");

export default function Page() {
  return <GuideIndex lang="en" />;
}
