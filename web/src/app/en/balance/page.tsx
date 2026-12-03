import { BalanceView } from "@/components/views/PublicPages";
import { pageMetadata } from "@/lib/page-meta";

export const metadata = pageMetadata("balance", "en");

export default function Page() {
  return <BalanceView lang="en" />;
}
