import { DrumMrView } from "@/components/views/DrumMrView";
import { pageMetadata } from "@/lib/page-meta";

export const metadata = pageMetadata("drumMr", "en");

export default function Page() {
  return <DrumMrView lang="en" />;
}
