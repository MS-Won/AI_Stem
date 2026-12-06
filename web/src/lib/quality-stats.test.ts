import { describe, expect, it } from "vitest";
import { aggregate, choirClass, inputClass, parseDays, worst, MIN_SAMPLE, type AnalysisRow } from "./quality-stats";

const row = (fi: Record<string, unknown>, q: Record<string, unknown>): AnalysisRow => ({
  created_on: "2026-12-04",
  schema_version: 1,
  file_info: fi,
  quality: q,
});

describe("inputClass", () => {
  it("PCM·FLAC은 무손실", () => {
    expect(inputClass({ codec: "pcm_s16le", cutoff_hz: 16000 })).toBe("무손실");
    expect(inputClass({ codec: "flac" })).toBe("무손실");
  });
  it("손실 압축은 차단 주파수로 나눈다", () => {
    expect(inputClass({ codec: "mp3", cutoff_hz: 20500 })).toBe("손실·고음질");
    expect(inputClass({ codec: "aac", cutoff_hz: 17500 })).toBe("손실·보통");
    expect(inputClass({ codec: "mp3", cutoff_hz: 15000 })).toBe("손실·저음질");
  });
  it("정보가 없으면 알 수 없음", () => {
    expect(inputClass({})).toBe("알 수 없음");
    expect(inputClass({ codec: "mp3" })).toBe("알 수 없음");
  });
});

describe("choirClass", () => {
  it("합창 비율 5% 넘으면 합창 있음", () => {
    expect(choirClass({ choir_ratio: 0.2 })).toBe("합창 있음");
    expect(choirClass({ choir_ratio: 0.01 })).toBe("합창 없음");
    expect(choirClass({})).toBe("합창 없음");
  });
});

describe("aggregate", () => {
  const rows = [
    row({ codec: "mp3", cutoff_hz: 20000, lufs: -10 }, { choir_ratio: 0.3, hollow_drop_db_median: 4, leftover_vocal_ratio: 0.1, a1_violation_ratio: 0.01 }),
    row({ codec: "mp3", cutoff_hz: 20000, lufs: -12 }, { choir_ratio: 0.3, hollow_drop_db_median: 2, leftover_vocal_ratio: null, a1_violation_ratio: 0.03 }),
    row({ codec: "pcm_s16le" }, { choir_ratio: 0 }),
    row({ codec: "mp3", cutoff_hz: 20000 }, { error: "ValueError" }),
  ];
  const g = aggregate(rows);

  it("입력 품질 × 합창 유무로 묶고 곡 수를 센다", () => {
    const a = g.find((x) => x.input === "손실·고음질" && x.choir === "합창 있음")!;
    expect(a.count).toBe(2);
    expect(g.reduce((s, x) => s + x.count, 0)).toBe(4);
  });
  it("평균은 값이 있는 것만으로 낸다", () => {
    const a = g.find((x) => x.input === "손실·고음질" && x.choir === "합창 있음")!;
    expect(a.hollow).toBeCloseTo(3);
    expect(a.leftover).toBeCloseTo(0.1);
    expect(a.a1).toBeCloseTo(0.02);
    expect(a.lufs).toBeCloseTo(-11);
  });
  it("분석 실패는 따로 센다", () => {
    const e = g.find((x) => x.input === "손실·고음질" && x.choir === "합창 없음")!;
    expect(e.errors).toBe(1);
    expect(e.hollow).toBeNull();
  });
  it("곡 수 많은 순", () => expect(g[0].count).toBe(2));
});

describe("worst", () => {
  it("보컬 구간 꺼짐이 큰 순으로 n개, 값 없는 묶음은 뺀다", () => {
    const g = aggregate([
      row({ codec: "flac" }, { hollow_drop_db_median: 1 }),
      row({ codec: "mp3", cutoff_hz: 15000 }, { hollow_drop_db_median: 6 }),
      row({ codec: "mp3", cutoff_hz: 20000 }, {}),
    ]);
    const w = worst(g, 5);
    expect(w.map((x) => x.input)).toEqual(["손실·저음질", "무손실"]);
  });
  it("MIN_SAMPLE은 30", () => expect(MIN_SAMPLE).toBe(30));
});

describe("parseDays", () => {
  it("7·30·all만 받고 기본 30", () => {
    expect(parseDays("7")).toBe(7);
    expect(parseDays("all")).toBeNull();
    expect(parseDays(undefined)).toBe(30);
    expect(parseDays("999")).toBe(30);
  });
});
