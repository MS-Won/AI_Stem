import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { ScoreSection, type ScoreView } from "./score-section";

const view: ScoreView = {
  info: { tempo: 89, hits: 1125, pages: 2 },
  mp3Url: "https://x/score_drums.mp3",
  pageUrls: ["https://x/score_drums-1.png", "https://x/score_drums-2.png"],
  downloads: [{ key: "score_drums_pdf", label: "악보 PDF", primary: true, url: "https://x/d.pdf" }],
};

describe("드럼 악보 칸(12-27)", () => {
  it("드럼 제목·빠르기·쪽, 첫 쪽 그림과 받기", () => {
    const html = renderToStaticMarkup(createElement(ScoreSection, { state: "ready", view, lang: "ko", kind: "drums" }));
    expect(html).toContain("드럼 악보 (AI 초안)");
    expect(html).toContain("♩ = 89 · 2쪽");
    expect(html).toContain("드럼 악보 1쪽");
    expect(html).toContain("https://x/d.pdf");
    expect(html).not.toContain("피아노");
  });
  it("드럼이 없는 곡은 안내만", () => {
    const html = renderToStaticMarkup(createElement(ScoreSection, { state: "absent", view: null, lang: "ko", kind: "drums" }));
    expect(html).toContain("드럼이 거의 없는 곡");
  });
  it("피아노 칸은 그대로", () => {
    const piano = { ...view, info: { tempo: 89, key: "F major", pages: 2 } };
    const html = renderToStaticMarkup(createElement(ScoreSection, { state: "ready", view: piano, lang: "ko" }));
    expect(html).toContain("피아노 악보 (AI 초안)");
    expect(html).toContain("F장조");
  });
});
