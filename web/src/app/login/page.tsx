import { Suspense } from "react";
import { LoginButton } from "./login-button";

export default function LoginPage({ searchParams }: PageProps<"/login">) {
  return (
    <main className="flex flex-1 flex-col items-center justify-center gap-6 px-4 text-center">
      <p className="font-mono text-sm text-text-sub">Ladida Lab</p>
      <h1 className="text-3xl font-semibold">로그인</h1>
      <p className="text-text-sub">가입하면 2곡을 무료로 만들 수 있습니다.</p>
      <Suspense fallback={null}>
        <LoginArea searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

async function LoginArea({ searchParams }: Pick<PageProps<"/login">, "searchParams">) {
  const sp = await searchParams;
  const next = typeof sp.next === "string" ? sp.next : null;
  return (
    <>
      {sp.error && <p className="text-accent">로그인에 실패했습니다. 다시 시도해 주세요.</p>}
      <LoginButton next={next} />
    </>
  );
}
