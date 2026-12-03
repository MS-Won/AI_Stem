import { describe, expect, it } from "vitest";
import { LEGAL_DOCS, readLegalDoc } from "@/lib/legal";

describe("Beta 문서", () => {
  it("세 문서를 하단 링크 순서대로 가진다", () => {
    expect(LEGAL_DOCS.map((d) => d.href)).toEqual(["/terms", "/privacy", "/copyright"]);
  });

  it.each(LEGAL_DOCS.map((d) => d.slug))("%s 문서에 채우지 않은 자리표시자가 없다", async (slug) => {
    const md = await readLegalDoc(slug);
    expect(md).toMatch(/^# MS Audio\(Beta\)/);
    expect(md).not.toContain("{{");
    expect(md).toContain("xellos0303@gmail.com");
  });

  it("대표 결정대로 나이 제한 문구가 없다", async () => {
    for (const d of LEGAL_DOCS) expect(await readLegalDoc(d.slug)).not.toContain("14세");
  });
});
