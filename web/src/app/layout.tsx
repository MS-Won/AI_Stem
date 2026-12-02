import type { Metadata } from "next";
import { JetBrains_Mono, TASA_Orbiter } from "next/font/google";
import { Analytics } from "@vercel/analytics/next";
import "./globals.css";

const orbiter = TASA_Orbiter({ variable: "--font-orbiter", subsets: ["latin"] });
const jetbrains = JetBrains_Mono({ variable: "--font-jetbrains", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "MS Audio Beta — AI Voice Removal",
  description: "AI Voice Removal, 더 강력하게. 보컬은 지우고 비어 버린 반주는 원곡에서 되살립니다. 지금은 Beta — 로그인 없이 무료.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="ko" className={`${orbiter.variable} ${jetbrains.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col bg-bg text-text font-sans">
        {children}
        <Analytics />
      </body>
    </html>
  );
}
