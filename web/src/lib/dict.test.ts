import { describe, expect, it } from "vitest";
import { DICTS, fill } from "@/lib/dict";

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
