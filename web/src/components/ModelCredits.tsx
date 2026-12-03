import Link from "next/link";
import { LEGAL_DOCS } from "@/lib/legal";

/** 사이트 하단: Beta 문서 링크와 분리 모델 출처 표기 (engine/MODELS.md, UVR의 크레딧 요청). */
export function ModelCredits() {
  return (
    <footer className="mx-auto flex w-full max-w-[1120px] flex-col gap-2 px-4 pb-10 text-xs text-ink-dimmer sm:px-8">
      <nav className="flex flex-wrap gap-x-4 gap-y-1">
        {LEGAL_DOCS.map((d) => (
          <Link key={d.href} href={d.href} className="text-ink-dim underline-offset-2 hover:underline">
            {d.label}
          </Link>
        ))}
      </nav>
      <p className="m-0">분리 모델: Ultimate Vocal Remover(UVR) 커뮤니티 모델, Mel-Band RoFormer(Kim). 감사합니다.</p>
    </footer>
  );
}
