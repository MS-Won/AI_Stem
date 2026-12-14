/** 검색용 페이지 문구 속 "[글자](/주소)"를 사이트 안 링크로 쓰기 위한 분해. 바깥 주소는 링크로 만들지 않는다. */
export type InlinePiece = { text: string; href?: string };

const LINK = /\[([^\]]+)\]\((\/[^)\s]*)\)/g;

export function splitInlineLinks(s: string): InlinePiece[] {
  const out: InlinePiece[] = [];
  let last = 0;
  for (const m of s.matchAll(LINK)) {
    if (m.index > last) out.push({ text: s.slice(last, m.index) });
    out.push({ text: m[1], href: m[2] });
    last = m.index + m[0].length;
  }
  if (last < s.length || out.length === 0) out.push({ text: s.slice(last) });
  return out;
}

export function inlineLinks(s: string): string[] {
  return [...s.matchAll(LINK)].map((m) => m[2]);
}
