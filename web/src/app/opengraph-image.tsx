import { ImageResponse } from "next/og";

// 링크 공유 미리보기(카카오톡·SNS). 기본 글꼴에 한글이 없어 영문만 쓴다.
export const alt = "Ladida Lab — AI Voice Removal & Stem Recovery";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpengraphImage() {
  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", justifyContent: "center", padding: 80, background: "#151515", color: "#f2f2f2" }}>
        {/* 로고 L1 디·다 음표(12-06) + 이름 */}
        <div style={{ display: "flex", alignItems: "center", gap: 28, marginBottom: 48 }}>
          <svg width="120" height="120" viewBox="0 0 64 64">
            <polygon points="20,13.5 51,6 51,15 20,22.5" fill="#fffbeb" />
            <rect x="20" y="15" width="6.5" height="33" fill="#fffbeb" />
            <rect x="44.5" y="9" width="6.5" height="33" fill="#fffbeb" />
            <circle cx="17.5" cy="47.5" r="9" fill="#fffbeb" />
            <circle cx="42" cy="41.5" r="9" fill="#ff4a5f" />
          </svg>
          <div style={{ fontSize: 56, fontWeight: 800, color: "#fffbeb" }}>Ladida Lab</div>
        </div>
        <div style={{ fontSize: 76, fontWeight: 800, lineHeight: 1.1 }}>AI Voice Removal,</div>
        <div style={{ fontSize: 76, fontWeight: 800, lineHeight: 1.1, color: "#ff4a5f" }}>with Recovery.</div>
        <div style={{ fontSize: 34, marginTop: 36, color: "#a8aeb8" }}>High-quality stems · Full choir MR · Ladida Lab Beta</div>
      </div>
    ),
    size,
  );
}
