"use client";

import { useState } from "react";
import { createClient } from "@/lib/supabase/client";
import { addMark } from "@/lib/job-view";
import { dict, fill } from "@/lib/dict";
import type { Lang } from "@/lib/i18n";

function mmss(s: number): string {
  const t = Math.max(0, Math.floor(s));
  return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, "0")}`;
}

/** Beta 품질 피드백: 연구소가 문제 구간을 모은다. */
export function FeedbackBox({ jobId, currentTime, lang }: { jobId: string; currentTime: number; lang: Lang }) {
  const t = dict(lang).feedback;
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
    return <p className="m-0 text-sm text-text-sub">{t.thanks}</p>;
  }

  const pill = (on: boolean) =>
    `min-h-11 rounded-full border px-5 text-[15px] font-semibold ${on ? "border-accent bg-accent text-on-accent" : "border-line text-text"}`;

  return (
    <div className="flex flex-col gap-4 border-t border-line pt-6">
      <div className="flex flex-wrap items-center gap-3">
        <span className="text-[15px] font-semibold">{t.ask}</span>
        <button type="button" aria-pressed={rating === "good"} onClick={() => setRating("good")} className={pill(rating === "good")}>
          {t.good}
        </button>
        <button type="button" aria-pressed={rating === "bad"} onClick={() => setRating("bad")} className={pill(rating === "bad")}>
          {t.bad}
        </button>
      </div>
      {rating && (
        <>
          <label className="flex flex-col gap-2 text-sm text-text-sub">
            {t.comment}
            <input
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              maxLength={1000}
              placeholder={t.placeholder}
              className="min-h-11 rounded-xl border border-line bg-bg px-4 text-[15px] text-text"
            />
          </label>
          <div className="flex flex-wrap items-center gap-2 text-sm">
            <button
              type="button"
              onClick={() => setMarks((m) => addMark(m, currentTime))}
              className="min-h-11 rounded-full border border-line px-4 text-text"
            >
              {fill(t.mark, { t: mmss(currentTime) })}
            </button>
            {marks.map((m) => (
              <button
                key={m}
                type="button"
                aria-label={fill(t.unmark, { t: mmss(m) })}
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
              {state === "sending" ? t.sending : t.send}
            </button>
            {state === "error" && <span className="text-sm text-accent">{t.error}</span>}
          </div>
        </>
      )}
    </div>
  );
}
