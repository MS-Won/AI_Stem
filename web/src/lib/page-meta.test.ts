import { describe, expect, it } from "vitest";
import { pageMetadata } from "@/lib/page-meta";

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

  it("한국어 첫 화면은 지금 제목 그대로", () => {
    const m = pageMetadata("home", "ko");
    expect(m.title).toEqual({ absolute: "보컬제거 · AI 음원 분리 — 반주까지 복구하는 고퀄리티 Stem | Ladida Lab" });
    expect(m.alternates?.canonical).toBe("/");
    expect(m.alternates?.languages).toMatchObject({ en: "/en" });
  });
});
