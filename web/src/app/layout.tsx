import type { Metadata } from "next";
import { JetBrains_Mono, TASA_Orbiter } from "next/font/google";
import "./globals.css";

const orbiter = TASA_Orbiter({ variable: "--font-orbiter", subsets: ["latin"] });
const jetbrains = JetBrains_Mono({ variable: "--font-jetbrains", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "MS Audio",
  description: "합창이 빠져도 반주는 그대로. 합창 구간까지 꽉 찬 MR을 만듭니다.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="ko" className={`${orbiter.variable} ${jetbrains.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col bg-bg text-text font-sans">{children}</body>
    </html>
  );
}
