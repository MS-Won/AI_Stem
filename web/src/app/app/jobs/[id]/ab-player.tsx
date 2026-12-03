"use client";

import { useEffect, useRef, useState } from "react";
import { MAX_BARS, barCount, downsamplePeaks, driftFix } from "@/lib/job-view";
import { FeedbackBox } from "./feedback-box";
import { dict } from "@/lib/dict";
import type { Lang } from "@/lib/i18n";

const PEAK_RATE = 3000; // 파형용 디코딩 샘플레이트. 폰 메모리를 아끼려고 낮춘다 (44.1k 대비 약 15분의 1)

type Props = {
  jobId: string;
  restoredUrl: string;
  baselineUrl: string;
  zones: { leftPct: number; widthPct: number }[];
  marks: { leftPct: number }[];
  durationS: number;
  lang: Lang;
};

function mmss(s: number): string {
  const t = Math.max(0, Math.floor(s));
  return `${String(Math.floor(t / 60)).padStart(2, "0")}:${String(t % 60).padStart(2, "0")}`;
}

/**
 * 같은 시각으로 맞춘 오디오 두 개를 함께 재생하고, 토글은 어느 쪽을 들을지(음소거)만 바꾼다.
 * 그래서 A/B를 바꿔도 재생 위치가 끊기지 않는다.
 */
