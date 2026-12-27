import { describe, expect, it } from "vitest";
import { DICTS, appHeading, appLoginHref, appToolOf, fill, jobToolLabel } from "@/lib/dict";

function leaves(v: unknown, path = ""): [string, string][] {
  if (typeof v === "string") return [[path, v]];
  if (Array.isArray(v)) return v.flatMap((x, i) => leaves(x, `${path}[${i}]`));
  return Object.entries(v as Record<string, unknown>).flatMap(([k, x]) => leaves(x, path ? `${path}.${k}` : k));
}

describe("문구 사전", () => {
  it("영어와 한국어 문구 항목이 똑같다", () => {
    expect(leaves(DICTS.en).map(([p]) => p)).toEqual(leaves(DICTS.ko).map(([p]) => p));
  });

  it("영어 문구에 한글이 남아 있지 않다", () => {
    const hangul = leaves(DICTS.en).filter(([, s]) => /[가-힣]/.test(s));
    expect(hangul).toEqual([]);
  });

  it("업로드 가이드는 제목과 항목이 있다(한/영 같은 개수)", () => {
    expect(DICTS.ko.tips.items.length).toBe(3);
    expect(DICTS.en.tips.items.length).toBe(DICTS.ko.tips.items.length);
  });

  it("자리 채우기", () => {
    expect(fill("대기 {n}번째 · 예상 약 {m}분", { n: 2, m: 18 })).toBe("대기 2번째 · 예상 약 18분");
  });

  it("악기 분리는 실제 기능 안내다(준비 중 문구 없음)", () => {
    for (const d of [DICTS.ko, DICTS.en]) {
      for (const text of [d.stem.p1, d.stem.p2, d.meta.stemTitle, d.meta.stemDesc]) {
        expect(text).not.toMatch(/준비 중|coming soon/i);
      }
    }
  });
});

describe("작업 화면 도구(tool=stem)", () => {
  it("tool=stem만 악기 분리로 본다", () => {
    expect(appToolOf("stem")).toBe("stem");
    expect(appToolOf(["stem"])).toBe("stem");
    expect(appToolOf(undefined)).toBe("mr");
    expect(appToolOf("etc")).toBe("mr");
  });

  it("악기 분리면 제목·부제가 5트랙 안내, 아니면 MR 만들기 그대로", () => {
    expect(appHeading("ko", "stem")).toEqual({
      h1: "악기 분리(Stem)",
      sub: "곡을 올리면 보컬·드럼·베이스·피아노·그 밖 악기 5트랙으로 나눠 드려요. MR도 함께 만들어져요.",
    });
    expect(appHeading("en", "stem").h1).toBe("Stem Separation");
    expect(appHeading("ko", "mr")).toEqual({ h1: "보컬 제거", sub: null });
    expect(appHeading("en", "mr")).toEqual({ h1: "Vocal Remover", sub: null });
  });

  it("로그인 후 돌아올 주소에 도구가 남는다", () => {
    expect(appLoginHref("mr")).toBe("/login?next=/app");
    expect(appLoginHref("stem")).toBe("/login?next=%2Fapp%3Ftool%3Dstem");
    expect(appLoginHref("score")).toBe("/login?next=%2Fapp%3Ftool%3Dscore");
  });

  it("들어온 메뉴가 곧 제목: tool=score는 피아노·드럼 악보 만들기(대표 12-26, 드럼 12-27)", () => {
    expect(appToolOf("score")).toBe("score");
    expect(appHeading("ko", "score").h1).toBe("피아노·드럼 악보 만들기");
    expect(appHeading("en", "score").h1).toBe("Piano & Drum Sheet Music");
    expect(appHeading("ko", "score").sub).toContain("코드");
    expect(appHeading("ko", "score").sub).toContain("드럼");
  });
});

describe("작업 종류 표시", () => {
  it("관객 소리 지우기를 고른 작업은 표시가 붙는다(12-14)", () => {
    expect(jobToolLabel({ tool: "mr", crowd: false }, DICTS.ko.jobs)).toBe("MR 분리");
    expect(jobToolLabel({ tool: "mr", crowd: true }, DICTS.ko.jobs)).toBe("MR 분리 · 관객 소리 지움");
    expect(jobToolLabel({ tool: "stem", crowd: true }, DICTS.en.jobs)).toBe("Stem split · Crowd removed");
    expect(jobToolLabel({ tool: "stem" }, DICTS.ko.jobs)).toBe("악기 분리");
    expect(jobToolLabel({ tool: "score" }, DICTS.ko.jobs)).toBe("악보");
    expect(jobToolLabel({ tool: "score" }, DICTS.en.jobs)).toBe("Score");
  });

  it("업로드 화면에 관객 소리 지우기 선택과 주의 문구가 있다", () => {
    expect(DICTS.ko.drop.crowd).toContain("관객 소리 지우기");
    expect(DICTS.ko.drop.crowdHint).toContain("합창");
    expect(DICTS.en.drop.crowd).toMatch(/crowd/i);
  });
});
