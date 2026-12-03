import type { Metadata } from "next";
import { LegalPage } from "@/components/LegalPage";

export const metadata: Metadata = { title: "저작권 침해 신고 안내 — MS Audio Beta" };

export default function Page() {
  return <LegalPage slug="copyright" />;
}
