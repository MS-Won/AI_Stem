import { describe, expect, it } from "vitest";
import { KEY_MAX, KEY_MIN, keyDownloadName, keyLabel, keyState, stepKey } from "@/lib/key-change";

describe("MR 키 조절", () => {
  it("범위는 -6..+6", () => {
    expect([KEY_MIN, KEY_MAX]).toEqual([-6, 6]);
  });

  it("한 칸씩 움직이고 범위를 넘지 않는다", () => {
    expect(stepKey(0, -1)).toBe(-1);
    expect(stepKey(6, 1)).toBe(6);
    expect(stepKey(-6, -1)).toBe(-6);
    expect(stepKey(2, 1)).toBe(3);
  });

  it("표시: 0은 원키, 부호 붙임", () => {
    expect(keyLabel(0, "ko")).toBe("원키");
    expect(keyLabel(-2, "ko")).toBe("-2키");
    expect(keyLabel(3, "ko")).toBe("+3키");
    expect(keyLabel(0, "en")).toBe("Original key");
    expect(keyLabel(1, "en")).toBe("+1 semitone");
    expect(keyLabel(-2, "en")).toBe("-2 semitones");
  });

  it("받기 파일 이름은 원래 이름 + 키", () => {
    expect(keyDownloadName("마치 오늘처럼.mp3", -2, "ko")).toBe("마치 오늘처럼 (MR -2키).mp3");
    expect(keyDownloadName("Song.flac", 1, "en")).toBe("Song (Instrumental +1 semitone).mp3");
  });

  it("요청 상태", () => {
    const now = new Date("2026-12-08T12:00:00Z");
    const at = (s: number) => new Date(now.getTime() - s * 1000).toISOString();
    expect(keyState(null, now)).toBe("none");
    expect(keyState({ status: "queued", output_path: null, created_at: at(10) }, now)).toBe("waiting");
    expect(keyState({ status: "processing", output_path: null, created_at: at(10) }, now)).toBe("working");
    expect(keyState({ status: "queued", output_path: null, created_at: at(200) }, now)).toBe("stalled");
    expect(keyState({ status: "done", output_path: "u/j/mr_key_m2.mp3", created_at: at(10) }, now)).toBe("done");
    expect(keyState({ status: "done", output_path: null, created_at: at(10) }, now)).toBe("failed");
    expect(keyState({ status: "failed", output_path: null, created_at: at(10) }, now)).toBe("failed");
  });
});
