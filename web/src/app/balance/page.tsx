import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "볼륨 밸런싱 — 준비 중",
  description: "여러 오디오 파일의 음량을 하나로 맞추는 볼륨 밸런싱. 지금은 준비 중.",
  alternates: { canonical: "/balance" },
};

export default function BalancePage() {
  return (
    <main className="flex-1 flex flex-col items-center px-6 py-16 gap-10">
      <div className="w-full max-w-xl flex flex-col gap-6">
        <Link href="/" className="font-mono text-xs text-ink-dim hover:text-accent">
          ← Ladida Lab
        </Link>
        <h1 className="text-2xl font-semibold">볼륨 밸런싱</h1>
        <p className="text-sm text-ink-dim leading-relaxed">
          지금은 준비 중입니다.
          <br />
          여러 파일을 올리면 볼륨을 하나로 맞춰주는 기능을 만들고 있습니다.
        </p>
        <ul className="text-sm text-ink-dim leading-relaxed list-disc pl-5 flex flex-col gap-1">
          <li>기준 선택 — 올린 파일 중 하나를 기준으로 고르면, 나머지 파일들의 볼륨을 그 기준에 맞춥니다.</li>
          <li>자동 — 프로그램이 전체 파일의 평균·적정 볼륨을 스스로 정해서 전체를 맞춥니다.</li>
        </ul>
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