export function ABPlayer({ jobId, restoredUrl, baselineUrl, zones, marks, durationS, lang }: Props) {
  const t = dict(lang).player;
  const restored = useRef<HTMLAudioElement>(null);
  const baseline = useRef<HTMLAudioElement>(null);
  const [mode, setMode] = useState<"restored" | "baseline">("restored");
  const [playing, setPlaying] = useState(false);
  const [time, setTime] = useState(0);
  const [samples, setSamples] = useState<Float32Array | null>(null);
  const [bars, setBars] = useState(MAX_BARS);
  const [loadError, setLoadError] = useState(false);
  const wave = useRef<HTMLButtonElement>(null);

  // 파형: 복구본 mp3를 낮은 샘플레이트로 한 번 디코딩한다
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const buf = await (await fetch(restoredUrl)).arrayBuffer();
        const ctx = new OfflineAudioContext(1, 1, PEAK_RATE);
        const audio = await ctx.decodeAudioData(buf);
        if (!cancelled) setSamples(audio.getChannelData(0));
      } catch {
        // 파형 없이도 재생은 된다
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [restoredUrl]);

  // 파형 폭에 맞춰 막대 수를 정한다 (390px 폰에서 넘치지 않게)
  useEffect(() => {
    const el = wave.current;
    if (!el) return;
    const ro = new ResizeObserver(([e]) => setBars(barCount(e.contentRect.width)));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  useEffect(() => {
    const r = restored.current;
    const b = baseline.current;
    if (!r || !b) return;
    r.muted = mode !== "restored";
    b.muted = mode !== "baseline";
  }, [mode]);

  function both(fn: (a: HTMLAudioElement) => void) {
    if (restored.current) fn(restored.current);
    if (baseline.current) fn(baseline.current);
  }

  async function toggle() {
    if (playing) {
      both((a) => a.pause());
      setPlaying(false);
      return;
    }
    const t = restored.current?.currentTime ?? 0;
    both((a) => {
      a.currentTime = t;
    });
    try {
      await Promise.all([restored.current?.play(), baseline.current?.play()]);
      setPlaying(true);
    } catch {
      both((a) => a.pause());
      setLoadError(true);
    }
  }

  function seek(fraction: number) {
    const t = fraction * durationS;
    both((a) => {
      a.currentTime = t;
    });
    setTime(t);
  }

  function onTime() {
    const r = restored.current;
    const b = baseline.current;
    if (!r || !b) return;
    const fix = driftFix(r.currentTime, b.currentTime, mode); // 듣지 않는 쪽만 맞춰 들리는 쪽이 끊기지 않게
    if (fix) (fix.target === "baseline" ? b : r).currentTime = fix.to;
    setTime(mode === "restored" ? r.currentTime : b.currentTime);
  }

  const isRestored = mode === "restored";
  const played = durationS > 0 ? time / durationS : 0;
  const inZone = (f: number) => zones.some((z) => f * 100 >= z.leftPct && f * 100 < z.leftPct + z.widthPct);
  const heights = samples ? downsamplePeaks(samples, bars) : new Array<number>(bars).fill(0.25);

  return (
    <section className="flex flex-col gap-6 rounded-3xl border border-line bg-surface p-5 sm:p-7">
      <audio ref={restored} src={restoredUrl} preload="auto" onTimeUpdate={onTime} onEnded={() => setPlaying(false)} onError={() => setLoadError(true)} />
      <audio ref={baseline} src={baselineUrl} preload="auto" muted onError={() => setLoadError(true)} />

      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <button
            type="button"
            onClick={toggle}
            aria-label={playing ? t.pause : t.play}
            className="flex h-14 w-14 items-center justify-center rounded-full bg-text text-bg"
          >
            {playing ? (
              <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true" fill="currentColor">
                <path d="M6 4h4v16H6zM14 4h4v16h-4z" />
              </svg>
            ) : (
              <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true" fill="currentColor">
                <path d="M7 4.5v15l13-7.5z" />
              </svg>
            )}
          </button>
          <span className="font-mono text-sm text-text-sub">
            {mmss(time)} / {mmss(durationS)}
          </span>
        </div>
        <div role="group" aria-label={t.pick} className="flex rounded-full border border-line bg-bg p-1">
          <button
            type="button"
            aria-pressed={!isRestored}
            onClick={() => setMode("baseline")}
            className={`min-h-11 rounded-full px-5 text-[15px] font-semibold ${!isRestored ? "bg-text text-bg" : "text-text"}`}
          >
            {t.baseline}
          </button>
          <button
            type="button"
            aria-pressed={isRestored}
            onClick={() => setMode("restored")}
            className={`min-h-11 rounded-full px-5 text-[15px] font-semibold ${isRestored ? "bg-accent text-on-accent" : "text-text"}`}
          >
            {t.restored}
          </button>
        </div>
      </div>

      <button
        ref={wave}
        type="button"
        aria-label={t.seek}
        onClick={(e) => {
          if (e.detail === 0) return; // 키보드(Enter/Space) 클릭은 위치가 없어 처음으로 튀므로 무시
          const rect = e.currentTarget.getBoundingClientRect();
          seek(Math.min(Math.max((e.clientX - rect.left) / rect.width, 0), 1));
        }}
        className="relative flex h-[140px] w-full cursor-pointer items-center gap-[2px] overflow-hidden sm:h-[180px]"
      >
        {zones.map((z, i) => (
          <span
            key={`z${i}`}
            aria-hidden="true"
            className="absolute top-0 bottom-0 rounded bg-accent/10"
            style={{ left: `${z.leftPct}%`, width: `${z.widthPct}%` }}
          />
        ))}
        {marks.map((m, i) => (
          <span
            key={`m${i}`}
            aria-hidden="true"
            className="absolute -bottom-3.5 h-2.5 w-2.5 -ml-[5px] rotate-45 bg-text"
            style={{ left: `${m.leftPct}%` }}
          />
        ))}
        <span aria-hidden="true" className="absolute -top-1.5 -bottom-1.5 w-0.5 bg-text" style={{ left: `${played * 100}%` }} />
        {heights.map((p, i) => {
          const f = (i + 0.5) / heights.length;
          const choir = inZone(f);
          const color = choir ? (isRestored ? "bg-accent" : "bg-wave-plain") : f < played ? "bg-text" : "bg-wave-plain-2";
          return (
            <span
              key={i}
              aria-hidden="true"
              className={`relative min-w-px flex-1 rounded-sm ${color}`}
              style={{ height: `${Math.max(4, Math.round(p * 100))}%` }}
            />
          );
        })}
      </button>

      {loadError && (
        <p role="alert" className="m-0 text-sm text-accent">
          {dict(lang).result.playerFailed}
        </p>
      )}

      <div className="flex flex-wrap gap-6 pt-2 text-sm text-text-sub">
        <span className="inline-flex items-center gap-2">
          <span className="h-3.5 w-3.5 rounded-[3px] bg-accent/35" />
          {t.choirLegend}
        </span>
        <span className="inline-flex items-center gap-2">
          <span className="h-[9px] w-[9px] rotate-45 bg-text" />
          {t.residualLegend}
        </span>
      </div>
      <FeedbackBox jobId={jobId} currentTime={time} lang={lang} />
    </section>
  );
}
