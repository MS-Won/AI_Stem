import { describe, expect, it } from "vitest";
import { keyLabel, scoreDownloads, scoreFileName, scorePages, scoreState } from "./score-view";

const P = "u/j";
const paths = {
  mr_restored_mp3: `${P}/mr_restored.mp3`,
  score_pdf: `${P}/score_piano.pdf`,
  score_musicxml: `${P}/score_piano.musicxml`,
  score_midi: `${P}/score_piano.mid`,
  score_mp3: `${P}/score_piano.mp3`,
  score_page_1: `${P}/score_piano-1.png`,
  score_page_2: `${P}/score_piano-2.png`,
};

describe("scoreState", () => {
  it("악보 PDF가 있으면 ready", () => {
    expect(scoreState(paths, { score: { tempo: 89, key: "F major", notes: 800, pages: 2 } })).toBe("ready");
  });
  it("피아노가 거의 없는 곡이면 noPiano", () => {
    expect(scoreState({}, { score_skipped: "no_piano" })).toBe("noPiano");
  });
  it("그 밖의 건너뜀은 failed", () => {
    for (const r of ["error", "storage", "upload_error", "renderer_missing"]) {
      expect(scoreState({}, { score_skipped: r })).toBe("failed");
    }
  });
  it("악보와 무관한 작업(보컬 제거·피아노 트랙 없음)은 none", () => {
    expect(scoreState({ mr_restored_mp3: "x" }, {})).toBe("none");
    expect(scoreState({}, { score_skipped: "no_piano_stem" })).toBe("none");
  });
});

describe("scorePages", () => {
  it("1쪽부터 빠진 쪽 앞까지 순서대로", () => {
    expect(scorePages({ ...paths, score_page_4: "x" })).toEqual([`${P}/score_piano-1.png`, `${P}/score_piano-2.png`]);
  });
});

describe("scoreDownloads", () => {
  it("PDF가 먼저(주 버튼), MusicXML, MIDI", () => {
    const d = scoreDownloads(paths, "ko");
    expect(d.map((x) => x.key)).toEqual(["score_pdf", "score_musicxml", "score_midi"]);
    expect(d[0].primary).toBe(true);
    expect(d[1].label).toContain("MusicXML");
  });
});

describe("scoreFileName", () => {
  it("원래 이름 + (피아노 악보) + 확장자", () => {
    expect(scoreFileName("선물.mp3", "score_pdf", "ko")).toBe("선물 (피아노 악보).pdf");
    expect(scoreFileName("a.b.wav", "score_musicxml", "en")).toBe("a.b (piano score).musicxml");
    expect(scoreFileName("x.mp3", "score_midi", "ko")).toBe("x (피아노 악보).mid");
  });
});

describe("keyLabel", () => {
  it("music21 조성 이름을 읽기 쉽게", () => {
    expect(keyLabel("F major", "ko")).toBe("F장조");
    expect(keyLabel("c# minor", "ko")).toBe("C♯단조");
    expect(keyLabel("B- major", "en")).toBe("B♭ major");
    expect(keyLabel("", "ko")).toBe("");
  });
});
