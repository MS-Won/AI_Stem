import { Suspense } from "react";
import type { Metadata } from "next";
import { JetBrains_Mono, TASA_Orbiter } from "next/font/google";
import { Analytics } from "@vercel/analytics/next";
import { VisitBeacon } from "@/components/VisitBeacon";
import { SITE_DESCRIPTION, SITE_KEYWORDS, SITE_NAME, SITE_TITLE, siteUrl, NAVER_SITE_VERIFICATION } from "@/lib/site";
import "@/app/globals.css";

const orbiter = TASA_Orbiter({ variable: "--font-orbiter", subsets: ["latin"] });
const jetbrains = JetBrains_Mono({ variable: "--font-jetbrains", subsets: ["latin"] });

/** 한국어·영어 루트 레이아웃이 같이 쓰는 기본 메타데이터. 영어는 openGraph.locale만 바꾼다. */
export const baseMetadata: Metadata = {
  metadataBase: new URL(siteUrl()),
  title: { default: SITE_TITLE, template: `%s | ${SITE_NAME}` },
  description: SITE_DESCRIPTION,
  keywords: SITE_KEYWORDS,
  applicationName: SITE_NAME,
  openGraph: {
    type: "website",
    locale: "ko_KR",
    siteName: SITE_NAME,
    title: SITE_TITLE,
    description: SITE_DESCRIPTION,
    url: "/",
  },
  twitter: { card: "summary_large_image", title: SITE_TITLE, description: SITE_DESCRIPTION },
  verification: { other: { "naver-site-verification": NAVER_SITE_VERIFICATION } },
};

/** html·body 틀. lang을 페이지 언어에 맞춰 내보내려고 루트 레이아웃을 (ko)와 en 두 개로 나눴다(12-14). */
export function RootShell({ lang, children }: { lang: "ko" | "en"; children: React.ReactNode }) {
  return (
    <html lang={lang} className={`${orbiter.variable} ${jetbrains.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col bg-bg text-text font-sans">
        {children}
        <Analytics />
        <Suspense fallback={null}>
          <VisitBeacon />
        </Suspense>
      </body>
    </html>
  );
}
