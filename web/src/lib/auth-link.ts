/** 오른쪽 위 계정 링크 종류. 로그인 안 했거나 Beta 익명 계정이면 '로그인', 구글 계정이면 '내 작업'. */
export function authLinkKind(user: { is_anonymous?: boolean } | null): "login" | "app" {
  if (!user || user.is_anonymous) return "login";
  return "app";
}
