import { ImageResponse } from "next/og";

// 링크 공유 미리보기(카카오톡·SNS). 기본 글꼴에 한글이 없어 영문만 쓴다.
export const alt = "Ladida Lab — AI Voice Removal & Stem Recovery";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpengraphImage() {
  const bars = [0.35, 0.7, 1, 0.55, 0.8, 0.45, 0.9, 0.6];
  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", justifyContent: "center", padding: 80, background: "#151515", color: "#f2f2f2" }}>
        <div style={{ display: "flex", alignItems: "flex-end", gap: 14, height: 120, marginBottom: 48 }}>
          {bars.map((h, i) => (
            <div key={i} style={{ width: 22, height: 120 * h, borderRadius: 11, background: i === 2 || i === 6 ? "#ff4a5f" : "#5b6270" }} />
          ))}
        </div>
        <div style={{ fontSize: 76, fontWeight: 800, lineHeight: 1.1 }}>AI Voice Removal,</div>
        <div style={{ fontSize: 76, fontWeight: 800, lineHeight: 1.1, color: "#ff4a5f" }}>with Recovery.</div>
        <div style={{ fontSize: 34, marginTop: 36, color: "#a8aeb8" }}>High-quality stems · Full choir MR · Ladida Lab Beta</div>
      </div>
    ),
    size,
  );
}
