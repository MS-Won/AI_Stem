import "./wedding.css";

// Ladida Wedding(축가) 화면 공통 틀. 디자인 토큰은 docs/company/design/2026-12-14-voltra-tokens.md.
// 글꼴은 시안과 같은 이름으로 쓰려고 Google Fonts·Pretendard 스타일시트를 그대로 건다(React 19가 head로 올림).
export default function WeddingLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="ldw">
      <link rel="preconnect" href="https://fonts.googleapis.com" />
      <link
        rel="stylesheet"
        precedence="default"
        href="https://fonts.googleapis.com/css2?family=Oswald:wght@500;700&family=Do+Hyeon&family=Montserrat:wght@600;700&family=IBM+Plex+Mono:wght@400;500&display=swap"
      />
      <link rel="stylesheet" precedence="default" href="https://cdn.jsdelivr.net/npm/pretendard@1.3.9/dist/web/static/pretendard.css" />
      {children}
    </div>
  );
}
