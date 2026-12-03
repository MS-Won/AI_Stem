import { LegalPage } from "@/components/LegalPage";
import { pageMetadata } from "@/lib/page-meta";

export const metadata = pageMetadata("copyright", "en");

export default function Page() {
  return <LegalPage slug="copyright" lang="en" />;
}
