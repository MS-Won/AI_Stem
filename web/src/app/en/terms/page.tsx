import { LegalPage } from "@/components/LegalPage";
import { pageMetadata } from "@/lib/page-meta";

export const metadata = pageMetadata("terms", "en");

export default function Page() {
  return <LegalPage slug="terms" lang="en" />;
}
