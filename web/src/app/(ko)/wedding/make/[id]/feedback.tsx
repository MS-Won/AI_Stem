"use client";

import { useState } from "react";
import { createClient } from "@/lib/supabase/client";

/** 받기 화면의 '개발자에게 한 마디'. 베타 사용자 의견을 /admin(Feedback 탭)에서 본다. */
export function FeedbackBox({ jobId }: { jobId: string }) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const [err, setErr] = useState(false);

  async function send() {
    setBusy(true);
    setErr(false);
    const { error } = await createClient().rpc("submit_wedding_feedback", { p_job_id: jobId, p_body: text.trim() });
    setBusy(false);
    if (error) setErr(true);
    else {
      setSent(true);
      setText("");
    }
  }

  return (
    <div className="tipbox" style={{ marginTop: 14 }}>
      <b>개발자에게 한 마디</b> · 불편했던 점, 있었으면 하는 기능, 응원 한 마디 모두 좋아요. 하나하나 다 읽고 고칠게요.
      {sent ? (
        <p style={{ margin: "10px 0 0" }}>고마워요! 잘 받았어요. 더 남기실 말이 있으면 또 적어 주세요.</p>
      ) : null}
      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        maxLength={1000}
        rows={3}
        placeholder="예: 키를 바꾼 소리를 더 빨리 듣고 싶어요"
        aria-label="개발자에게 한 마디"
        style={{ display: "block", width: "100%", marginTop: 10, padding: 10, font: "inherit", boxSizing: "border-box", resize: "vertical" }}
      />
      <div style={{ display: "flex", gap: 12, alignItems: "center", marginTop: 8, flexWrap: "wrap" }}>
        <button type="button" className="btn" onClick={send} disabled={busy || !text.trim()}>
          {busy ? "보내는 중…" : "보내기"}
        </button>
        {err ? <span className="muted">보내지 못했어요. 잠시 뒤 다시 눌러 주세요.</span> : null}
      </div>
    </div>
  );
}
