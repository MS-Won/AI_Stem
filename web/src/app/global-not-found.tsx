import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

// 루트 레이아웃이 (ko)·en 두 개라 어디에도 안 맞는 주소의 404는 이 파일이 맡는다.
export const metadata: Metadata = { title: "404 — Ladida Lab", robots: { index: false } };

export default function GlobalNotFound() {
  return (
    <html lang="ko">
      <body className="min-h-full flex flex-col items-center justify-center gap-4 bg-bg text-text font-sans p-8 text-center">
        <h1 className="text-2xl font-bold">페이지를 찾을 수 없어요 · Page not found</h1>
        <Link href="/" className="underline">홈으로</Link>
        <Link href="/en" className="underline">Go to home (English)</Link>
      </body>
    </html>
  );
}
