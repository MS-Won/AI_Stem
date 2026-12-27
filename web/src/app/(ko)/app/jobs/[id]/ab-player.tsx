"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { DRIFT_S, MAX_BARS, barCount, downsamplePeaks, driftFix, trackGains, type Channel, type StemTrack, type Track } from "@/lib/job-view";
import { FeedbackBox } from "./feedback-box";
import { dict, fill } from "@/lib/dict";
import type { Lang } from "@/lib/i18n";

const PEAK_RATE = 3000; // 파형용 디코딩 샘플레이트. 폰 메모리를 아끼려고 낮춘다 (44.1k 대비 약 15분의 1)

type Props = {
  jobId: string;
  restoredUrl: string;
  baselineUrl: string;
  /** 보컬 트랙. 믹서가 생기기 전에 만든 작업에는 없다. */
  vocalsUrl: string | null;
  /** 악기 분리 트랙(보컬 제외, 순서대로). 있으면 보컬 + 트랙 믹서로 듣고 A/B는 숨긴다(트랙은 복구 MR 기준). */
  stemUrls: { track: Exclude<StemTrack, "vocals">; url: string }[] | null;
  /** 지운 관객 소리(관객 소리 지우기를 고른 작업만, 12-14). 믹서 맨 아래 트랙, 처음엔 뮤트. */
  crowdUrl?: string | null;
  zones: { leftPct: number; widthPct: number }[];
  marks: { leftPct: number }[];
  durationS: number;
  lang: Lang;
};

function mmss(s: number): string {
  const t = Math.max(0, Math.floor(s));
  return `${String(Math.floor(t / 60)).padStart(2, "0")}:${String(t % 60).padStart(2, "0")}`;
}

const FULL: Channel = { volume: 1, mute: false, solo: false };
const AB_TRACKS = ["vocals", "mr"] as const;
const AB_CROWD = ["vocals", "mr", "crowd"] as const;
const pick = <K extends Track>(ch: Record<Track, Channel>, keys: readonly K[]) =>
  Object.fromEntries(keys.map((k) => [k, ch[k]])) as Record<K, Channel>;

/** 폰(iOS)은 audio.volume을 무시하므로 Web Audio 게인으로 음량을 바꾼다. 못 쓰는 환경이면 audio.volume으로 대신한다. */
type Graph = { ctx: AudioContext; gains: Map<HTMLAudioElement, GainNode> };

function setGain(el: HTMLAudioElement, gain: number, graph: Graph | null) {
  const node = graph?.gains.get(el);
  if (node) {
    el.muted = false;
    node.gain.value = gain;
  } else {
    el.muted = gain === 0;
    el.volume = gain;
  }
}

/**
 * 같은 시각으로 맞춘 오디오(복구 MR, 일반 분리 MR, 보컬)를 함께 재생하고,
 * A/B 토글과 믹서는 각 트랙의 음량만 바꾼다. 그래서 바꿔도 재생 위치가 끊기지 않는다.
 * 악기 분리 트랙이 있으면 보컬·드럼·베이스·그 밖 4트랙을 같은 시각으로 재생한다(보컬이 시계).
 */
