import { describe, expect, it } from "vitest";
import { isBot, langOfPath, localePath, pickLang, redirectTarget } from "@/lib/i18n";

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
    expect(redirectTarget("/guides/choir-mr-sounds-empty", { country: "US" })).toBe("/en/guides/choir-mr-sounds-empty");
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

describe("첫 접속 이동", () => {
  it("미국에서 한국어 공개 페이지에 오면 영어 주소로", () => {
    expect(redirectTarget("/voice-cut", { country: "US" })).toBe("/en/voice-cut");
    expect(redirectTarget("/", { country: "US" })).toBe("/en");
  });

  it("한국에서 영어 주소에 오면 한국어로, 단 직접 고른 언어는 존중", () => {
    expect(redirectTarget("/en", { country: "KR" })).toBe("/");
    expect(redirectTarget("/en", { country: "KR", cookie: "en" })).toBe(null);
  });

  it("이미 맞는 언어거나 작업 화면이면 그대로", () => {
    expect(redirectTarget("/", { country: "KR" })).toBe(null);
    expect(redirectTarget("/en/stem", { country: "US" })).toBe(null);
    expect(redirectTarget("/app", { country: "US" })).toBe(null);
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
