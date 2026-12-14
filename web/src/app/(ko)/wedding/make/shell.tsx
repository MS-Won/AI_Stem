import Link from "next/link";

const STEPS = ["원곡 올리기", "MR 조정하기", "완성본 만들기", "받기"] as const;

/** 만들기 화면 공통 틀: 위쪽 메뉴 + 단계 표시. step은 1~4. */
export function MakeShell({ step, children }: { step: 1 | 2 | 3 | 4; children: React.ReactNode }) {
  return (
    <div className="mk">
      <header className="top">
        <div className="row">
          <Link className="logo" href="/wedding">
            LADIDA <span>WEDDING</span>
          </Link>
          <nav>
            <Link href="/wedding#how">사용 방법</Link>
            <Link href="/wedding/make">내 축가</Link>
          </nav>
        </div>
      </header>
      <section className="stepper">
        <div className="wrap">
          <div className="label" style={{ color: "#9a9a9a" }}>
            축가 MR 만들기
          </div>
          <h1>내 축가, 식장에서 바로 재생할 수 있게</h1>
          <ol>
            {STEPS.map((s, i) => (
              <li key={s} className={i + 1 < step ? "done" : i + 1 === step ? "now" : undefined} aria-current={i + 1 === step ? "step" : undefined}>
                STEP {i + 1}
                <b>{s}</b>
              </li>
            ))}
          </ol>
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
