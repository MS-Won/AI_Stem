import type { Metadata } from "next";
import { HOME_HTML } from "./home-html";

export const metadata: Metadata = {
  title: "Ladida Wedding · 축가 MR 만들기",
  description:
    "원곡 음원을 업로드하면 보컬을 제거하고, 내 음역대에 맞춰 키를 조절해 식장에서 바로 재생할 수 있는 축가 MR을 만들어 드립니다. 연습용 MR도 함께.",
  alternates: { canonical: "/wedding" },
  openGraph: { title: "Ladida Wedding · 가장 특별한 순간을 위한 당신의 노래", url: "/wedding", images: ["/wedding/hero.jpg"] },
};

/** 축가 소개(홈). 기능은 '축가 MR 만들기'(/wedding/make)부터. 본문은 시안을 옮긴 정적 HTML. */
export default function WeddingHome() {
  return <div className="hm" dangerouslySetInnerHTML={{ __html: HOME_HTML }} />;
}
