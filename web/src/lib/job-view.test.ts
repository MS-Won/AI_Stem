import { describe, expect, it } from "vitest";
import {
  barCount,
  canCancel,
  DEFAULT_PROCESS_S,
  formatSize,
  hasStems,
  stemTracks,
  addMark,
  choirZones,
  driftFix,
  signedUrlTtl,
  downsamplePeaks,
  estimateProgress,
  isWorkerAsleep,
  pickDroppedFile,
  shouldPoll,
  processingMinutes,
  residualMarks,
  resultDownloads,
  resultState,
  trackGains,
  type Report,
} from "./job-view";

const now = new Date("2026-12-03T12:00:00Z");
const ago = (min: number) => new Date(now.getTime() - min * 60_000).toISOString();

const report = (over: Partial<Report> = {}): Report => ({
  duration_s: 100,
  sections: [],
  residual_spans: [],
  timings_s: {},
  ...over,
});

describe("isWorkerAsleep", () => {
  it("신호가 없으면 쉬는 중", () => expect(isWorkerAsleep(null, now)).toBe(true));
  it("14분 전 신호는 깨어 있음", () => expect(isWorkerAsleep(ago(14), now)).toBe(false));
  it("16분 전 신호는 쉬는 중", () => expect(isWorkerAsleep(ago(16), now)).toBe(true));
});

describe("estimateProgress", () => {
  it("대기", () => expect(estimateProgress("queued", null, now)).toEqual({ fraction: 0, step: 0, remainingMin: 10 }));
  it("시작 1분 뒤는 보컬 분리", () => {
    const p = estimateProgress("processing", ago(1), now, 600);
    expect(p.step).toBe(1);
    expect(p.remainingMin).toBe(9);
  });
  it("5.5분 뒤는 합창 구간 복구", () => expect(estimateProgress("processing", ago(5.5), now, 600).step).toBe(2));
  it("9분 뒤는 남은 보컬 점검", () => expect(estimateProgress("processing", ago(9), now, 600).step).toBe(3));
  it("예상보다 오래 걸리면 95%에서 멈추고 1분 남음", () => {
    const p = estimateProgress("processing", ago(20), now, 600);
    expect(p.fraction).toBe(0.95);
    expect(p.remainingMin).toBe(1);
  });
  it("완료", () => expect(estimateProgress("done", ago(20), now)).toEqual({ fraction: 1, step: 4, remainingMin: 0 }));
});

describe("resultDownloads", () => {
  it("관객 소리 트랙이 있으면 맨 뒤에 받기 버튼이 붙는다(12-14)", () => {
    const d = resultDownloads({ mr_restored_mp3: "b", mr_baseline_mp3: "c", crowd_mp3: "x" });
    expect(d.at(-1)).toMatchObject({ key: "crowd_mp3", label: "관객 소리 · MP3", primary: false });
  });

  it("WAV가 있으면 첫째이고 주 버튼", () => {
    const d = resultDownloads({ mr_restored_wav: "a", mr_restored_mp3: "b", mr_baseline_mp3: "c", report: "r" });
    expect(d.map((x) => x.label)).toEqual(["복구 MR · WAV", "복구 MR · MP3 320k", "일반 분리 MR · MP3"]);
    expect(d[0].primary).toBe(true);
    expect(d[1].primary).toBe(false);
    expect(d.some((x) => x.key === "report")).toBe(false);
  });
  it("FLAC", () => {
    expect(resultDownloads({ mr_restored_flac: "a", mr_restored_mp3: "b" })[0].label).toBe("복구 MR · FLAC");
  });
  it("보컬 MP3가 있으면 맨 끝에", () => {
    const d = resultDownloads({ mr_restored_mp3: "b", mr_baseline_mp3: "c", vocals_mp3: "v" });
    expect(d.map((x) => x.key)).toEqual(["mr_restored_mp3", "mr_baseline_mp3", "vocals_mp3"]);
    expect(d[2].label).toBe("보컬 · MP3");
  });
  it("무손실이 없으면 MP3가 주 버튼", () => {
    const d = resultDownloads({ mr_restored_mp3: "b", mr_baseline_mp3: "c" });
    expect(d[0]).toEqual({ key: "mr_restored_mp3", label: "복구 MR · MP3 320k", primary: true });
  });
});

