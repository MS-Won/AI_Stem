import { SearchLandingView } from "@/components/views/SearchLandingView";
import { pageMetadata } from "@/lib/page-meta";

export const metadata = pageMetadata("bassExtract", "ko");

export default function Page() {
  return <SearchLandingView lang="ko" page="bassExtract" />;
}
