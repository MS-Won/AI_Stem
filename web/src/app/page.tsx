import { FeatureBox } from "@/components/FeatureBox";
import { ModelCredits } from "@/components/ModelCredits";

export default function Home() {
  return (
    <>
    <main className="flex-1 flex flex-col items-center px-6 py-16 gap-16">
      <div className="flex flex-col items-center gap-6 text-center max-w-2xl">
        <div className="flex items-center gap-2 font-mono text-sm text-ink-dim">
          <svg width="20" height="16" viewBox="0 0 20 16" fill="none">
            <rect x="0" y="6" width="3" height="4" fill="var(--wave-plain)" />
            <rect x="5.5" y="2" width="3" height="12" fill="var(--wave-plain-2)" />
            <rect x="11" y="0" width="3" height="16" fill="var(--accent)" />
            <rect x="16.5" y="4" width="3" height="8" fill="var(--wave-plain)" />
          </svg>
          MS Audio
        </div>
        <h1 className="text-3xl sm:text-4xl font-semibold leading-snug">
          반주는 비지 않습니다. 볼륨은 어긋나지 않습니다.
        </h1>
        <p className="text-ink-dim text-base">
          보컬 제거 · 악기 분리 · 볼륨 밸런싱 — 음원 하나 올리고 시작하세요.
        </p>
      </div>

      <div className="w-full max-w-5xl flex flex-col sm:flex-row gap-5">
        <FeatureBox
          href="/voice-cut"
          badge="사용 가능"
          variant="cut"
          title="보컬 제거"
          subtitle="Vocal Removal"
          description="AI 기반 보컬 제거 기술로 원곡에서 보컬을 분리하고, 손상된 부분을 원곡 기준으로 복원하여 완성도 높은 반주 음원을 만들어 냅니다."
          button="보컬 제거 시작"
        />
        <FeatureBox
          href="/stem"
          badge="준비 중"
          variant="stem"
          title="악기 분리"
          subtitle="Stem Separation"
          description="음원의 반주를 보컬, 드럼, 베이스, 스트링 및 그 외 악기로 분리하고 손상된 부분을 복구하여 새로운 편집과 믹싱의 폭을 넓혀줍니다."
          button="준비 중"
        />
        <FeatureBox
          href="/balance"
          badge="준비 중"
          variant="balance"
          title="볼륨 밸런싱"
          subtitle="Volume Balancing"
          description="다수의 오디오 파일을 분석해 음량 차이를 자동으로 보정하고, 전체 파일을 일관된 볼륨으로 정돈합니다."
          button="준비 중"
        />
      </div>
    </main>
    <ModelCredits />
    </>
  );
}
