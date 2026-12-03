"use client";

import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { createClient } from "@/lib/supabase/client";
import { startJob } from "@/lib/start-job";
import { pickDroppedFile } from "@/lib/job-view";
import { dict } from "@/lib/dict";
import type { Lang } from "@/lib/i18n";

/** 시안 v1 업로드 영역: 끌어다 놓거나 눌러서 고르면 바로 올린다. */
export function DropZone({
  userId,
  credits,
  unlimited,
  lang,
}: {
  userId: string;
  credits: number;
  unlimited: boolean;
  lang: Lang;
}) {
  const t = dict(lang);
  const router = useRouter();
  const input = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [over, setOver] = useState(false);
  const noCredits = !unlimited && credits < 1;
  const [message, setMessage] = useState<string | null>(noCredits ? t.errors.noCredits : null);
  const disabled = busy || noCredits;

  async function send(file: File | null) {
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
    }, lang);
    setBusy(false);
    if (input.current) input.current.value = "";
    if (result.ok) router.refresh();
    else setMessage(result.message);
  }

  return (
    <div className="flex flex-col gap-3">
      <label
        htmlFor="file"
        onDragOver={(e) => {
          e.preventDefault();
          if (!disabled) setOver(true);
        }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setOver(false);
          void send(pickDroppedFile(e.dataTransfer.files));
        }}
        className={`relative flex min-h-[240px] flex-col items-center justify-center gap-4 rounded-3xl border-[1.5px] border-dashed bg-surface p-8 text-center sm:min-h-[280px] ${
          over ? "border-accent" : "border-wave-plain"
        } ${disabled ? "cursor-not-allowed opacity-60" : "cursor-pointer"}`}
      >
        <svg width="48" height="48" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="var(--accent)" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
          <path d="M12 16V4M7 9l5-5 5 5" />
          <path d="M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3" />
        </svg>
        <span className="text-xl font-bold sm:text-[22px]">
          {busy ? t.drop.uploading : t.drop.prompt}
        </span>
        <span className="font-mono text-[13px] text-ink-dimmer">{t.drop.formats}</span>
        <input
          ref={input}
          id="file"
          type="file"
          accept=".mp3,.wav,.flac,.m4a,audio/*"
          disabled={disabled}
          onChange={(e) => void send(e.target.files?.[0] ?? null)}
          className="sr-only"
        />
      </label>
      {message && (
        <p role="alert" className="text-accent">
          {message}
        </p>
      )}
    </div>
  );
}
