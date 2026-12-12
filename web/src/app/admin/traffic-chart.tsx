"use client";

import { useMemo, useState } from "react";
import { METRICS, RANGES, buildSeries, type DailyRow, type Metric } from "@/lib/traffic";

const W = 960;
const H = 260;
const PAD = { l: 36, r: 12, t: 12, b: 28 };

function niceMax(v: number): number {
  if (v <= 4) return 4;
  const p = 10 ** Math.floor(Math.log10(v));
  return [1, 2, 2.5, 5, 10].map((m) => m * p).find((m) => m >= v) ?? v;
}

function md(day: string): string {
  return `${Number(day.slice(5, 7))}.${Number(day.slice(8, 10))}`;
}

/** 서치콘솔식 유입 그래프: 위는 지표 카드(눌러서 고름), 아래는 일별 선(범례 = 유입 경로). */
export function TrafficChart({ rows, today }: { rows: DailyRow[]; today: string }) {
  const [days, setDays] = useState(28);
  const [metric, setMetric] = useState<Metric>("visitors");
  const [hover, setHover] = useState<number | null>(null);
  const s = useMemo(() => buildSeries(rows, today, days, metric), [rows, today, days, metric]);

  const n = s.dates.length;
  const max = niceMax(Math.max(0, ...s.series.flatMap((x) => x.values)));
  const x = (i: number) => PAD.l + (n <= 1 ? 0 : (i * (W - PAD.l - PAD.r)) / (n - 1));
  const y = (v: number) => PAD.t + (H - PAD.t - PAD.b) * (1 - v / max);
  const ticks = [0, max / 2, max];
  const labelEvery = Math.max(1, Math.ceil(n / 7));

  return (
    <section className="flex flex-col gap-4 rounded-2xl border border-line p-4 sm:p-6">
      <div className="flex flex-wrap gap-2" role="group" aria-label="기간">
        {RANGES.map((r) => (
          <button
            key={r.days}
            type="button"
            onClick={() => setDays(r.days)}
            className={`rounded-full border px-4 py-1.5 text-sm ${days === r.days ? "border-text bg-text font-semibold text-bg" : "border-line text-text-sub"}`}
          >
            {r.label}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        {METRICS.map((m) => (
          <button
            key={m.key}
            type="button"
            onClick={() => setMetric(m.key)}
            className={`flex flex-col items-start gap-1 rounded-xl border px-4 py-3 text-left ${metric === m.key ? "border-text bg-surface" : "border-line"}`}
            aria-pressed={metric === m.key}
          >
            <span className="text-sm text-text-sub">{m.label}</span>
            <span className="text-3xl font-extrabold">{s.totals[m.key]}</span>
          </button>
        ))}
      </div>

      <ul className="m-0 flex list-none flex-wrap gap-x-4 gap-y-1 p-0 text-sm text-text-sub" aria-label="범례">
        {s.series.length === 0 && <li>이 기간에 기록이 없습니다.</li>}
        {s.series.map((g) => (
          <li key={g.key} className="flex items-center gap-1.5">
            <span className="inline-block h-0.5 w-4 rounded" style={{ background: g.color }} />
            {g.label} <span className="font-mono text-text">{g.values.reduce((a, b) => a + b, 0)}</span>
          </li>
        ))}
      </ul>

      <div className="relative">
        <svg viewBox={`0 0 ${W} ${H}`} className="block h-auto w-full" onMouseLeave={() => setHover(null)} role="img" aria-label={`${METRICS.find((m) => m.key === metric)?.label} 일별 그래프`}>
          {ticks.map((t) => (
            <g key={t}>
              <line x1={PAD.l} x2={W - PAD.r} y1={y(t)} y2={y(t)} stroke="var(--line)" strokeWidth={1} />
              <text x={PAD.l - 6} y={y(t) + 4} textAnchor="end" fontSize={11} fill="var(--text-sub)">
                {Number.isInteger(t) ? t : t.toFixed(1)}
              </text>
            </g>
          ))}
          {s.dates.map((d, i) =>
            i % labelEvery === 0 || i === n - 1 ? (
              <text key={d} x={x(i)} y={H - 8} textAnchor="middle" fontSize={11} fill="var(--text-sub)">
                {md(d)}
              </text>
            ) : null,
          )}
          {hover !== null && <line x1={x(hover)} x2={x(hover)} y1={PAD.t} y2={H - PAD.b} stroke="var(--text-sub)" strokeWidth={1} />}
          {s.series.map((g) => (
            <polyline
              key={g.key}
              fill="none"
              stroke={g.color}
              strokeWidth={2}
              strokeLinejoin="round"
              strokeLinecap="round"
              points={g.values.map((v, i) => `${x(i)},${y(v)}`).join(" ")}
            />
          ))}
          {hover !== null &&
            s.series.map((g) => <circle key={g.key} cx={x(hover)} cy={y(g.values[hover])} r={4} fill={g.color} stroke="var(--bg)" strokeWidth={2} />)}
          {s.dates.map((d, i) => (
            <rect
              key={d}
              x={x(i) - (W - PAD.l - PAD.r) / Math.max(1, n - 1) / 2}
              y={0}
              width={(W - PAD.l - PAD.r) / Math.max(1, n - 1)}
              height={H}
              fill="transparent"
              onMouseEnter={() => setHover(i)}
              onTouchStart={() => setHover(i)}
            />
          ))}
        </svg>
        {hover !== null && (
          <div
            className="pointer-events-none absolute top-2 z-10 min-w-[140px] rounded-lg border border-line bg-surface px-3 py-2 text-sm shadow"
            style={{ left: `${(x(hover) / W) * 100}%`, transform: hover > n / 2 ? "translateX(calc(-100% - 8px))" : "translateX(8px)" }}
          >
            <div className="mb-1 font-semibold">{s.dates[hover]}</div>
            {s.series.length === 0 && <div className="text-text-sub">0</div>}
            {s.series.map((g) => (
              <div key={g.key} className="flex items-center justify-between gap-3">
                <span className="flex items-center gap-1.5 text-text-sub">
                  <span className="inline-block h-2 w-2 rounded-full" style={{ background: g.color }} />
                  {g.label}
                </span>
                <span className="font-mono">{g.values[hover]}</span>
              </div>
            ))}
          </div>
        )}
      </div>
      <p className="m-0 text-xs text-ink-dimmer">
        방문자·페이지뷰는 12-11부터, 경로별은 12-12부터 기록(그 전 방문은 &apos;직접&apos;). 방문자는 같은 브라우저를 하루 1명으로 셈, 대표 브라우저·로봇 제외. 새 사용자·작업은 대표·테스트 계정 제외, 유입 경로 기록은 12-08부터.
      </p>
    </section>
  );
}
