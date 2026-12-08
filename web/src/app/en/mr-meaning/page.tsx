import { SearchLandingView } from "@/components/views/SearchLandingView";
import { pageMetadata } from "@/lib/page-meta";

export const metadata = pageMetadata("mrMeaning", "en");

export default function Page() {
  return <SearchLandingView lang="en" page="mrMeaning" />;
}
