import { cookies, headers } from "next/headers";
import { LANG_COOKIE, pickLang, type Lang } from "@/lib/i18n";

/** 주소에 언어가 없는 화면(/app, /login)의 언어: 쿠키 → 접속 국가 → 브라우저 언어. */
export async function requestLang(): Promise<Lang> {
  const [c, h] = await Promise.all([cookies(), headers()]);
  return pickLang({
    cookie: c.get(LANG_COOKIE)?.value,
    country: h.get("x-vercel-ip-country"),
    acceptLanguage: h.get("accept-language"),
  });
}
