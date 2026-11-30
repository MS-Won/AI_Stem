"use client";

import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { createClient } from "@/lib/supabase/client";
import { startJob } from "@/lib/start-job";

const NO_CREDITS = "무료 사용 횟수를 다 썼습니다.";

export function UploadForm({ userId, credits }: { userId: string; credits: number }) {
  const router = useRouter();
  const input = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(credits < 1 ? NO_CREDITS : null);
  const disabled = busy || credits < 1;

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const file = input.current?.files?.[0];
    if (!file || disabled) return;
    setBusy(true);
    setMessage(null);
    const supabase = createClient();
    const bucket = supabase.storage.from("uploads");
    const result = await startJob(file, {
      userId,
      newId: () => crypto.randomUUID(),
      upload: (path, f) =>
        bucket.upload(path, f, { contentType: f.type || "application/octet-stream", upsert: false }),
      remove: (path) => bucket.remove([path]),
      createJob: async (jobId, inputPath, originalName) =>
        await supabase.rpc("create_job", { p_job_id: jobId, p_input_path: inputPath, p_original_name: originalName }),
    });
    setBusy(false);
    if (result.ok) {
      if (input.current) input.current.value = "";
      router.refresh();
    } else {
      setMessage(result.message);
    }
  }

  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-4 rounded-2xl border border-line bg-surface p-6">
      <label className="flex flex-col gap-2">
        <span className="text-sm text-text-sub">곡 파일 (mp3, wav, flac, m4a · 최대 50MB)</span>
        <input
          ref={input}
          type="file"
          accept=".mp3,.wav,.flac,.m4a,audio/*"
          disabled={disabled}
          className="text-sm file:mr-4 file:rounded-full file:border-0 file:bg-line file:px-4 file:py-2 file:text-text"
        />
      </label>
      <button
        type="submit"
        disabled={disabled}
        className="self-start rounded-full bg-accent px-6 py-3 font-semibold text-on-accent disabled:opacity-50"
      >
        {busy ? "올리는 중…" : "MR 만들기"}
      </button>
      {message && <p className="text-accent">{message}</p>}
      <div className="flex flex-col gap-1 text-sm text-text-sub">
        <p>라이브 음원은 일부 구간이 끊겨 들릴 수 있습니다.</p>
        <p>본인이 사용 권한을 가진 음원만 올려 주세요. 올린 파일과 결과는 24시간 뒤 삭제됩니다.</p>
      </div>
    </form>
  );
}
