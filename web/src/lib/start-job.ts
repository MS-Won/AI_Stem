import { buildInputPath, checkAudioFile } from "@/lib/audio-file";

type ErrorResult = { error: { message: string } | null };

export type StartJobDeps = {
  userId: string;
  newId: () => string;
  upload: (path: string, file: File) => Promise<ErrorResult>;
  remove: (path: string) => Promise<unknown>;
  createJob: (jobId: string, inputPath: string, originalName: string) => Promise<ErrorResult>;
};

export type StartJobResult = { ok: true; jobId: string } | { ok: false; message: string };

/** 파일 검사 → Storage 업로드 → create_job(크레딧 차감). 작업 생성이 실패하면 올린 파일을 지운다. */
export async function startJob(file: File, deps: StartJobDeps): Promise<StartJobResult> {
  const check = checkAudioFile(file.name, file.size);
  if (!check.ok) return { ok: false, message: check.reason };

  const jobId = deps.newId();
  const path = buildInputPath(deps.userId, jobId, check.ext);

  const up = await deps.upload(path, file);
  if (up.error) return { ok: false, message: "업로드에 실패했습니다. 다시 시도해 주세요." };

  const created = await deps.createJob(jobId, path, file.name);
  if (created.error) {
    await deps.remove(path);
    const m = created.error.message;
    return {
      ok: false,
      message: m.includes("no_credits")
        ? "무료 사용 횟수를 다 썼습니다."
        : m.includes("too_many_active")
          ? "동시에 3곡까지 처리할 수 있어요. 앞의 곡이 끝나면 다시 올려 주세요."
          : "작업을 만들지 못했습니다. 다시 시도해 주세요.",
    };
  }
  return { ok: true, jobId };
}
