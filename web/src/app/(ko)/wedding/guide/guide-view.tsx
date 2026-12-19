import Link from "next/link";
import "./guide.css";
import { faqJsonLd } from "@/lib/landing-page";
import { WEDDING_GUIDE_BASE, WEDDING_GUIDES, weddingGuidePath, type WeddingGuide } from "@/lib/wedding-guides";

/** 축가 안내 글 공통 틀: 위쪽 메뉴 + 어두운 머리 + 본문. 만들기 화면(.mk)과 같은 모양. */
export function GuideShell({ crumb, h1, lead, children }: { crumb?: boolean; h1: string; lead: string; children: React.ReactNode }) {
  return (
    <div className="mk gd">
      <header className="top">
        <div className="row">
          <Link className="logo" href="/wedding">
            LADIDA <span>WEDDING</span>
          </Link>
          <nav>
            <Link href={WEDDING_GUIDE_BASE}>축가 안내</Link>
            <Link href="/wedding/make">축가 MR 만들기</Link>
          </nav>
        </div>
      </header>
      <section className="hero">
        <div className="wrap">
          <div className="crumb">
            {crumb ? <Link href={WEDDING_GUIDE_BASE}>축가 안내</Link> : "LADIDA WEDDING"} {crumb ? "›" : ""}
          </div>
          <h1>{h1}</h1>
          <p>{lead}</p>
        </div>
      </section>
      <main className="wrap" style={{ paddingTop: 40, paddingBottom: 40 }}>
        {children}
      </main>
      <footer>
        MADE WITH <span style={{ color: "var(--accent)" }}>♥</span> BY <b>LADIDA LAB</b>
      </footer>
    </div>
  );
}

function StartBox() {
  return (
    <div className="cta">
      <b>원곡만 있으면, 축가 MR은 몇 분이면 돼요</b>
      <span className="muted">보컬 제거 · 키 조절 · 자르기 · 페이드 · 연습용 MR. 지금은 Beta 기간이라 무료, 로그인 없이 바로 시작해요.</span>
      <div>
        <Link className="btn fill" href="/wedding/make">
          축가 MR 만들기
        </Link>
      </div>
    </div>
  );
}

export function GuideArticle({ g }: { g: WeddingGuide }) {
  const others = WEDDING_GUIDES.filter((o) => o.slug !== g.slug);
  return (
    <GuideShell crumb h1={g.h1} lead={g.lead}>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(faqJsonLd(g.faq, "ko")) }} />
      <article>
        {g.sections.map((s) => (
          <section key={s.h}>
            <h2>{s.h}</h2>
            {s.p?.map((t) => <p key={t}>{t}</p>)}
            {s.list && (
              <ol>
                {s.list.map((t) => (
                  <li key={t}>{t}</li>
                ))}
              </ol>
            )}
          </section>
        ))}
      </article>
      <StartBox />
      <section className="faq">
        <h2 style={{ font: "400 24px/1.3 var(--f-ko)", margin: "0 0 8px" }}>자주 묻는 질문</h2>
        {g.faq.map((f) => (
          <details key={f.q}>
            <summary>{f.q}</summary>
            <p>{f.a}</p>
          </details>
        ))}
      </section>
      <nav className="more" aria-label="다른 축가 안내">
        <div className="label">More</div>
        <ul>
          {others.map((o) => (
            <li key={o.slug}>
              <Link href={weddingGuidePath(o)}>
                {o.title}
                <small>{o.lead}</small>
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
    </GuideShell>
  );
}