describe("구간 표시", () => {
  it("합창 구간만 띠로", () => {
    const r = report({ sections: [{ start_s: 10, end_s: 30, kind: "choir" }, { start_s: 40, end_s: 50, kind: "lead" }] });
    expect(choirZones(r)).toEqual([{ leftPct: 10, widthPct: 20 }]);
  });
  it("길이 0이면 없음", () => {
    expect(choirZones(report({ duration_s: 0, sections: [{ start_s: 0, end_s: 1, kind: "choir" }] }))).toEqual([]);
  });
  it("잔여 보컬 표시는 구간 가운데", () => {
    expect(residualMarks(report({ residual_spans: [{ start_s: 25, end_s: 27 }] }))).toEqual([{ leftPct: 26 }]);
  });
});

describe("processingMinutes", () => {
  it("단계 시간 합을 분으로", () => {
    expect(processingMinutes(report({ timings_s: { separate: 255, residual: 189, write: 16 } }))).toBe(7.7);
  });
});

describe("downsamplePeaks", () => {
  it("구간별 최대 절댓값을 0~1로", () => {
    expect(downsamplePeaks(new Float32Array([0, 0.5, -1, 0.25]), 2)).toEqual([0.5, 1]);
  });
  it("무음은 0", () => {
    expect(downsamplePeaks(new Float32Array(8), 4)).toEqual([0, 0, 0, 0]);
  });
});

describe("resultState", () => {
  const later = new Date(now.getTime() + 3600_000).toISOString();
  const earlier = ago(60);
  it("삭제 시각이 있으면 deleted", () =>
    expect(resultState({ status: "done", files_deleted_at: earlier, expires_at: later }, now)).toBe("deleted"));
  it("만료가 지났으면 deleted", () =>
    expect(resultState({ status: "done", files_deleted_at: null, expires_at: earlier }, now)).toBe("deleted"));
  it("만료 전 완료는 ready", () =>
    expect(resultState({ status: "done", files_deleted_at: null, expires_at: later }, now)).toBe("ready"));
  it("처리 중은 not_done", () =>
    expect(resultState({ status: "processing", files_deleted_at: null, expires_at: later }, now)).toBe("not_done"));
});

describe("pickDroppedFile / shouldPoll", () => {
  const f = (name: string) => new File(["x"], name);
  it("놓은 파일이 없으면 null", () => expect(pickDroppedFile([])).toBeNull());
  it("여러 개면 첫 파일", () => {
    const a = f("a.mp3");
    expect(pickDroppedFile([a, f("b.mp3")])).toBe(a);
  });
  it("모두 끝났으면 새로고침 안 함", () => expect(shouldPoll(["done", "failed"])).toBe(false));
  it("대기·처리 중이 있으면 새로고침", () => expect(shouldPoll(["done", "queued"])).toBe(true));
});

describe("플레이어 보조 함수", () => {
  it("막대 수는 폭 안에 들어간다 (390px 폰의 파형 폭 316px)", () => {
    const n = barCount(316);
    expect(n * 1 + (n - 1) * 2).toBeLessThanOrEqual(316);
    expect(barCount(2000)).toBe(120);
    expect(barCount(0)).toBeGreaterThan(0);
  });
  it("어긋남 보정은 음소거된 쪽만, 0.2초 넘을 때만", () => {
    expect(driftFix(10, 10.1, "restored")).toBeNull();
    expect(driftFix(10, 10.3, "restored")).toEqual({ target: "baseline", to: 10 });
    expect(driftFix(10, 10.3, "baseline")).toEqual({ target: "restored", to: 10.3 });
  });
  it("서명 URL은 파일이 지워질 때까지 유효", () => {
    expect(signedUrlTtl(new Date(now.getTime() + 20 * 3600_000).toISOString(), now)).toBe(72000);
    expect(signedUrlTtl(ago(5), now)).toBe(60);
  });
});

