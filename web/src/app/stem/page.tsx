import Link from "next/link";

export default function StemPage() {
  return (
    <main className="flex-1 flex flex-col items-center px-6 py-16 gap-10">
      <div className="w-full max-w-xl flex flex-col gap-6">
        <Link href="/" className="font-mono text-xs text-ink-dim hover:text-accent">
          ← MS Audio
        </Link>
        <h1 className="text-2xl font-semibold">악기 분리 (Stem)</h1>
        <p className="text-sm text-ink-dim leading-relaxed">
          지금은 준비 중입니다.
          <br />
          보컬, 드럼, 베이스, 그 외 악기로 나누는 기능을 만들고 있습니다.
        </p>
        <Link
          href="/voice-cut"
          className="self-start font-mono text-xs rounded-full px-4 py-2 border border-line text-ink hover:text-accent hover:border-accent/60"
        >
          [ 보컬 제거 쓰러 가기 ]
        </Link>
      </div>
    </main>
  );
}
