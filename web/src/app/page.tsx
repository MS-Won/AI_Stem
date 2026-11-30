import Link from "next/link";

// 임시 랜딩. 시안 v1대로의 랜딩(A/B 플레이어)은 4단계에서 만든다.
export default function Home() {
  return (
    <main className="flex flex-1 flex-col items-center justify-center gap-8 px-4 text-center">
      <p className="font-mono text-sm text-text-sub">MS Audio</p>
      <h1 className="text-4xl font-semibold sm:text-5xl">합창이 빠져도 반주는 그대로.</h1>
      <p className="max-w-md text-text-sub">합창 구간까지 꽉 찬 MR을 만듭니다. 가입하면 2곡 무료.</p>
      <Link href="/login" className="rounded-full bg-accent px-6 py-3 font-semibold text-on-accent">
        시작하기
      </Link>
    </main>
  );
}
