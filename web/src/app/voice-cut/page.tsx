import Link from "next/link";

export default function VoiceCutPage() {
  return (
    <main className="flex-1 flex flex-col items-center px-6 py-16 gap-10">
      <div className="w-full max-w-xl flex flex-col gap-8">
        <Link href="/" className="font-mono text-xs text-ink-dim hover:text-accent">
          ← MS Audio
        </Link>

        <div className="flex flex-col gap-2">
          <h1 className="text-2xl font-semibold">보컬 제거</h1>
          <p className="text-sm text-ink-dim leading-relaxed">
            곡 하나를 올리면 반주만 남은 MR을 만들어 드립니다.
            <br />
            합창 구간에서도 반주가 비어 들리지 않도록 자동으로 복구합니다.
          </p>
        </div>

        <div className="rounded-xl border border-dashed border-line bg-surface px-6 py-14 flex flex-col items-center gap-3 text-center">
          <span className="text-ink-dim text-sm">파일을 올려주세요 — MP3, WAV</span>
          <button
            type="button"
            disabled
            className="font-mono text-xs rounded-full px-4 py-2 border border-line text-ink-dim cursor-not-allowed"
            title="처리 엔진 연결 전 — 준비 중"
          >
            [ 업로드 ]
          </button>
        </div>

        <p className="font-mono text-xs text-ink-dimmer">무료로 2곡까지 사용할 수 있습니다.</p>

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
