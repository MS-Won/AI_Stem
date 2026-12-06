import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { LogoMark } from "@/components/SiteHeader";
import { FeatureBox } from "@/components/FeatureBox";

// 대표 결정 12-06: 로고 L1(디·다 음표), 기능 아이콘 I1(가는 선).
// L1의 표지: 이음줄 polygon + 빨간 음표 머리(circle, accent).
const L1_BEAM = "20,13.5 51,6 51,15 20,22.5";

describe("L1 로고 마크", () => {
  it("상단 로고는 이음줄과 빨간 음표 머리를 그린다", () => {
    const html = renderToStaticMarkup(createElement(LogoMark));
    expect(html).toContain(L1_BEAM);
    expect(html).toContain('fill="var(--accent)"');
    expect(html).toMatch(/<circle[^>]*cx="42"/);
    expect(html).toContain('viewBox="0 0 64 64"');
  });

  it("등록용 brand SVG 8개는 모두 L1이고 옛 막대가 없다", () => {
    const dir = join(process.cwd(), "public", "brand");
    const svgs = readdirSync(dir).filter((f) => f.endsWith(".svg"));
    expect(svgs).toHaveLength(8);
    for (const f of svgs) {
      const s = readFileSync(join(dir, f), "utf8");
      expect(s, f).toContain(L1_BEAM);
      expect(s, f).not.toContain('rx="1.5"');
    }
  });

  it("앱 아이콘(icon.svg, apple-icon.png)이 있다", () => {
    const app = join(process.cwd(), "src", "app");
    expect(readFileSync(join(app, "icon.svg"), "utf8")).toContain(L1_BEAM);
    expect(existsSync(join(app, "apple-icon.png"))).toBe(true);
  });
});

describe("I1 기능 아이콘", () => {
  const render = (variant: "cut" | "stem" | "balance") =>
    renderToStaticMarkup(
      createElement(FeatureBox, {
        href: "/x", badge: "b", available: true, variant, title: "t", subtitle: "s", description: "d", button: "go",
      }),
    );

  it("MR 만들기: 마이크와 빨간 사선", () => {
    const html = render("cut");
    expect(html).toContain('viewBox="0 0 32 32"');
    expect(html).toContain("M6,5 L26,27");
  });

  it("악기 분리: 세 갈래 선", () => {
    expect(render("stem")).toContain("M13,16 C19,16 19,25 25,25");
  });

  it("음량 밸런싱: 기준선에 정렬된 페이더", () => {
    expect(render("balance")).toContain("M8,4 V28 M16,4 V28 M24,4 V28");
  });
});
