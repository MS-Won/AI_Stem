import { buildInputPath, checkAudioFile } from "@/lib/audio-file";
import { dict } from "@/lib/dict";
import type { Lang } from "@/lib/i18n";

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
export async function startJob(file: File, deps: StartJobDeps, lang: Lang = "ko"): Promise<StartJobResult> {
  const t = dict(lang).errors;
  const check = checkAudioFile(file.name, file.size, lang);
  if (!check.ok) return { ok: false, message: check.reason };

  const jobId = deps.newId();
  const path = buildInputPath(deps.userId, jobId, check.ext);

  const up = await deps.upload(path, file);
  if (up.error) return { ok: false, message: t.uploadFailed };

  const created = await deps.createJob(jobId, path, file.name);
  if (created.error) {
    await deps.remove(path);
    const m = created.error.message;
    return {
      ok: false,
      message: m.includes("no_credits")
        ? t.noCredits
        : m.includes("too_many_active")
          ? t.tooMany
          : t.createFailed,
    };
  }
  return { ok: true, jobId };
}