describe("addMark", () => {
  it("0.1초 단위로 반올림해 정렬하고 중복은 하나로", () => {
    expect(addMark([30], 12.34)).toEqual([12.3, 30]);
    expect(addMark([12.3], 12.31)).toEqual([12.3]);
  });
  it("최대 20개", () => {
    const many = Array.from({ length: 20 }, (_, i) => i);
    expect(addMark(many, 99)).toHaveLength(20);
  });
});

describe("resultDownloads 영어", () => {
  it("영어 화면에서는 영어 이름", () => {
    const list = resultDownloads({ mr_restored_mp3: "a", mr_baseline_mp3: "b" }, "en");
    expect(list.map((d) => d.label)).toEqual(["Restored · MP3 320k", "Plain separation · MP3"]);
  });
});

describe("작업 취소", () => {
  it("대기·처리 중만 취소할 수 있다", () => {
    expect(canCancel("queued")).toBe(true);
    expect(canCancel("processing")).toBe(true);
    expect(canCancel("done")).toBe(false);
    expect(canCancel("failed")).toBe(false);
    expect(canCancel("canceled")).toBe(false);
  });

  it("취소한 작업은 화면을 새로 고칠 이유가 없다", () => {
    expect(shouldPoll(["canceled", "done"])).toBe(false);
  });

  it("취소한 작업의 결과 화면은 처리 안 됨으로 본다", () => {
    expect(resultState({ status: "canceled", files_deleted_at: null, expires_at: "2099-01-01T00:00:00Z" }, new Date())).toBe("not_done");
  });
});

describe("고른 파일 크기 표시", () => {
  it("MB 소수 한 자리", () => {
    expect(formatSize(12_345_678)).toBe("11.8 MB");
    expect(formatSize(500_000)).toBe("0.5 MB");
  });
});

describe("믹서 (보컬/MR 볼륨·솔로·뮤트)", () => {
  const ch = (volume = 1, mute = false, solo = false) => ({ volume, mute, solo });

  it("기본은 둘 다 그대로", () => {
    expect(trackGains({ vocals: ch(), mr: ch() })).toEqual({ vocals: 1, mr: 1 });
  });
  it("볼륨은 그대로 곱한다", () => {
    expect(trackGains({ vocals: ch(0.3), mr: ch(0.8) })).toEqual({ vocals: 0.3, mr: 0.8 });
  });
  it("뮤트하면 0", () => {
    expect(trackGains({ vocals: ch(1, true), mr: ch() })).toEqual({ vocals: 0, mr: 1 });
  });
  it("솔로가 하나라도 있으면 솔로 아닌 트랙은 0", () => {
    expect(trackGains({ vocals: ch(0.5, false, true), mr: ch() })).toEqual({ vocals: 0.5, mr: 0 });
  });
  it("둘 다 솔로면 둘 다 들린다", () => {
    expect(trackGains({ vocals: ch(1, false, true), mr: ch(1, false, true) })).toEqual({ vocals: 1, mr: 1 });
  });
  it("솔로여도 뮤트가 이긴다", () => {
    expect(trackGains({ vocals: ch(1, true, true), mr: ch() })).toEqual({ vocals: 0, mr: 0 });
  });
  it("볼륨은 0~1로 자른다", () => {
    expect(trackGains({ vocals: ch(-1), mr: ch(3) })).toEqual({ vocals: 0, mr: 1 });
  });
  it("전체 볼륨은 모든 트랙에 곱한다", () => {
    expect(trackGains({ vocals: ch(0.5), mr: ch(1) }, 0.5)).toEqual({ vocals: 0.25, mr: 0.5 });
  });
  it("전체 볼륨도 0~1로 자르고, 뮤트는 그대로 0", () => {
    expect(trackGains({ vocals: ch(1, true), mr: ch(1) }, 2)).toEqual({ vocals: 0, mr: 1 });
    expect(trackGains({ vocals: ch(), mr: ch() }, -1)).toEqual({ vocals: 0, mr: 0 });
  });
});

