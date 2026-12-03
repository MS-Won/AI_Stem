import type { Metadata } from "next";
import { LegalPage } from "@/components/LegalPage";

export const metadata: Metadata = { title: "개인정보 처리방침" };

export default function Page() {
  return <LegalPage slug="privacy" />;
}
