import { LegalPage } from "@/components/LegalPage";
import { pageMetadata } from "@/lib/page-meta";

export const metadata = pageMetadata("terms", "ko");

export default function Page() {
  return <LegalPage slug="terms" lang="ko" />;
}
