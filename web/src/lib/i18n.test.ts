import { describe, expect, it } from "vitest";
import { isBot, langOfPath, localePath, pickLang, redirectTarget, suggestLang } from "@/lib/i18n";

describe("언어 고르기", () => {
  it("직접 고른 언어(쿠키)가 가장 먼저", () => {
    expect(pickLang({ cookie: "en", country: "KR" })).toBe("en");
    expect(pickLang({ cookie: "ko", country: "US" })).toBe("ko");
  });

  it("쿠키가 없으면 접속 국가: 한국은 한국어, 그 밖은 영어", () => {
    expect(pickLang({ country: "KR" })).toBe("ko");
    expect(pickLang({ country: "US" })).toBe("en");
    expect(pickLang({ country: "JP" })).toBe("en");
  });

  it("국가를 모르면 브라우저 언어, 그것도 없으면 한국어", () => {
    expect(pickLang({ acceptLanguage: "ko-KR,ko;q=0.9,en;q=0.8" })).toBe("ko");
    expect(pickLang({ acceptLanguage: "en-US,en;q=0.9" })).toBe("en");
    expect(pickLang({})).toBe("ko");
  });

  it("이상한 쿠키 값은 무시", () => {
    expect(pickLang({ cookie: "fr", country: "US" })).toBe("en");
  });
});

describe("언어별 주소", () => {
  it("한국어는 그대로, 영어는 /en을 앞에", () => {
    expect(localePath("/", "en")).toBe("/en");
    expect(localePath("/voice-cut", "en")).toBe("/en/voice-cut");
    expect(localePath("/en/voice-cut", "ko")).toBe("/voice-cut");
    expect(localePath("/en", "ko")).toBe("/");
    expect(localePath("/en/terms", "en")).toBe("/en/terms");
  });

  it("가이드 목록과 글도 두 언어 주소가 있다", () => {
    expect(localePath("/guides", "en")).toBe("/en/guides");
    expect(localePath("/en/guides/choir-mr-sounds-empty", "ko")).toBe("/guides/choir-mr-sounds-empty");
    expect(langOfPath("/guides/choir-mr-sounds-empty")).toBe("ko");
    expect(langOfPath("/guidesx")).toBe(null);
    expect(redirectTarget("/guides/choir-mr-sounds-empty", { cookie: "en" })).toBe("/en/guides/choir-mr-sounds-empty");
  });

  it("작업 화면처럼 영어 주소가 따로 없는 곳은 주소를 바꾸지 않는다", () => {
    expect(localePath("/app", "en")).toBe("/app");
    expect(localePath("/app/jobs/abc", "ko")).toBe("/app/jobs/abc");
    expect(localePath("/login", "en")).toBe("/login");
  });

  it("주소로 언어를 안다", () => {
    expect(langOfPath("/en")).toBe("en");
    expect(langOfPath("/en/stem")).toBe("en");
    expect(langOfPath("/english")).toBe(null);
    expect(langOfPath("/stem")).toBe("ko");
    expect(langOfPath("/app")).toBe(null);
  });
});

describe("언어 이동(12-28: 접속 국가로 자동 이동하지 않음, 직접 고른 언어만)", () => {
  it("직접 고른 언어(쿠키)가 다를 때만 그 언어 주소로", () => {
    expect(redirectTarget("/voice-cut", { cookie: "en" })).toBe("/en/voice-cut");
    expect(redirectTarget("/en", { cookie: "ko" })).toBe("/");
    expect(redirectTarget("/en", { cookie: "en", country: "KR" })).toBe(null);
  });

  it("고른 언어가 없으면 접속 국가·브라우저 언어로 옮기지 않는다(구글: 추측으로 자동 이동 금지)", () => {
    expect(redirectTarget("/voice-cut", { country: "US" })).toBe(null);
    expect(redirectTarget("/", { country: "US", acceptLanguage: "en-US" })).toBe(null);
    expect(redirectTarget("/en", { country: "KR" })).toBe(null);
    expect(redirectTarget("/en", { cookie: "fr", country: "KR" })).toBe(null);
  });

  it("대신 안내 띠로 다른 언어를 권한다: 고른 언어가 없고 브라우저 언어가 페이지와 다를 때", () => {
    expect(suggestLang("/mr-key", ["en-US", "en"], null)).toBe("en");
    expect(suggestLang("/en/mr-key", ["ko-KR"], undefined)).toBe("ko");
    expect(suggestLang("/en/mr-key", ["en-GB"], null)).toBe(null);
    expect(suggestLang("/mr-key", ["ko"], null)).toBe(null);
    expect(suggestLang("/mr-key", ["en-US"], "ko")).toBe(null);
    expect(suggestLang("/app", ["en-US"], null)).toBe(null);
    expect(suggestLang("/wedding", ["en-US"], null)).toBe(null);
    expect(suggestLang("/mr-key", [], null)).toBe(null);
  });

  it("이미 맞는 언어거나 작업 화면이면 그대로", () => {
    expect(redirectTarget("/", { cookie: "ko" })).toBe(null);
    expect(redirectTarget("/en/stem", { cookie: "en" })).toBe(null);
    expect(redirectTarget("/app", { cookie: "en" })).toBe(null);
  });

  it("검색엔진 로봇은 옮기지 않는다(두 언어 모두 검색에 잡히게)", () => {
    expect(isBot("Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)")).toBe(true);
    expect(isBot("Mozilla/5.0 (compatible; Yeti/1.1; +https://naver.me/spd)")).toBe(true);
    expect(isBot("Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/140.0")).toBe(false);
    // 서치콘솔 '실제 URL 테스트'와 구글 보조 크롤러는 이름에 bot이 없다
    expect(isBot("Mozilla/5.0 (compatible; Google-InspectionTool/1.0;)")).toBe(true);
    expect(isBot("Mozilla/5.0 (compatible; GoogleOther)")).toBe(true);
  });
});
