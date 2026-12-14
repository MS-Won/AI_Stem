import { RootShell, baseMetadata } from "@/components/RootShell";

export const metadata = baseMetadata;

export default function KoRootLayout({ children }: { children: React.ReactNode }) {
  return <RootShell lang="ko">{children}</RootShell>;
}
