import { describe, expect, it, vi } from "vitest";
import { startJob, type StartJobDeps } from "@/lib/start-job";

function deps(over: Partial<StartJobDeps> = {}) {
  return {
    userId: "u1",
    newId: () => "j1",
    upload: vi.fn(async () => ({ error: null })),
    remove: vi.fn(async () => ({})),
    createJob: vi.fn(async () => ({ error: null })),
    ...over,
  } satisfies StartJobDeps;
}
const mp3 = new File([new Uint8Array([1, 2, 3])], "#13 낡은 침대.mp3", { type: "audio/mpeg" });

describe("startJob", () => {
  it("ASCII 경로로 올리고 원래 이름으로 작업을 만든다", async () => {
    const d = deps();
    expect(await startJob(mp3, d)).toEqual({ ok: true, jobId: "j1" });
    expect(d.upload).toHaveBeenCalledExactlyOnceWith("u1/j1/input.mp3", mp3);
    expect(d.createJob).toHaveBeenCalledExactlyOnceWith("j1", "u1/j1/input.mp3", "#13 낡은 침대.mp3");
    expect(d.remove).not.toHaveBeenCalled();
  });

  it("허용하지 않는 파일은 올리지 않는다", async () => {
    const d = deps();
    const ogg = new File([new Uint8Array([1])], "a.ogg");
    expect(await startJob(ogg, d)).toEqual({ ok: false, message: "mp3, wav, flac, m4a 파일만 올릴 수 있습니다." });
    expect(d.upload).not.toHaveBeenCalled();
  });

  it("크레딧이 없으면 올린 파일을 지우고 안내한다", async () => {
    const d = deps({ createJob: vi.fn(async () => ({ error: { message: "no_credits" } })) });
    expect(await startJob(mp3, d)).toEqual({ ok: false, message: "무료 사용 횟수를 다 썼습니다." });
    expect(d.remove).toHaveBeenCalledExactlyOnceWith("u1/j1/input.mp3");
  });

  it("동시 대기가 3곡이면 올린 파일을 지우고 안내한다", async () => {
    const d = deps({ createJob: vi.fn(async () => ({ error: { message: "too_many_active" } })) });
    expect(await startJob(mp3, d)).toEqual({
      ok: false,
      message: "동시에 3곡까지 처리할 수 있어요. 앞의 곡이 끝나면 다시 올려 주세요.",
    });
    expect(d.remove).toHaveBeenCalledExactlyOnceWith("u1/j1/input.mp3");
  });

  it("다른 작업 생성 오류도 파일을 지우고 다시 시도하라고 안내한다", async () => {
    const d = deps({ createJob: vi.fn(async () => ({ error: { message: "boom" } })) });
    expect(await startJob(mp3, d)).toEqual({ ok: false, message: "작업을 만들지 못했습니다. 다시 시도해 주세요." });
    expect(d.remove).toHaveBeenCalledExactlyOnceWith("u1/j1/input.mp3");
  });

  it("업로드가 실패하면 작업을 만들지 않는다", async () => {
    const d = deps({ upload: vi.fn(async () => ({ error: { message: "net" } })) });
    expect(await startJob(mp3, d)).toEqual({ ok: false, message: "업로드에 실패했습니다. 다시 시도해 주세요." });
    expect(d.createJob).not.toHaveBeenCalled();
  });
});

describe("startJob 영어", () => {
  it("영어 화면에서는 영어 안내", async () => {
    const d = deps({ createJob: vi.fn(async () => ({ error: { message: "too_many_active" } })) });
    expect(await startJob(mp3, d, "en")).toEqual({
      ok: false,
      message: "Up to 3 songs can be processed at once. Upload again when an earlier one finishes.",
    });
  });
});
