import type { Metadata } from "next";
import { RootShell, baseMetadata } from "@/components/RootShell";

export const metadata: Metadata = { ...baseMetadata, openGraph: { ...baseMetadata.openGraph, locale: "en_US" } };

export default function EnRootLayout({ children }: { children: React.ReactNode }) {
  return <RootShell lang="en">{children}</RootShell>;
}
