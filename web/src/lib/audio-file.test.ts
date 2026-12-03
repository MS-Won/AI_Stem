import { describe, expect, it } from "vitest";
import { MAX_UPLOAD_BYTES, buildInputPath, checkAudioFile } from "@/lib/audio-file";

describe("checkAudioFile", () => {
  it("한글·#·대문자 확장자 파일을 받고 확장자를 소문자로 돌려준다", () => {
    expect(checkAudioFile("#13 낡은 침대.MP3", 12_000_000)).toEqual({ ok: true, ext: "mp3" });
  });
  it("정확히 50MB는 받는다", () => {
    expect(checkAudioFile("a.wav", MAX_UPLOAD_BYTES)).toEqual({ ok: true, ext: "wav" });
  });
  it("50MB를 넘으면 거절한다", () => {
    expect(checkAudioFile("a.wav", MAX_UPLOAD_BYTES + 1)).toEqual({ ok: false, reason: "파일이 50MB를 넘습니다." });
  });
  it("허용하지 않는 확장자는 거절한다", () => {
    expect(checkAudioFile("a.ogg", 10)).toEqual({ ok: false, reason: "mp3, wav, flac, m4a 파일만 올릴 수 있습니다." });
    expect(checkAudioFile("noext", 10).ok).toBe(false);
  });
  it("빈 파일은 거절한다", () => {
    expect(checkAudioFile("a.mp3", 0)).toEqual({ ok: false, reason: "빈 파일입니다." });
  });
});

describe("buildInputPath", () => {
  it("ASCII 키 <user>/<job>/input.<ext>를 만든다", () => {
    expect(buildInputPath("u1", "j1", "mp3")).toBe("u1/j1/input.mp3");
  });
});

describe("checkAudioFile 영어", () => {
  it("영어 화면에서는 영어 안내", () => {
    expect(checkAudioFile("a.ogg", 10, "en")).toEqual({ ok: false, reason: "Only mp3, wav, flac and m4a files can be uploaded." });
    expect(checkAudioFile("a.mp3", 0, "en")).toEqual({ ok: false, reason: "The file is empty." });
  });
});