describe("4트랙 믹서 (보컬·드럼·베이스·그 밖)", () => {
  const ch = (volume = 1, mute = false, solo = false) => ({ volume, mute, solo });
  const four = (over = {}) => ({ vocals: ch(), drums: ch(), bass: ch(), other: ch(), ...over });

  it("드럼 솔로면 드럼만 volume×master", () => {
    expect(trackGains(four({ drums: ch(0.5, false, true) }), 0.5)).toEqual({ vocals: 0, drums: 0.25, bass: 0, other: 0 });
  });
  it("베이스 뮤트+솔로는 0이고, 솔로가 있으므로 나머지도 0", () => {
    expect(trackGains(four({ bass: ch(1, true, true) }))).toEqual({ vocals: 0, drums: 0, bass: 0, other: 0 });
  });
  it("솔로 없으면 모두 그대로", () => {
    expect(trackGains(four({ other: ch(0.3) }))).toEqual({ vocals: 1, drums: 1, bass: 1, other: 0.3 });
  });
});

describe("hasStems", () => {
  const all = { vocals_mp3: "v", drums_mp3: "d", bass_mp3: "b", other_mp3: "o" };
  it("네 트랙이 다 있을 때만 true", () => {
    expect(hasStems(all)).toBe(true);
    expect(hasStems({ vocals_mp3: "v", drums_mp3: "d", bass_mp3: "b" })).toBe(false);
    expect(hasStems({})).toBe(false);
  });
});

describe("resultDownloads 트랙", () => {
  it("보컬 뒤에 드럼·베이스·그 밖", () => {
    const d = resultDownloads({
      other_mp3: "o", bass_mp3: "b", drums_mp3: "d", vocals_mp3: "v", mr_restored_mp3: "r", mr_baseline_mp3: "c",
    });
    expect(d.map((x) => x.key)).toEqual(["mr_restored_mp3", "mr_baseline_mp3", "vocals_mp3", "drums_mp3", "bass_mp3", "other_mp3"]);
    expect(d.slice(3).map((x) => x.label)).toEqual(["드럼 · MP3", "베이스 · MP3", "그 밖 악기 · MP3"]);
    expect(resultDownloads({ drums_mp3: "d", bass_mp3: "b", other_mp3: "o" }, "en").map((x) => x.label)).toEqual([
      "Drums · MP3", "Bass · MP3", "Other instruments · MP3",
    ]);
  });
});

describe("예상 처리 시간", () => {
  it("트랙 분리 시간을 더해 10분", () => expect(DEFAULT_PROCESS_S).toBe(600));
});

describe("Stem v2 피아노·현악", () => {
  const four = { vocals_mp3: "v", drums_mp3: "d", bass_mp3: "b", other_mp3: "o" };
  it("있는 트랙만 순서대로: 보컬·드럼·베이스·피아노·현악·그 밖", () => {
    expect(stemTracks(four)).toEqual(["vocals", "drums", "bass", "other"]);
    expect(stemTracks({ ...four, strings_mp3: "s", piano_mp3: "p" })).toEqual(["vocals", "drums", "bass", "piano", "strings", "other"]);
    expect(stemTracks({ drums_mp3: "d" })).toEqual([]);
  });
  it("다운로드: 베이스 뒤에 피아노·현악, 그 밖은 마지막", () => {
    const d = resultDownloads({ ...four, piano_mp3: "p", strings_mp3: "s", mr_restored_mp3: "r" });
    expect(d.map((x) => x.key).slice(-4)).toEqual(["bass_mp3", "piano_mp3", "strings_mp3", "other_mp3"]);
    expect(d.slice(-3, -1).map((x) => x.label)).toEqual(["피아노 · MP3", "현악 · MP3"]);
    expect(resultDownloads({ piano_mp3: "p", strings_mp3: "s" }, "en").map((x) => x.label)).toEqual(["Piano · MP3", "Strings · MP3"]);
  });
});
