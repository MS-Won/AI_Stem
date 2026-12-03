import { describe, expect, it } from "vitest";
import { LEGAL_DOCS, readLegalDoc } from "@/lib/legal";

describe("Beta 문서", () => {
  it("세 문서를 하단 링크 순서대로 가진다", () => {
    expect(LEGAL_DOCS.map((d) => d.href)).toEqual(["/terms", "/privacy", "/copyright"]);
  });

  it.each(LEGAL_DOCS.map((d) => d.slug))("%s 문서에 채우지 않은 자리표시자가 없다", async (slug) => {
    const md = await readLegalDoc(slug);
    expect(md).toMatch(/^# Ladida Lab\(Beta\)/);
    expect(md).not.toContain("{{");
    expect(md).toContain("xellos0304@gmail.com");
    expect(md).not.toContain("vercel.app");
  });

  it("만 14세 미만 이용 제한은 약관과 처리방침에 근거로만 둔다", async () => {
    expect(await readLegalDoc("terms")).toContain("만 14세 미만은 서비스를 이용할 수 없습니다.");
    expect(await readLegalDoc("privacy")).toContain("## 13. 만 14세 미만 아동");
    expect(await readLegalDoc("copyright")).not.toContain("14세");
  });
});

describe("Beta 문서 영어 번역", () => {
  it.each(LEGAL_DOCS.map((d) => d.slug))("%s 영어 문서가 있고 한국어본이 우선함을 밝힌다", async (slug) => {
    const md = await readLegalDoc(slug, "en");
    expect(md).toMatch(/^# Ladida Lab \(Beta\)/);
    expect(md).not.toContain("{{");
    expect(md).toContain("xellos0304@gmail.com");
    expect(md).toContain("the Korean version prevails");
  });

  it("만 14세 미만 제한은 영어 약관·처리방침에도", async () => {
    expect(await readLegalDoc("terms", "en")).toContain("under the age of 14");
    expect(await readLegalDoc("privacy", "en")).toContain("under the age of 14");
  });
});
