import { createServerClient } from "@supabase/ssr";
import { NextResponse, type NextRequest } from "next/server";
import { LANG_COOKIE, isBot, redirectTarget } from "@/lib/i18n";
import { FIRST_TOUCH_COOKIE, FIRST_TOUCH_MAX_AGE, encodeFirstTouch, firstTouchFrom } from "@/lib/first-touch";

/** 첫 방문 유입 경로를 쿠키(30일)에 남긴다. 이미 있으면 덮지 않는다(첫 터치). 화면 이동(RSC)·로봇은 건너뛴다. */
function captureFirstTouch(request: NextRequest, response: NextResponse) {
  if (request.method !== "GET" || request.headers.get("rsc") || request.cookies.get(FIRST_TOUCH_COOKIE)) return;
  const t = firstTouchFrom(request.nextUrl, request.headers.get("referer"), request.nextUrl.hostname);
  if (!t) return;
  response.cookies.set(FIRST_TOUCH_COOKIE, encodeFirstTouch(t), {
    maxAge: FIRST_TOUCH_MAX_AGE,
    path: "/",
    sameSite: "lax",
    secure: request.nextUrl.protocol === "https:",
  });
}

// 요청마다 Supabase 세션 쿠키를 갱신한다.
export async function proxy(request: NextRequest) {
  // 언어 이동: 직접 고른 언어(쿠키)가 다를 때만(12-28부터 접속 국가로 추측해 옮기지 않음, 대신 안내 띠). 로봇은 옮기지 않는다.
  const bot = isBot(request.headers.get("user-agent"));
  if (!bot) {
    const target = redirectTarget(request.nextUrl.pathname, {
      cookie: request.cookies.get(LANG_COOKIE)?.value,
      country: request.headers.get("x-vercel-ip-country"),
      acceptLanguage: request.headers.get("accept-language"),
    });
    if (target) {
      const url = request.nextUrl.clone();
      url.pathname = target;
      const redirect = NextResponse.redirect(url, 307);
      captureFirstTouch(request, redirect);
      return redirect;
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
  if (!bot) captureFirstTouch(request, response);
  return response;
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico|.*\.(?:svg|png|jpg|jpeg|gif|webp)$).*)"],
};
