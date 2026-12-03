import { createServerClient } from "@supabase/ssr";
import { NextResponse, type NextRequest } from "next/server";
import { LANG_COOKIE, isBot, redirectTarget } from "@/lib/i18n";

// 요청마다 Supabase 세션 쿠키를 갱신한다.
export async function proxy(request: NextRequest) {
  // 첫 접속 언어: 직접 고른 언어(쿠키) → 접속 국가(한국=한국어, 그 밖=영어). 검색엔진 로봇은 옮기지 않는다.
  if (!isBot(request.headers.get("user-agent"))) {
    const target = redirectTarget(request.nextUrl.pathname, {
      cookie: request.cookies.get(LANG_COOKIE)?.value,
      country: request.headers.get("x-vercel-ip-country"),
      acceptLanguage: request.headers.get("accept-language"),
    });
    if (target) {
      const url = request.nextUrl.clone();
      url.pathname = target;
      return NextResponse.redirect(url, 307);
    }
  }

  let response = NextResponse.next({ request });
  const supabase = createServerClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
    {
      cookies: {
        getAll() {
          return request.cookies.getAll();
        },
        setAll(cookiesToSet, headers) {
          for (const { name, value } of cookiesToSet) request.cookies.set(name, value);
          response = NextResponse.next({ request });
          for (const { name, value, options } of cookiesToSet) response.cookies.set(name, value, options);
          for (const [key, value] of Object.entries(headers ?? {})) response.headers.set(key, value);
        },
      },
    },
  );

  // 세션 쿠키 갱신만 한다. Beta는 로그인 없이(익명 사용자) 쓰므로 /app을 로그인으로 보내지 않는다.
  // 익명 사용자는 /app 화면이 만들고, 실제 권한은 DB의 RLS가 지킨다.
  await supabase.auth.getClaims();
  return response;
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico|.*\.(?:svg|png|jpg|jpeg|gif|webp)$).*)"],
};
