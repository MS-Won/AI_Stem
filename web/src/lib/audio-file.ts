export const MAX_UPLOAD_BYTES = 50 * 1024 * 1024;
export const ALLOWED_EXTS = ["mp3", "wav", "flac", "m4a"] as const;

export type AudioCheck = { ok: true; ext: string } | { ok: false; reason: string };

export function checkAudioFile(name: string, size: number): AudioCheck {
  const dot = name.lastIndexOf(".");
  const ext = dot >= 0 ? name.slice(dot + 1).toLowerCase() : "";
  if (!(ALLOWED_EXTS as readonly string[]).includes(ext)) {
    return { ok: false, reason: "mp3, wav, flac, m4a 파일만 올릴 수 있습니다." };
  }
  if (size <= 0) return { ok: false, reason: "빈 파일입니다." };
  if (size > MAX_UPLOAD_BYTES) return { ok: false, reason: "파일이 50MB를 넘습니다." };
  return { ok: true, ext };
}

/** Storage 키는 ASCII만 쓴다. 원래 파일 이름은 jobs.original_name에 따로 둔다. */
export function buildInputPath(userId: string, jobId: string, ext: string): string {
  return `${userId}/${jobId}/input.${ext}`;
}
