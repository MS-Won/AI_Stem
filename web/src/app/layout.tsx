import type { Metadata } from "next";
import { JetBrains_Mono, TASA_Orbiter } from "next/font/google";
import "./globals.css";

const orbiter = TASA_Orbiter({ variable: "--font-orbiter", subsets: ["latin"] });
const jetbrains = JetBrains_Mono({ variable: "--font-jetbrains", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "MS Audio",
  description: "보컬 제거, 악기 분리, 볼륨 밸런싱 — 음원 하나 올리고 시작하세요.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="ko" className={`${orbiter.variable} ${jetbrains.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col bg-bg text-text font-sans">{children}</body>
    </html>
  );
}
