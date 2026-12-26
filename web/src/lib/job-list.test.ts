import { describe, expect, it } from "vitest";
import { appViewOf, countJobs, filterJobs, jobFilterOf, listHref, statusFilterOf, uploadHref, uploadViewJobs } from "@/lib/job-list";

const now = new Date("2026-12-13T12:00:00Z");
const future = "2026-12-14T00:00:00Z";
const past = "2026-12-12T00:00:00Z";
const job = (id: string, status: "queued" | "processing" | "done" | "failed" | "canceled", expires_at = future) => ({
  id,
  status,
  files_deleted_at: null,
  expires_at,
});

describe("작업 목록 화면(12-13 대표 UI 점검)", () => {
  it("주소의 view로 업로드/작업 목록 화면을 고른다(모르면 업로드)", () => {
    expect(appViewOf("jobs")).toBe("jobs");
    expect(appViewOf(undefined)).toBe("upload");
    expect(appViewOf("x")).toBe("upload");
    expect(appViewOf(["jobs"])).toBe("jobs");
  });

  it("상태 칸: 대기·처리 중=작업 중, 완료·만료=완료, 실패·취소=실패", () => {
    expect(jobFilterOf(job("a", "queued"), now)).toBe("active");
    expect(jobFilterOf(job("a", "processing"), now)).toBe("active");
    expect(jobFilterOf(job("a", "done"), now)).toBe("done");
    expect(jobFilterOf(job("a", "done", past), now)).toBe("done");
    expect(jobFilterOf(job("a", "failed"), now)).toBe("failed");
    expect(jobFilterOf(job("a", "canceled"), now)).toBe("failed");
  });

  it("걸러 보기와 개수: 순서(새 작업이 위)는 그대로 둔다", () => {
    const jobs = [job("n", "queued"), job("d", "done"), job("f", "failed"), job("p", "processing")];
    expect(filterJobs(jobs, "all", now).map((j) => j.id)).toEqual(["n", "d", "f", "p"]);
    expect(filterJobs(jobs, "active", now).map((j) => j.id)).toEqual(["n", "p"]);
    expect(countJobs(jobs, now)).toEqual({ all: 4, active: 2, done: 1, failed: 1 });
  });

  it("주소의 status를 읽고, 목록 주소를 만든다(도구는 유지)", () => {
    expect(statusFilterOf("done")).toBe("done");
    expect(statusFilterOf("zzz")).toBe("all");
    expect(listHref("all", "mr")).toBe("/app?view=jobs");
    expect(listHref("failed", "stem")).toBe("/app?view=jobs&status=failed&tool=stem");
    expect(listHref("all", "score")).toBe("/app?view=jobs&tool=score");
    expect(uploadHref("score")).toBe("/app?tool=score");
    expect(uploadHref("mr")).toBe("/app");
  });

  it("업로드 화면의 '내 작업'은 작업 중인 것 전부 + 최근 것까지 최대 3개", () => {
    const jobs = [job("1", "done"), job("2", "queued"), job("3", "done"), job("4", "done"), job("5", "processing")];
    expect(uploadViewJobs(jobs, now).map((j) => j.id)).toEqual(["1", "2", "5"]);
    const many = [job("a", "queued"), job("b", "queued"), job("c", "queued"), job("d", "processing")];
    expect(uploadViewJobs(many, now).map((j) => j.id)).toEqual(["a", "b", "c", "d"]);
  });
});
