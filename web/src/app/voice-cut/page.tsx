import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "보컬제거 · MR 만들기 (무료 Beta)",
  description:
    "노래 파일을 올리면 AI가 보컬을 지우고 MR을 만듭니다. 보컬과 함께 비어 버린 반주는 원곡에서 복구해 합창곡도 꽉 찬 MR로. 로그인 없이 무료 Beta.",
  alternates: { canonical: "/voice-cut" },
};

export default function VoiceCutPage() {
  return (
    <main className="flex-1 flex flex-col items-center px-6 py-16 gap-10">
      <div className="w-full max-w-xl flex flex-col gap-8">
        <Link href="/" className="font-mono text-xs text-ink-dim hover:text-accent">
          ← Ladida Lab
        </Link>

        <div className="flex flex-col gap-2">
          <h1 className="text-2xl font-semibold">보컬제거 · MR 만들기</h1>
          <p className="text-sm text-ink-dim leading-relaxed">
            노래 파일 하나를 올리면 AI가 보컬을 지우고 반주만 남은 MR을 만들어 드립니다.
            <br />
            보컬을 지울 때 함께 비어 버린 반주는 원곡에서 다시 복구합니다. 그래서 합창곡도 꽉 찬 MR이 됩니다.
          </p>
        </div>

        <div className="rounded-xl border border-dashed border-line bg-surface px-6 py-14 flex flex-col items-center gap-3 text-center">
          <span className="text-ink-dim text-sm">파일을 올려주세요 — MP3, WAV, FLAC, M4A (50MB 이하)</span>
          <Link
            href="/app"
            className="font-mono text-xs rounded-full px-4 py-2 bg-accent text-accent-ink font-semibold"
          >
            [ 업로드 ]
          </Link>
        </div>

        <p className="font-mono text-xs text-ink-dimmer">지금은 Beta — 로그인 없이 무료로 쓸 수 있습니다. 결과 파일은 24시간 뒤 지워집니다.</p>

        <div className="flex items-start gap-2 rounded-lg border border-line px-4 py-3">
          <span aria-hidden className="text-accent">⚠</span>
          <p className="text-sm text-ink-dim">
            라이브·실황 녹음은 일부 구간이 끊겨 들릴 수 있습니다. 스튜디오 음원을 권장합니다.
          </p>
        </div>
      </div>
    </main>
  );
}
