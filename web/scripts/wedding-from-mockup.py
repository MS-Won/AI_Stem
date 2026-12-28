"""웨딩 시안(docs/company/design/*.html)을 /wedding 화면으로 옮긴다.

홈: 본문 HTML → src/app/(ko)/wedding/home-html.ts, CSS → wedding.css(.ldw .hm 아래)
만들기: CSS만 → wedding.css(.ldw .mk 아래). 화면 구조는 React 컴포넌트가 같은 클래스 이름으로 그린다.
실행: 저장소 루트에서 python web/scripts/wedding-from-mockup.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DESIGN = ROOT / "docs/company/design"
OUT = ROOT / "web/src/app/(ko)/wedding"


def scoped(css: str, prefix: str) -> str:
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r":root\{[^}]*\}", "", css)  # 토큰은 base에서 한 번만

    def fix(m):
        if m.group(1).strip().startswith("@"):
            return m.group(0)
        out = []
        for sel in m.group(1).split(","):
            sel = sel.strip()
            if sel.startswith("@") or sel in ("from", "to") or re.match(r"^\d", sel):
                out.append(sel)
            elif sel in ("*", "body", "html"):
                out.append(prefix if sel != "*" else prefix + " *")
            else:
                out.append(f"{prefix} {sel}")
        return ",".join(out) + "{"

    return re.sub(r"([^{}]+)\{", fix, css)


def tokens(css: str) -> str:
    return re.search(r":root(\{[^}]*\})", css).group(1)


home = (DESIGN / "2026-12-14-wedding-voltra.html").read_text(encoding="utf-8")
make = (DESIGN / "2026-12-14-wedding-make.html").read_text(encoding="utf-8")
home_css = re.search(r"<style>(.*?)</style>", home, re.S).group(1)
make_css = re.search(r"<style>(.*?)</style>", make, re.S).group(1)

base = ".ldw" + tokens(home_css).replace("}", "--accent-soft:rgba(255,61,127,.14);--f-ko:\"Do Hyeon\",sans-serif;}") + "\n.ldw{min-height:100vh;width:100%;word-break:keep-all;overflow-wrap:break-word}\n"
css = base + scoped(home_css, ".ldw .hm") + "\n" + scoped(make_css, ".ldw .mk") + "\n"
css += ".ldw .mk{min-height:100vh;display:flex;flex-direction:column}.ldw .mk main{flex:1;width:100%}\n"
css = css.replace(" url() ", " ")
(OUT / "wedding.css").write_text(css, encoding="utf-8")

body = re.search(r"<body>(.*?)</body>", home, re.S).group(1)
body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
for a, b in [
    ("file:///C:/Users/User/Desktop/KakaoTalk_20261214_223653.jpg", "/wedding/hero.jpg"),
    ("2026-12-14-wedding-make.html", "/wedding/make"),
    ('<a class="logo" href="#">', '<a class="logo" href="/wedding">'),
    ('<li><a href="#">많이 부르는 축가</a></li><li><a href="#">자주 묻는 것</a></li>',
     '<li><a href="/wedding-mr">축가 MR 준비하는 법</a></li><li><a href="/wedding/guide/key-down">축가 MR 키 낮추기</a></li><li><a href="/wedding/guide">축가 안내 모음</a></li>'),
    ('<li><a href="#">보컬 제거</a></li><li><a href="#">악기 분리</a></li><li><a href="#">키 조절</a></li>',
     '<li><a href="/">보컬 제거</a></li><li><a href="/stem">악기 분리</a></li><li><a href="/guides/instrumental-version-copyright">MR 저작권 Q&amp;A</a></li>'),
    ('<li><a href="#">이용약관</a></li><li><a href="#">개인정보 처리방침</a></li><li><a href="#">문의</a></li>',
     '<li><a href="/terms">이용약관</a></li><li><a href="/privacy">개인정보 처리방침</a></li><li><a href="mailto:hello@ladidalab.com">문의</a></li>'),
    # 후원: 카카오페이 송금코드(대표 12-16, web/src/lib/donate.ts와 같은 주소)
    ('<a class="btn" href="#">후원하기</a>',
     '<a class="btn" href="https://qr.kakaopay.com/FedHeL5LJ" target="_blank" rel="noopener noreferrer">카카오페이로 후원하기</a>'),
]:
    body = body.replace(a, b)
(OUT / "home-html.ts").write_text(
    "// 자동 생성: web/scripts/wedding-from-mockup.py (시안 docs/company/design/2026-12-14-wedding-voltra.html)\n"
    f"export const HOME_HTML = {json.dumps(body.strip(), ensure_ascii=False)};\n",
    encoding="utf-8",
)
print("ok")
