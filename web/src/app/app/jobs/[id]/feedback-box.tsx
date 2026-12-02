"use client";

import { useState } from "react";
import { createClient } from "@/lib/supabase/client";
import { addMark } from "@/lib/job-view";

function mmss(s: number): string {
  const t = Math.max(0, Math.floor(s));
  return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, "0")}`;
}

/** Beta 품질 피드백: 연구소가 문제 구간을 모은다. */
export function FeedbackBox({ jobId, currentTime }: { jobId: string; currentTime: number }) {
  const [rating, setRating] = useState<"good" | "bad" | null>(null);
  const [comment, setComment] = useState("");
  const [marks, setMarks] = useState<number[]>([]);
  const [state, setState] = useState<"idle" | "sending" | "sent" | "error">("idle");

  async function send() {
    if (!rating) return;
    setState("sending");
    const { error } = await createClient().rpc("submit_feedback", {
      p_job_id: jobId,
      p_rating: rating,
      p_comment: comment.slice(0, 1000),
      p_marks: marks,
    });
    setState(error ? "error" : "sent");
  }

  if (state === "sent") {
    return <p className="m-0 text-sm text-text-sub">고맙습니다. 연구소가 확인합니다.</p>;
  }

  const pill = (on: boolean) =>
    `min-h-11 rounded-full border px-5 text-[15px] font-semibold ${on ? "border-accent bg-accent text-on-accent" : "border-line text-text"}`;

  return (
    <div className="flex flex-col gap-4 border-t border-line pt-6">
      <div className="flex flex-wrap items-center gap-3">
        <span className="text-[15px] font-semibold">이 결과 어땠나요?</span>
        <button type="button" aria-pressed={rating === "good"} onClick={() => setRating("good")} className={pill(rating === "good")}>
          좋아요
        </button>
        <button type="button" aria-pressed={rating === "bad"} onClick={() => setRating("bad")} className={pill(rating === "bad")}>
          아쉬워요
        </button>
      </div>
      {rating && (
        <>
          <label className="flex flex-col gap-2 text-sm text-text-sub">
            한 줄 의견 (선택)
            <input
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              maxLength={1000}
              placeholder="예: 2분쯤 소리가 갑자기 작아져요"
              className="min-h-11 rounded-xl border border-line bg-bg px-4 text-[15px] text-text"
            />
          </label>
          <div className="flex flex-wrap items-center gap-2 text-sm">
            <button
              type="button"
              onClick={() => setMarks((m) => addMark(m, currentTime))}
              className="min-h-11 rounded-full border border-line px-4 text-text"
            >
              지금 위치 표시 ({mmss(currentTime)})
            </button>
            {marks.map((m) => (
              <button
                key={m}
                type="button"
                aria-label={`${mmss(m)} 표시 지우기`}
                onClick={() => setMarks((all) => all.filter((x) => x !== m))}
                className="rounded-full bg-line px-3 py-1 font-mono text-xs text-text"
              >
                {mmss(m)} ×
              </button>
            ))}
          </div>
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={send}
              disabled={state === "sending"}
              className="min-h-11 rounded-full bg-text px-6 font-semibold text-bg disabled:opacity-60"
            >
              {state === "sending" ? "보내는 중…" : "보내기"}
            </button>
            {state === "error" && <span className="text-sm text-accent">보내지 못했습니다. 다시 시도해 주세요.</span>}
          </div>
        </>
      )}
    </div>
  );
}
