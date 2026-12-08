import { describe, expect, it } from "vitest";
import { displayName, isDeletedName, jobCardKind, rememberNames, MAX_REMEMBERED } from "./job-names";

describe("isDeletedName", () => {
  it("서버가 24시간 뒤 바꾼 이름을 알아본다", () => {
    expect(isDeletedName("(삭제됨).mp3")).toBe(true);
    expect(isDeletedName("(삭제됨)")).toBe(true);
    expect(isDeletedName("(삭제됨) 낡은 침대.mp3")).toBe(true);
    expect(isDeletedName("낡은 침대.mp3")).toBe(false);
  });
});

describe("rememberNames", () => {
  it("지워지지 않은 이름만 기억한다", () => {
    const out = rememberNames({}, [
      { id: "a", original_name: "곡.mp3" },
      { id: "b", original_name: "(삭제됨).mp3" },
    ]);
    expect(out).toEqual({ a: "곡.mp3" });
  });
  it("이미 기억한 이름을 지운 이름으로 덮지 않는다", () => {
    const out = rememberNames({ b: "원래.mp3" }, [{ id: "b", original_name: "(삭제됨).mp3" }]);
    expect(out).toEqual({ b: "원래.mp3" });
  });
  it("너무 많으면 오래된 것부터 버린다", () => {
    const stored = Object.fromEntries(Array.from({ length: MAX_REMEMBERED }, (_, i) => [`old${i}`, `${i}.mp3`]));
    const out = rememberNames(stored, [{ id: "new", original_name: "새.mp3" }]);
    expect(Object.keys(out)).toHaveLength(MAX_REMEMBERED);
    expect(out.new).toBe("새.mp3");
    expect(out.old0).toBeUndefined();
  });
});

describe("displayName", () => {
  it("지워진 이름이면 이 브라우저가 기억한 이름을 보여 준다", () => {
    expect(displayName("x", "(삭제됨).mp3", { x: "낡은 침대.mp3" })).toBe("낡은 침대.mp3");
  });
  it("기억이 없으면 서버 이름 그대로", () => {
    expect(displayName("x", "(삭제됨).mp3", {})).toBe("(삭제됨).mp3");
    expect(displayName("x", "곡.mp3", { x: "다른.mp3" })).toBe("곡.mp3");
  });
});

describe("jobCardKind", () => {
  const now = new Date("2026-12-09T12:00:00Z");
  const base = { files_deleted_at: null, expires_at: "2026-12-10T00:00:00Z" };
  it("완료 + 파일 있음 = done", () => {
    expect(jobCardKind({ ...base, status: "done" }, now)).toBe("done");
  });
  it("완료여도 파일이 지워졌거나 기한이 지나면 expired(결과 보기 링크 없음)", () => {
    expect(jobCardKind({ ...base, status: "done", files_deleted_at: "2026-12-09T11:00:00Z" }, now)).toBe("expired");
    expect(jobCardKind({ ...base, status: "done", expires_at: "2026-12-09T11:00:00Z" }, now)).toBe("expired");
  });
  it("나머지 상태", () => {
    expect(jobCardKind({ ...base, status: "queued" }, now)).toBe("active");
    expect(jobCardKind({ ...base, status: "processing" }, now)).toBe("active");
    expect(jobCardKind({ ...base, status: "canceled" }, now)).toBe("canceled");
    expect(jobCardKind({ ...base, status: "failed" }, now)).toBe("failed");
  });
});