export function ABPlayer({ jobId, restoredUrl, baselineUrl, vocalsUrl, stemUrls, crowdUrl = null, zones, marks, durationS, lang }: Props) {
  const t = dict(lang).player;
  const restored = useRef<HTMLAudioElement>(null);
  const baseline = useRef<HTMLAudioElement>(null);
  const vocals = useRef<HTMLAudioElement>(null);
  const trackEls = useRef<Partial<Record<Track, HTMLAudioElement | null>>>({});
  const stems = !!(stemUrls && vocalsUrl);
  const STEM_TRACKS = useMemo<Track[]>(
    () => (stems && stemUrls ? ["vocals", ...stemUrls.map((s) => s.track), ...(crowdUrl ? (["crowd"] as const) : [])] : []),
    [stems, stemUrls, crowdUrl],
  );
  const abTracks = crowdUrl ? AB_CROWD : AB_TRACKS;
  const clock = stems ? vocals : restored; // 재생 위치의 기준 트랙
  const graph = useRef<Graph | null>(null);
  const [graphReady, setGraphReady] = useState(false);
  const [ch, setCh] = useState<Record<Track, Channel>>({ vocals: FULL, mr: FULL, drums: FULL, bass: FULL, piano: FULL, strings: FULL, other: FULL, crowd: { ...FULL, mute: true } });
  const [master, setMaster] = useState(1);
  const [mode, setMode] = useState<"restored" | "baseline">("restored");
  const [playing, setPlaying] = useState(false);
  const [time, setTime] = useState(0);
  const [samples, setSamples] = useState<Float32Array | null>(null);
  const [bars, setBars] = useState(MAX_BARS);
  const [loadError, setLoadError] = useState(false);
  const wave = useRef<HTMLButtonElement>(null);

  // 다른 화면으로 이동해도 재생이 계속되는 문제(대표 2026-12-27): 떠날 때 전부 멈춘다.
  // trackEls.current는 마운트 중에만 채워지고 언마운트 전까지 그대로라, 정리 시점에 읽어도 안전하다.
  useEffect(() => {
    return () => {
      for (const r of [restored, baseline, vocals]) r.current?.pause();
      // eslint-disable-next-line react-hooks/exhaustive-deps
      for (const el of Object.values(trackEls.current)) el?.pause();
    };
  }, []);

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

  // A/B 선택과 믹서 상태를 각 트랙 음량으로 옮긴다
  useEffect(() => {
    if (stems) {
      const g = trackGains(pick(ch, STEM_TRACKS), master);
      for (const k of STEM_TRACKS) {
        const el = k === "vocals" ? vocals.current : trackEls.current[k];
        if (el) setGain(el, g[k], graph.current);
      }
      return;
    }
    const g: Partial<Record<Track, number>> = trackGains<Track>(vocalsUrl ? pick<Track>(ch, abTracks) : { vocals: FULL, mr: FULL } as Record<Track, Channel>, master);
    if (restored.current) setGain(restored.current, mode === "restored" ? (g.mr ?? 0) : 0, graph.current);
    if (baseline.current) setGain(baseline.current, mode === "baseline" ? (g.mr ?? 0) : 0, graph.current);
    if (vocals.current) setGain(vocals.current, g.vocals ?? 0, graph.current);
    // 관객 소리는 복구 MR에서 지운 몫이라 일반 분리 MR(B)을 들을 땐 끈다
    const c = trackEls.current.crowd;
    if (c) setGain(c, mode === "restored" ? (g.crowd ?? 0) : 0, graph.current);
  }, [mode, ch, master, vocalsUrl, stems, graphReady, STEM_TRACKS, abTracks]);

  function each(fn: (a: HTMLAudioElement) => void) {
    for (const r of [restored, baseline, vocals]) if (r.current) fn(r.current);
    for (const el of Object.values(trackEls.current)) if (el) fn(el);
  }

  /** 첫 재생(사용자 터치) 때 한 번 Web Audio 연결을 만든다. 전체 볼륨이 있어 보컬 트랙이 없는 예전 작업도 만든다. */
  function ensureGraph() {
    if (graph.current) return;
    try {
      const ctx = new AudioContext();
      const gains = new Map<HTMLAudioElement, GainNode>();
      each((el) => {
        const node = ctx.createGain();
        ctx.createMediaElementSource(el).connect(node).connect(ctx.destination);
        el.volume = 1;
        gains.set(el, node);
      });
      graph.current = { ctx, gains };
      setGraphReady(true);
    } catch {
      // Web Audio를 못 쓰면 audio.volume으로 대신한다
    }
  }

  async function toggle() {
    if (playing) {
      each((a) => a.pause());
      setPlaying(false);
      return;
    }
    ensureGraph();
    void graph.current?.ctx.resume();
    const t = clock.current?.currentTime ?? 0;
    const els: HTMLAudioElement[] = [];
    each((a) => {
      a.currentTime = t;
      els.push(a);
    });
    try {
      await Promise.all(els.map((a) => a.play()));
      setPlaying(true);
    } catch {
      each((a) => a.pause());
      setLoadError(true);
    }
  }

  function seek(fraction: number) {
    const t = fraction * durationS;
    each((a) => {
      a.currentTime = t;
    });
    setTime(t);
  }

  function onTime() {
    if (stems) {
      const v = vocals.current;
      if (!v) return;
      for (const a of Object.values(trackEls.current)) {
        if (a && Math.abs(a.currentTime - v.currentTime) > DRIFT_S) a.currentTime = v.currentTime; // 모두 보컬에 맞춘다
      }
      setTime(v.currentTime);
      return;
    }
    const r = restored.current;
    const b = baseline.current;
    if (!r || !b) return;
    const fix = driftFix(r.currentTime, b.currentTime, mode); // 듣지 않는 쪽만 맞춰 들리는 쪽이 끊기지 않게
    if (fix) (fix.target === "baseline" ? b : r).currentTime = fix.to;
    const now = mode === "restored" ? r.currentTime : b.currentTime;
    for (const a of [vocals.current, trackEls.current.crowd]) {
      if (a && Math.abs(a.currentTime - now) > DRIFT_S) a.currentTime = now; // 보컬·관객 소리도 듣는 MR에 맞춘다
    }
    setTime(now);
  }

  const isRestored = mode === "restored";
  const played = durationS > 0 ? time / durationS : 0;
  const inZone = (f: number) => zones.some((z) => f * 100 >= z.leftPct && f * 100 < z.leftPct + z.widthPct);
  const heights = samples ? downsamplePeaks(samples, bars) : new Array<number>(bars).fill(0.25);

  return (
    <section className="flex flex-col gap-6 rounded-3xl border border-line bg-surface p-5 sm:p-7">
      {/* crossOrigin: Web Audio로 음량을 바꾸려면 필요하다(없으면 소리가 막힌다) */}
      {stems && stemUrls && vocalsUrl ? (
        <>
          <audio ref={vocals} src={vocalsUrl} crossOrigin="anonymous" preload="auto" onTimeUpdate={onTime} onEnded={() => setPlaying(false)} onError={() => setLoadError(true)} />
          {stemUrls.map((s) => (
            <audio
              key={s.track}
              ref={(el) => {
                trackEls.current[s.track] = el;
              }}
              src={s.url}
              crossOrigin="anonymous"
              preload="auto"
              onError={() => setLoadError(true)}
            />
          ))}
        </>
      ) : (
        <>
          <audio ref={restored} src={restoredUrl} crossOrigin="anonymous" preload="auto" onTimeUpdate={onTime} onEnded={() => setPlaying(false)} onError={() => setLoadError(true)} />
          <audio ref={baseline} src={baselineUrl} crossOrigin="anonymous" preload="auto" muted onError={() => setLoadError(true)} />
          {vocalsUrl && <audio ref={vocals} src={vocalsUrl} crossOrigin="anonymous" preload="auto" onError={() => setLoadError(true)} />}
        </>
      )}
      {crowdUrl && (
        <audio
          ref={(el) => {
            trackEls.current.crowd = el;
          }}
          src={crowdUrl}
          crossOrigin="anonymous"
          preload="auto"
          onError={() => setLoadError(true)}
        />
      )}

      {/* 믹서(왼쪽) : 파형(오른쪽) 1.15 : 4 — 대표 2026-12-27, 콤팩트 가로 목록 선택 + 왼쪽 폭 15% 확장 */}
      <div className="flex flex-col gap-6 sm:flex-row sm:items-start">
        <div className="flex min-w-0 flex-col gap-3 sm:flex-[1.15]">
          <span className="font-mono text-[11px] tracking-wide text-text-sub">{t.mixer}</span>
          <div className="flex items-center gap-2">
            <span className="w-11 shrink-0 text-[13px] font-semibold">{t.master}</span>
            <input
              type="range"
              min={0}
              max={100}
              value={Math.round(master * 100)}
              aria-label={t.master}
              onChange={(e) => setMaster(Number(e.target.value) / 100)}
              className="h-9 min-w-0 flex-1 accent-accent"
            />
            <span className="w-7 shrink-0 text-right font-mono text-[11px] text-text-sub">{Math.round(master * 100)}</span>
          </div>

          {vocalsUrl && (
            <div role="group" aria-label={t.mixer} className="flex flex-col gap-2.5 border-t border-line pt-3">
              {(stems ? STEM_TRACKS : abTracks).map((k: Track) => {
                const name = t[k];
                const c = ch[k];
                const set = (p: Partial<Channel>) => setCh((prev) => ({ ...prev, [k]: { ...prev[k], ...p } }));
                return (
                  <div key={k} className="flex items-center gap-1.5">
                    <span className="w-11 shrink-0 text-[12px] font-semibold">{name}</span>
                    <div className="flex shrink-0 gap-0.5">
                      <button
                        type="button"
                        aria-pressed={c.solo}
                        aria-label={`${name} ${t.solo}`}
                        title={t.solo}
                        onClick={() => set({ solo: !c.solo })}
                        className={`min-h-8 min-w-8 rounded-md border font-mono text-xs font-bold ${c.solo ? "border-accent bg-accent text-on-accent" : "border-line text-text"}`}
                      >
                        S
                      </button>
                      <button
                        type="button"
                        aria-pressed={c.mute}
                        aria-label={`${name} ${t.mute}`}
                        title={t.mute}
                        onClick={() => set({ mute: !c.mute })}
                        className={`min-h-8 min-w-8 rounded-md border font-mono text-xs font-bold ${c.mute ? "border-text bg-text text-bg" : "border-line text-text"}`}
                      >
                        M
                      </button>
                    </div>
                    <input
                      type="range"
                      min={0}
                      max={100}
                      value={Math.round(c.volume * 100)}
                      aria-label={fill(t.volume, { name })}
                      onChange={(e) => set({ volume: Number(e.target.value) / 100 })}
                      className="h-9 min-w-0 flex-1 accent-accent"
                    />
                    <span className="w-7 shrink-0 text-right font-mono text-[11px] text-text-sub">{Math.round(c.volume * 100)}</span>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        <div className="flex min-w-0 flex-col gap-4 sm:flex-[4]">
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
            {!stems && (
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
            )}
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
              const color = choir ? (isRestored || stems ? "bg-accent" : "bg-wave-plain") : f < played ? "bg-text" : "bg-wave-plain-2";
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
        </div>
      </div>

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
      <FeedbackBox jobId={jobId} lang={lang} />
    </section>
  );
}
