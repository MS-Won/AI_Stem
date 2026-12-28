import { describe, expect, it } from "vitest";
import { pageMetadata, privateMetadata } from "@/lib/page-meta";
import { existsSync, readFileSync } from "node:fs";

describe("언어별 페이지 정보(검색엔진)", () => {
  it("영어 페이지는 영어 제목과 두 언어 주소를 알린다", () => {
    const m = pageMetadata("voiceCut", "en");
    expect(m.title).toEqual({ absolute: "Vocal Remover · Make an Instrumental (Free Beta) | Ladida Lab" });
    expect(m.alternates).toEqual({
      canonical: "/en/voice-cut",
      languages: { ko: "/voice-cut", en: "/en/voice-cut", "x-default": "/en/voice-cut" },
    });
    expect(m.openGraph).toMatchObject({ locale: "en_US", url: "/en/voice-cut" });
  });

  it("12-28 얇은 페이지(준비 중 /balance, 짧은 도구 소개 /stem·/voice-cut)는 검색 제외, 링크는 따라가게", () => {
    for (const p of ["balance", "stem", "voiceCut"] as const) {
      for (const lang of ["ko", "en"] as const) expect(pageMetadata(p, lang).robots).toEqual({ index: false, follow: true });
    }
    expect(pageMetadata("mrKey", "en").robots).toBeUndefined();
    expect(pageMetadata("home", "ko").robots).toBeUndefined();
  });

  it("한국어 첫 화면은 지금 제목 그대로", () => {
    const m = pageMetadata("home", "ko");
    expect(m.title).toEqual({ absolute: "보컬제거 · AI 음원 분리 — 반주까지 복구하는 고퀄리티 Stem | Ladida Lab" });
    expect(m.alternates?.canonical).toBe("/");
    expect(m.alternates?.languages).toMatchObject({ en: "/en" });
  });

  it("로그인·작업 화면은 검색 제외(링크는 따라가게), 자기 제목을 갖는다", () => {
    const m = privateMetadata("MR·Stem 만들기 작업 화면");
    expect(m.robots).toEqual({ index: false, follow: true });
    expect(m.title).toBe("MR·Stem 만들기 작업 화면");
    expect(m.alternates).toBeUndefined();
  });

  it("루트 레이아웃은 모든 화면의 대표 주소를 홈으로 덮지 않는다", () => {
    const src = readFileSync("src/components/RootShell.tsx", "utf8");
    expect(src).not.toMatch(/canonical:\s*"\/"/);
  });

  it("영어 페이지(/en)는 html lang=en, 나머지는 ko로 나간다(루트 레이아웃 두 개)", () => {
    expect(readFileSync("src/app/en/layout.tsx", "utf8")).toMatch(/<RootShell lang="en">/);
    expect(readFileSync("src/app/(ko)/layout.tsx", "utf8")).toMatch(/<RootShell lang="ko">/);
    expect(existsSync("src/app/layout.tsx")).toBe(false);
  });
});
