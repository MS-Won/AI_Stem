import { LegalPage } from "@/components/LegalPage";
import { pageMetadata } from "@/lib/page-meta";

export const metadata = pageMetadata("privacy", "en");

export default function Page() {
  return <LegalPage slug="privacy" lang="en" />;
}
