import { describe, expect, it } from "vitest";
import {
  fadeGain,
  peaks,
  cutRange,
  defaultSettings,
  fmtTime,
  planOf,
  setTrim,
  toEdit,
  totalLength,
  settingsFrom,
} from "./wedding";

describe("축가 설정", () => {
  it("기본값은 곡 전체·키 0·페이드 없음·연습용 보컬 -12dB, Basic", () => {
    const s = defaultSettings(200);
    expect(s).toEqual({ key: 0, keep: [[0, 200]], fadeIn: 0, fadeOut: 0, guideDb: -12, tempo: 0 });
    expect(planOf(s)).toBe("basic");
  });

  it("키나 연습용 보컬 크기를 바꾸면 Advanced, 자르기·페이드는 Basic 그대로", () => {
    const s = defaultSettings(200);
    expect(planOf({ ...s, keep: [[5, 180]], fadeIn: 2, fadeOut: 5 })).toBe("basic");
    expect(planOf({ ...s, key: -2 })).toBe("advanced");
    expect(planOf({ ...s, guideDb: -6 })).toBe("advanced");
  });

  it("앞뒤 자르기는 구간 안쪽만 남기고 순서를 지킨다", () => {
    expect(setTrim([[0, 100]], 5, 90, 100)).toEqual([[5, 90]]);
    expect(setTrim([[0, 40], [50, 100]], 10, 80, 100)).toEqual([[10, 40], [50, 80]]);
    expect(setTrim([[0, 100]], -3, 120, 100)).toEqual([[0, 100]]);
  });

  it("간주 빼기는 남은 구간을 둘로 나누고, 1초보다 짧은 조각은 버린다", () => {
    expect(cutRange([[0, 100]], 40, 60)).toEqual([[0, 40], [60, 100]]);
    expect(cutRange([[0, 40], [60, 100]], 30, 70)).toEqual([[0, 30], [70, 100]]);
    expect(cutRange([[0, 100]], 0.5, 20)).toEqual([[20, 100]]);
    expect(cutRange([[0, 100]], 60, 40)).toEqual([[0, 40], [60, 100]]);
  });

  it("완성본 길이는 남은 구간의 합", () => {
    expect(totalLength([[0, 40], [60, 100]])).toBe(80);
  });

  it("워커에 보낼 편집 목록은 곡 길이 안으로 자른다", () => {
    const s = { ...defaultSettings(88.9), keep: [[5, 40], [50, 120]] as [number, number][], fadeIn: 1 as const, fadeOut: 5 as const };
    expect(toEdit(s, 88.9)).toEqual({ keep: [[5, 40], [50, 88.9]], fade_in_s: 1, fade_out_s: 5, tempo_pct: 0 });
  });

  it("저장된 설정이 망가졌으면 기본값으로", () => {
    expect(settingsFrom({ key: 99 }, 100)).toEqual(defaultSettings(100));
    expect(settingsFrom(null, 100)).toEqual(defaultSettings(100));
    const ok = { key: -2, keep: [[0, 50]], fadeIn: 0, fadeOut: 3, guideDb: -20 };
    expect(settingsFrom(ok, 100)).toEqual({ ...ok, tempo: 0 });
  });

  it("시간은 m:ss", () => {
    expect(fmtTime(0)).toBe("0:00");
    expect(fmtTime(226.4)).toBe("3:46");
  });
});

describe("빠르기 ±10% (Advanced)", () => {
  it("기본 0이고 바꾸면 Advanced", () => {
    const s = defaultSettings(100);
    expect(s.tempo).toBe(0);
    expect(planOf({ ...s, tempo: -5 })).toBe("advanced");
  });
  it("편집 목록에 tempo_pct로 실린다", () => {
    expect(toEdit({ ...defaultSettings(100), tempo: 5 }, 100).tempo_pct).toBe(5);
  });
  it("저장값에 없으면 0, 틀리면 기본값", () => {
    const base = { key: 0, keep: [[0, 100]], fadeIn: 0, fadeOut: 0, guideDb: -12 };
    expect(settingsFrom(base, 100).tempo).toBe(0);
    expect(settingsFrom({ ...base, tempo: -10 }, 100).tempo).toBe(-10);
    expect(settingsFrom({ ...base, key: 2, tempo: 7 }, 100).key).toBe(0);
  });
});

describe("파형·페이드 표시", () => {
  it("peaks는 구간별 최대 절댓값(0~1)", () => {
    const d = new Float32Array([0, 0.5, -1, 0.2, 0, 0.1]);
    expect(peaks([d], 3).map((v) => Math.round(v * 100) / 100)).toEqual([0.5, 1, 0.1]);
  });
  it("fadeGain은 완성본 시간 기준으로 시작·끝을 줄인다", () => {
    const keep: [number, number][] = [[10, 20], [30, 40]];
    expect(fadeGain(10, keep, 2, 4)).toBe(0);
    expect(fadeGain(11, keep, 2, 4)).toBeCloseTo(0.5);
    expect(fadeGain(15, keep, 2, 4)).toBe(1);
    expect(fadeGain(38, keep, 2, 4)).toBeCloseTo(0.5);
    expect(fadeGain(25, keep, 2, 4)).toBe(0); // 뺀 구간
    expect(fadeGain(15, keep, 0, 0)).toBe(1);
  });
});
