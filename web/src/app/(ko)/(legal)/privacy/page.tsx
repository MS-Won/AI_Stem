import { LegalPage } from "@/components/LegalPage";
import { pageMetadata } from "@/lib/page-meta";

export const metadata = pageMetadata("privacy", "ko");

export default function Page() {
  return <LegalPage slug="privacy" lang="ko" />;
}
