import { HomeView } from "@/components/views/PublicPages";
import { pageMetadata } from "@/lib/page-meta";

export const metadata = pageMetadata("home", "ko");

export default function Page() {
  return <HomeView lang="ko" />;
}
