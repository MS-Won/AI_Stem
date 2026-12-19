import type { Metadata } from "next";
import Link from "next/link";
import { WEDDING_GUIDE_BASE, WEDDING_GUIDES, weddingGuidePath } from "@/lib/wedding-guides";
import { GuideShell } from "./guide-view";

export const metadata: Metadata = {
  title: { absolute: "축가 안내 — 축가 MR 키 낮추기·구하기·줄이기 | Ladida Wedding" },
  description: "축가 MR 키를 낮추는 법, 축가 MR을 구하거나 직접 만드는 법, 1절만 부르게 MR을 짧게 줄이는 법까지 축가 준비에 필요한 내용을 모았어요.",
  alternates: { canonical: WEDDING_GUIDE_BASE },
  openGraph: { title: "축가 안내 · Ladida Wedding", url: WEDDING_GUIDE_BASE, locale: "ko_KR", images: ["/wedding/hero.jpg"] },
};

export default function Page() {
  return (
    <GuideShell h1="축가 안내" lead="축가를 부탁받았거나 직접 부르게 됐다면, 자주 막히는 것부터 하나씩 정리해 두었어요.">
      <nav className="more" style={{ marginTop: 0 }} aria-label="축가 안내 글">
        <ul>
          {WEDDING_GUIDES.map((g) => (
            <li key={g.slug}>
              <Link href={weddingGuidePath(g)}>
                {g.title}
                <small>{g.lead}</small>
              </Link>
            </li>
          ))}
          <li>
            <Link href="/wedding-mr">
              축가 MR 준비하는 법 — 전체 순서
              <small>곡 고르기부터 식장 담당자에게 파일을 보내기까지 한 번에 정리했어요.</small>
            </Link>
          </li>
        </ul>
      </nav>
      <div style={{ marginTop: 36 }}>
        <Link className="btn fill" href="/wedding/make">
          축가 MR 만들기
        </Link>
      </div>
    </GuideShell>
  );
}
