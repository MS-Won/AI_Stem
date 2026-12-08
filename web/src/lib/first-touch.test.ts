import { describe, expect, it } from "vitest";
import {
  FIRST_TOUCH_COOKIE,
  FIRST_TOUCH_MAX_AGE,
  cookieValue,
  decodeFirstTouch,
  encodeFirstTouch,
  firstTouchFrom,
  firstTouchRpcArgs,
  externalLine,
  sourceLabel,
} from "@/lib/first-touch";

const HOST = "ladidalab.com";
const u = (s: string) => new URL(s, "https://ladidalab.com");

describe("첫 방문 유입 경로(UTM·referrer)", () => {
  it("쿠키 이름과 30일 보관", () => {
    expect(FIRST_TOUCH_COOKIE).toBe("ll_src");
    expect(FIRST_TOUCH_MAX_AGE).toBe(60 * 60 * 24 * 30);
  });

  it("utm_* 다섯 개와 랜딩 경로를 읽는다(소문자)", () => {
    const t = firstTouchFrom(
      u("/mr-key?utm_source=Reddit_Choir&utm_medium=community&utm_campaign=beta&utm_content=post01&utm_term=mr"),
      null,
      HOST,
    );
    expect(t).toEqual({
      source: "reddit_choir",
      medium: "community",
      campaign: "beta",
      content: "post01",
      term: "mr",
      ref: null,
      landing: "/mr-key",
    });
  });

  it("referrer는 도메인만(www 뗌), 경로·검색어는 버린다", () => {
    const t = firstTouchFrom(u("/"), "https://www.google.com/search?q=%EB%B3%B4%EC%BB%AC", HOST);
    expect(t?.ref).toBe("google.com");
    expect(t?.source).toBeNull();
    const n = firstTouchFrom(u("/"), "https://m.search.naver.com/search.naver?query=x", HOST);
    expect(n?.ref).toBe("m.search.naver.com");
  });

  it("utm과 referrer가 둘 다 있으면 둘 다 남긴다", () => {
    const t = firstTouchFrom(u("/?utm_source=kin"), "https://kin.naver.com/qna/detail.naver?d1id=1", HOST);
    expect(t?.source).toBe("kin");
    expect(t?.ref).toBe("kin.naver.com");
  });

  it("내 사이트·로그인 돌아오기(구글 계정·Supabase) referrer는 무시", () => {
    expect(firstTouchFrom(u("/app"), "https://ladidalab.com/", HOST)).toBeNull();
    expect(firstTouchFrom(u("/app"), "https://www.ladidalab.com/en", HOST)).toBeNull();
    expect(firstTouchFrom(u("/app"), "https://accounts.google.com/", HOST)).toBeNull();
    expect(firstTouchFrom(u("/app"), "https://abcd.supabase.co/auth/v1/callback", HOST)).toBeNull();
    expect(firstTouchFrom(u("/app"), "https://ai-stem.vercel.app/", "ai-stem.vercel.app")).toBeNull();
  });

  it("아무 것도 없으면 null(직접)", () => {
    expect(firstTouchFrom(u("/"), null, HOST)).toBeNull();
    expect(firstTouchFrom(u("/"), "not a url", HOST)).toBeNull();
    expect(firstTouchFrom(u("/?utm_source="), null, HOST)).toBeNull();
  });

  it("값은 영문·숫자·_.- 만, 64자까지(이상한 글자는 뺀다)", () => {
    const t = firstTouchFrom(u(`/?utm_source=${encodeURIComponent("<script>kakao")}&utm_campaign=${"a".repeat(100)}`), null, HOST);
    expect(t?.source).toBe("scriptkakao");
    expect(t?.campaign).toHaveLength(64);
  });

  it("쿠키로 저장했다가 그대로 읽는다, 깨진 쿠키는 null", () => {
    const t = firstTouchFrom(u("/guides?utm_source=kakao&utm_medium=messenger"), null, HOST)!;
    // Next.js cookies.set이 값을 한 번 더 인코딩하므로 encodeFirstTouch는 날 JSON, 읽을 때는 인코딩된 값
    expect(encodeFirstTouch(t)).toBe(JSON.stringify(t));
    expect(decodeFirstTouch(encodeURIComponent(encodeFirstTouch(t)))).toEqual(t);
    expect(decodeFirstTouch(encodeURIComponent(encodeURIComponent(encodeFirstTouch(t))))).toEqual(t);
    expect(decodeFirstTouch(undefined)).toBeNull();
    expect(decodeFirstTouch("%%%")).toBeNull();
    expect(decodeFirstTouch(encodeURIComponent(JSON.stringify({ x: 1 })))).toBeNull();
  });

  it("쿠키 값을 고쳐 넣어도 읽을 때 다시 걸러낸다", () => {
    const forged = encodeURIComponent(JSON.stringify({ source: "A B<c>", ref: "evil.com/path", landing: "/x?y=1" }));
    expect(decodeFirstTouch(forged)).toMatchObject({ source: "abc", ref: "evil.com", landing: "/x" });
  });

  it("RPC 인자 이름", () => {
    const t = firstTouchFrom(u("/?utm_source=ph"), "https://www.producthunt.com/", HOST)!;
    expect(firstTouchRpcArgs(t)).toEqual({
      p_source: "ph",
      p_medium: null,
      p_campaign: null,
      p_content: null,
      p_term: null,
      p_ref: "producthunt.com",
      p_landing: "/",
    });
  });

  it("관리 화면 표시 이름: direct는 직접, ref:는 도메인", () => {
    expect(sourceLabel("direct")).toBe("직접");
    expect(sourceLabel("kin")).toBe("kin");
    expect(sourceLabel("ref:google.com")).toBe("google.com (referrer)");
  });

  it("document.cookie에서 값 하나 꺼내기", () => {
    expect(cookieValue("a=1; ll_src=%7B%7D; b=2", "ll_src")).toBe("%7B%7D");
    expect(cookieValue("x_ll_src=1", "ll_src")).toBeUndefined();
    expect(cookieValue("", "ll_src")).toBeUndefined();
  });

  it("관리 화면 한 줄 요약", () => {
    expect(externalLine({ users_7d: 3, jobs_7d: 5, keys_7d: 1 })).toBe(
      "최근 7일 외부 사용자 3명 (대표·테스트 계정 제외) · 외부 작업 5건 · 키 변환 1건",
    );
    expect(externalLine(null)).toBe("외부 사용자: 확인 못 함");
  });
});
