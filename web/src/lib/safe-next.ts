/** 로그인 뒤 이동할 경로. 내부 경로만 허용해 외부 사이트로 보내는 것(open redirect)을 막는다. */
export function safeNextPath(next: string | null): string {
  if (!next || !next.startsWith("/") || next[1] === "/" || next[1] === "\\") return "/app";
  return next;
}
