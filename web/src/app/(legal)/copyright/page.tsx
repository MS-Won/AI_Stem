import { LegalPage } from "@/components/LegalPage";
import { pageMetadata } from "@/lib/page-meta";

export const metadata = pageMetadata("copyright", "ko");

export default function Page() {
  return <LegalPage slug="copyright" lang="ko" />;
}
