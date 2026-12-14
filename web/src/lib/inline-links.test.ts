import { describe, expect, it } from "vitest";
import { inlineLinks, splitInlineLinks } from "@/lib/inline-links";

describe("문장 속 링크 [글자](/주소)", () => {
  it("글자와 링크 조각으로 나눈다", () => {
    expect(splitInlineLinks("축가는 [축가 MR](/wedding-mr)에 정리했어요.")).toEqual([
      { text: "축가는 " },
      { text: "축가 MR", href: "/wedding-mr" },
      { text: "에 정리했어요." },
    ]);
  });
  it("링크가 없으면 한 조각", () => {
    expect(splitInlineLinks("그냥 문장")).toEqual([{ text: "그냥 문장" }]);
  });
  it("안쪽 주소만 링크로 본다(바깥 주소는 글자 그대로)", () => {
    expect(splitInlineLinks("[x](https://evil.com)")).toEqual([{ text: "[x](https://evil.com)" }]);
  });
  it("문장에 든 주소 목록", () => {
    expect(inlineLinks("[a](/hymn-mr) 그리고 [b](/drum-mr)")).toEqual(["/hymn-mr", "/drum-mr"]);
  });
});
