import type { Metadata } from "next";
import { LegalPage } from "@/components/LegalPage";

export const metadata: Metadata = { title: "이용약관 — MS Audio Beta" };

export default function Page() {
  return <LegalPage slug="terms" />;
}
