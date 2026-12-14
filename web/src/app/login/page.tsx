import { Suspense } from "react";
import { dict } from "@/lib/dict";
import type { Lang } from "@/lib/i18n";
import { requestLang } from "@/lib/lang-server";
import { LoginButton } from "./login-button";
import { privateMetadata } from "@/lib/page-meta";

export const metadata = privateMetadata("로그인");

export default function LoginPage({ searchParams }: PageProps<"/login">) {
  return (
    <Suspense fallback={null}>
      <LoginBody searchParams={searchParams} />
    </Suspense>
  );
}

async function LoginBody({ searchParams }: Pick<PageProps<"/login">, "searchParams">) {
  const lang: Lang = await requestLang();
  const t = dict(lang).login;
  const sp = await searchParams;
  const next = typeof sp.next === "string" ? sp.next : null;
  return (
    <main lang={lang} className="flex flex-1 flex-col items-center justify-center gap-6 px-4 text-center">
      <p className="font-mono text-sm text-text-sub">Ladida Lab</p>
      <h1 className="text-3xl font-semibold">{t.h1}</h1>
      <p className="text-text-sub">{t.lead}</p>
      {sp.error && <p className="text-accent">{t.failed}</p>}
      <LoginButton next={next} busyLabel={t.moving} label={t.google} />
    </main>
  );
}
