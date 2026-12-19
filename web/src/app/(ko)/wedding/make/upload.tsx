"use client";

import { useRef, useState } from "react";
import { createClient } from "@/lib/supabase/client";
import { startJob } from "@/lib/start-job";
import { saveFirstTouch } from "@/lib/first-touch-client";
import { checkAudioFile } from "@/lib/audio-file";
import { formatSize, pickDroppedFile } from "@/lib/job-view";
import { loadNames, rememberNames, saveNames } from "@/lib/job-names";

/** 축가 원곡 올리기: 고르기 → 권리 확인 → 시작하면 작업 화면으로 이동. */
export function WeddingUpload({ userId }: { userId: string }) {
  const input = useRef<HTMLInputElement>(null);
  const [picked, setPicked] = useState<File | null>(null);
  const [agree, setAgree] = useState(false);
  const [busy, setBusy] = useState(false);
  const [over, setOver] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  function pick(file: File | null) {
    if (!file || busy) return;
    if (input.current) input.current.value = "";
    const check = checkAudioFile(file.name, file.size, "ko");
    if (!check.ok) {
      setPicked(null);
      setMessage(check.reason);
      return;
    }
    setMessage(null);
    setPicked(file);
  }

  async function send() {
    if (!picked || !agree || busy) return;
    setBusy(true);
    setMessage(null);
    const supabase = createClient();
    await saveFirstTouch(supabase);
    const bucket = supabase.storage.from("uploads");
    const r = await startJob(
      picked,
      {
        userId,
        newId: () => crypto.randomUUID(),
        upload: (path, f) => bucket.upload(path, f, { contentType: f.type || "application/octet-stream", upsert: false }),
        remove: (path) => bucket.remove([path]),
        createJob: async (jobId, inputPath, originalName) => {
          const res = await supabase.rpc("create_job", {
            p_job_id: jobId,
            p_input_path: inputPath,
            p_original_name: originalName,
            p_tool: "wedding",
          });
          if (!res.error) saveNames(rememberNames(loadNames(), [{ id: jobId, original_name: originalName }]));
          return res;
        },
      },
      "ko",
    );
    // router.push는 화면이 "올리는 중…"에 멈춘 채 다음 화면을 그리지 않는 경우가 있어(12-19 실제 사이트 확인) 전체 이동으로 바꾼다.
    if (r.ok) window.location.assign(`/wedding/make/${r.jobId}`);
    else {
      setBusy(false);
      setMessage(r.message);
    }
  }

  return (
    <section className="card">
      <div className="label" style={{ color: "var(--accent)" }}>
        Step 1
      </div>
      <h2>부를 노래의 원곡을 올려 주세요</h2>
      <p className="lead">가지고 계신 음원 파일을 올려 주세요. 보컬을 제거해 MR로 만들어 드려요.</p>
      <label
        htmlFor="wfile"
        className="drop"
        style={{ display: "block", cursor: busy ? "wait" : "pointer", borderColor: over ? "var(--accent)" : undefined }}
        onDragOver={(e) => {
          e.preventDefault();
          setOver(true);
        }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setOver(false);
          pick(pickDroppedFile(e.dataTransfer.files));
        }}
      >
        <svg style={{ display: "block", margin: "0 auto" }} width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
          <path d="M12 16V4M6 10l6-6 6 6M4 20h16" />
        </svg>
        {picked ? (
          <>
            <b style={{ wordBreak: "break-all" }}>{picked.name}</b>
            <span className="muted">{formatSize(picked.size)} · 다른 파일을 고르려면 다시 누르세요</span>
          </>
        ) : (
          <>
            <b>여기에 끌어다 놓거나 눌러서 고르기</b>
            <span className="muted">MP3 · WAV · M4A · FLAC</span>
          </>
        )}
        <input ref={input} id="wfile" type="file" accept=".mp3,.wav,.flac,.m4a,audio/*" className="sr-only" disabled={busy} onChange={(e) => pick(e.target.files?.[0] ?? null)} />
      </label>
      <ul className="checks">
        <li>깨끗한 음질의 정식 음원, 스튜디오 녹음 음원일수록 MR이 깨끗해요. 라이브 녹음은 박수와 잡음이 남을 수 있어요.</li>
        <li>유튜브 주소로는 만들 수 없어요. 직접 가진 파일만 올려 주세요.</li>
        <li>로그인 없이 바로 시작해요. 지금은 무료 Beta 기간이에요.</li>
      </ul>
      <label className="agree">
        <input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} />
        <span>제가 이용할 권리가 있는 음원이에요. 만든 MR은 제 축가 연습·공연에만 써요.</span>
      </label>
      <button type="button" className="btn fill block" disabled={!picked || !agree || busy} onClick={() => void send()} style={{ opacity: !picked || !agree ? 0.5 : 1 }}>
        {busy ? "올리는 중…" : "MR 만들기 시작"}
      </button>
      {message && (
        <p role="alert" style={{ color: "var(--accent)", marginBottom: 0 }}>
          {message}
        </p>
      )}
    </section>
  );
}
