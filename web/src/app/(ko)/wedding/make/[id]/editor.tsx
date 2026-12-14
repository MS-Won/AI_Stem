"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { createClient } from "@/lib/supabase/client";
import {
  cutRange,
  defaultSettings,
  FADE_IN,
  FADE_OUT,
  fmtTime,
  planOf,
  PLAN_LABEL,
  setTrim,
  toEdit,
  totalLength,
  type WeddingSettings,
} from "@/lib/wedding";

const KEYS = [-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6];
const GUIDE = [
  { db: -20, label: "작게" },
  { db: -12, label: "보통" },
  { db: -6, label: "크게" },
] as const;

function Tier({ name }: { name: string }) {
  return <span className="tier">{name}</span>;
}

/** MR 조정하기: 들어 보며 키·길이·페이드·연습용 보컬 크기를 고르고 완성본을 만든다. 설정은 자동 저장. */
export function WeddingEditor({
  jobId,
  name,
  duration,
  mrUrl,
  vocalsUrl,
  initial,
  rendering,
}: {
  jobId: string;
  name: string;
  duration: number;
  mrUrl: string | null;
  vocalsUrl: string | null;
  initial: WeddingSettings;
  rendering: boolean;
}) {
  const router = useRouter();
  const [s, setS] = useState<WeddingSettings>(initial);
  const [mode, setMode] = useState<"mr" | "practice">("mr");
  const [playing, setPlaying] = useState(false);
  const [now, setNow] = useState(0);
  const [cutFrom, setCutFrom] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const mr = useRef<HTMLAudioElement>(null);
  const voc = useRef<HTMLAudioElement>(null);
  const first = useRef(true);

  const start = s.keep[0]?.[0] ?? 0;
  const end = s.keep[s.keep.length - 1]?.[1] ?? duration;
  const plan = planOf(s);

  // 설정 자동 저장(1초 묶음)
  useEffect(() => {
    if (first.current) {
      first.current = false;
      return;
    }
    const t = setTimeout(() => {
      void createClient().rpc("save_wedding_draft", { p_job_id: jobId, p_settings: s });
    }, 1000);
    return () => clearTimeout(t);
  }, [s, jobId]);

  // 연습용 듣기: 보컬 트랙을 고른 크기로 함께 재생
  useEffect(() => {
    if (voc.current) voc.current.volume = mode === "practice" ? Math.min(1, 10 ** (s.guideDb / 20)) : 0;
  }, [mode, s.guideDb]);

  function onTime() {
    const a = mr.current;
    if (!a) return;
    const t = a.currentTime;
    // 뺀 구간은 건너뛴다
    const inSeg = s.keep.find(([x, y]) => t >= x && t < y);
    if (!inSeg) {
      const next = s.keep.find(([x]) => x > t);
      if (next) seek(next[0]);
      else {
        a.pause();
        voc.current?.pause();
        seek(start);
      }
    }
    if (voc.current && Math.abs(voc.current.currentTime - a.currentTime) > 0.15) voc.current.currentTime = a.currentTime;
    setNow(a.currentTime);
  }

  function seek(t: number) {
    if (mr.current) mr.current.currentTime = t;
    if (voc.current) voc.current.currentTime = t;
    setNow(t);
  }

  function toggle() {
    const a = mr.current;
    if (!a) return;
    if (a.paused) {
      if (!s.keep.some(([x, y]) => a.currentTime >= x && a.currentTime < y)) seek(start);
      void a.play();
      void voc.current?.play();
    } else {
      a.pause();
      voc.current?.pause();
    }
  }

  const update = (p: Partial<WeddingSettings>) => setS((o) => ({ ...o, ...p }));
  const trim = (a: number, b: number) => {
    const keep = setTrim(s.keep, a, b, duration);
    if (keep.length) update({ keep });
  };

  function markCut() {
    if (cutFrom === null) return setCutFrom(now);
    const keep = cutRange(s.keep, cutFrom, now);
    setCutFrom(null);
    if (keep.length) update({ keep });
  }

  const removed = gaps(s.keep, start, end, duration);

  async function make() {
    setBusy(true);
    setError(null);
    const supabase = createClient();
    await supabase.rpc("save_wedding_draft", { p_job_id: jobId, p_settings: s });
    const r = await supabase.rpc("request_render", {
      p_job_id: jobId,
      p_edit: toEdit(s, duration),
      p_key: s.key,
      p_guide_db: s.guideDb,
    });
    setBusy(false);
    if (r.error) return setError("완성본 만들기를 시작하지 못했어요. 잠시 뒤 다시 눌러 주세요.");
    router.refresh();
  }

  const pct = (t: number) => `${(t / duration) * 100}%`;

  return (
    <section className="card">
      <div className="label" style={{ color: "var(--accent)" }}>
        Step 2
      </div>
      <h2>들어 보면서 MR을 조정해요</h2>
      <p className="lead">모든 편집 기능을 자유롭게 써 보세요. 받을 때 사용한 기능에 맞는 요금제가 적용돼요(지금은 Beta 기간 무료). 바꾼 설정은 자동으로 저장돼요.</p>

      <div className="player">
        <button type="button" className="play" aria-label={playing ? "일시 정지" : "재생"} onClick={toggle} disabled={!mrUrl}>
          {playing ? (
            <svg width="16" height="16" viewBox="0 0 24 24" fill="#1A1A1A" aria-hidden="true">
              <path d="M6 4h4v16H6zM14 4h4v16h-4z" />
            </svg>
          ) : (
            <svg width="16" height="16" viewBox="0 0 24 24" fill="#1A1A1A" aria-hidden="true">
              <path d="M6 4l14 8-14 8z" />
            </svg>
          )}
        </button>
        <div>
          <b style={{ fontWeight: 500, wordBreak: "break-all" }}>{name}</b>
          <div className="t">
            {fmtTime(now)} / {fmtTime(duration)}
          </div>
        </div>
        <div className="ab" role="group" aria-label="듣는 파일">
          <button type="button" className={mode === "mr" ? "on" : undefined} aria-pressed={mode === "mr"} onClick={() => setMode("mr")}>
            MR
          </button>
          <button type="button" className={mode === "practice" ? "on" : undefined} aria-pressed={mode === "practice"} onClick={() => setMode("practice")} disabled={!vocalsUrl}>
            연습용
          </button>
        </div>
        {mrUrl && (
          <audio ref={mr} src={mrUrl} preload="auto" onTimeUpdate={onTime} onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)} />
        )}
        {vocalsUrl && <audio ref={voc} src={vocalsUrl} preload="auto" />}
      </div>

      <div className="block">
        <h3>길이 <Tier name="Basic" /></h3>
        <div className="muted">아래 막대를 눌러 그 위치로 이동해요. 짙은 부분은 완성본에서 빠져요.</div>
        <div
          className="wave"
          style={{ height: 56, cursor: "pointer" }}
          onClick={(e) => {
            const r = e.currentTarget.getBoundingClientRect();
            seek(((e.clientX - r.left) / r.width) * duration);
          }}
          role="slider"
          aria-label="재생 위치"
          aria-valuemin={0}
          aria-valuemax={Math.round(duration)}
          aria-valuenow={Math.round(now)}
          aria-valuetext={fmtTime(now)}
          tabIndex={0}
          onKeyDown={(e) => {
            if (e.key === "ArrowRight") seek(Math.min(duration, now + 5));
            if (e.key === "ArrowLeft") seek(Math.max(0, now - 5));
          }}
        >
          {removed.map(([a, b]) => (
            <div key={a} className="cut" style={{ left: pct(a), width: pct(b - a) }} />
          ))}
          {cutFrom !== null && (
            <div className="cut" style={{ left: pct(Math.min(cutFrom, now)), width: pct(Math.abs(now - cutFrom)), background: "rgba(255,61,127,.35)" }} />
          )}
          <div className="handle" style={{ left: pct(start) }} />
          <div className="handle" style={{ left: pct(end) }} />
          <div style={{ position: "absolute", top: 0, bottom: 0, width: 2, background: "#202020", left: pct(now) }} />
        </div>
        <div className="times">
          <span>{fmtTime(start)} 시작</span>
          <span>완성본 {fmtTime(totalLength(s.keep))}</span>
          <span>{fmtTime(end)} 끝</span>
        </div>
        <div className="chips" role="group" aria-label="길이 편집">
          <button type="button" className="chip" onClick={() => trim(now, end)}>
            지금 위치에서 시작
          </button>
          <button type="button" className="chip" onClick={() => trim(start, now)}>
            지금 위치에서 끝
          </button>
          <button type="button" className={`chip${cutFrom !== null ? " on" : ""}`} onClick={markCut}>
            {cutFrom === null ? "빼는 구간 시작 표시" : `${fmtTime(cutFrom)}부터 지금까지 빼기`}
          </button>
          <button type="button" className="chip" onClick={() => update({ keep: defaultSettings(duration).keep })}>
            길이 처음으로
          </button>
        </div>
        <div className="muted" style={{ marginTop: 8 }}>
          간주를 빼려면: 간주 시작에서 &lsquo;빼는 구간 시작 표시&rsquo; → 간주 끝까지 재생하거나 이동 → 한 번 더 누르기.
        </div>
      </div>

      <div className="block">
        <h3>페이드 인·아웃 <Tier name="Basic" /></h3>
        <div className="chips" role="group" aria-label="시작 페이드 인">
          {FADE_IN.map((v) => (
            <button key={v} type="button" className={`chip${s.fadeIn === v ? " on" : ""}`} aria-pressed={s.fadeIn === v} onClick={() => update({ fadeIn: v })}>
              {v === 0 ? "바로 시작" : `${v}초 페이드 인`}
            </button>
          ))}
        </div>
        <div className="chips" role="group" aria-label="끝 페이드 아웃">
          {FADE_OUT.map((v) => (
            <button key={v} type="button" className={`chip${s.fadeOut === v ? " on" : ""}`} aria-pressed={s.fadeOut === v} onClick={() => update({ fadeOut: v })}>
              {v === 0 ? "그대로 끝" : `${v}초 페이드 아웃`}
            </button>
          ))}
        </div>
        <div className="muted" style={{ marginTop: 6 }}>페이드는 완성본에서 들어 볼 수 있어요.</div>
      </div>

      <div className="block">
        <h3>키 <Tier name="Advanced" /></h3>
        <div className="muted">반음 단위. 남자분이 여자 노래를 부르면 보통 −3 ~ −5, 반대는 +3 ~ +5가 편해요. 바꾼 키는 완성본에서 들어 볼 수 있어요.</div>
        <div className="keys" role="group" aria-label="키 선택">
          {KEYS.map((k) => (
            <button key={k} type="button" className={`${s.key === k ? "on" : ""}${k === 0 ? " zero" : ""}`} aria-pressed={s.key === k} onClick={() => update({ key: k })}>
              {k > 0 ? `+${k}` : k < 0 ? `−${-k}` : "0"}
            </button>
          ))}
        </div>
        <div className="keyhint">
          <span>낮게</span>
          <span>원래 키</span>
          <span>높게</span>
        </div>
      </div>

      <div className="block">
        <h3>연습용 MR 보컬 크기 {s.guideDb !== -12 && <Tier name="Advanced" />}</h3>
        <div className="muted">연습용 MR에 남길 원곡 보컬의 크기예요. &lsquo;연습용&rsquo;으로 들으면서 고르세요. 보통은 Basic, 작게·크게는 Advanced예요.</div>
        <div className="chips" role="group" aria-label="연습용 보컬 크기">
          {GUIDE.map((g) => (
            <button key={g.db} type="button" className={`chip${s.guideDb === g.db ? " on" : ""}`} aria-pressed={s.guideDb === g.db} onClick={() => update({ guideDb: g.db })}>
              {g.label}
            </button>
          ))}
        </div>
      </div>

      <div className="block">
        <h3>더 다듬고 싶다면 <Tier name="Pro" /></h3>
        <div className="muted">아래 항목은 음향 담당자가 직접 편집해 드려요(Pro, 19,900원).</div>
        <ul className="extras">
          <li>
            <span className="chip" style={{ cursor: "default" }}>
              요구에 맞춘 편집
            </span>
            <p>&ldquo;1:20~1:35를 줄여 주세요&rdquo;, &ldquo;시작할 때 드럼 소리를 넣어 주세요&rdquo;처럼 말씀해 주시면 담당자가 직접 편집해 드려요.</p>
          </li>
          <li>
            <span className="chip" style={{ cursor: "default" }}>
              두 곡 이어 붙이기
            </span>
            <p>두 곡을 한 MR로 자연스럽게 이어 드려요. 키와 이음새를 맞춰 끊김 없이 넘어가요.</p>
          </li>
        </ul>
        <div className="muted" style={{ marginTop: 8 }}>
          지금은 <a href={`mailto:hello@ladidalab.com?subject=${encodeURIComponent("[Pro 편집 요청] " + name)}`}>hello@ladidalab.com</a>으로 원하시는 내용을 보내 주세요.
        </div>
      </div>

      <div className="summary">
        <div>
          <span className="muted">완성본 길이</span>
          <br />
          <b>{fmtTime(totalLength(s.keep))}</b> <span className="muted">· 원곡 {fmtTime(duration)} · {s.key === 0 ? "원래 키" : `키 ${s.key > 0 ? "+" : "−"}${Math.abs(s.key)}`}</span>
          <br />
          <span className="tier" style={{ margin: 0 }}>
            {PLAN_LABEL[plan]}
          </span>{" "}
          <span className="muted">{plan === "advanced" ? "키 조절·보컬 크기를 써서 Advanced로 받아요" : "Basic으로 받아요"} (Beta 기간 무료)</span>
        </div>
        <button type="button" className="btn fill" onClick={() => void make()} disabled={busy || rendering}>
          {rendering ? "만드는 중… (30초쯤)" : busy ? "시작하는 중…" : "완성본 만들기"}
        </button>
      </div>
      {error && (
        <p role="alert" style={{ color: "var(--accent)" }}>
          {error}
        </p>
      )}
    </section>
  );
}

/** 남긴 구간 사이·바깥의 빠진 구간(화면 표시용). */
function gaps(keep: [number, number][], start: number, end: number, duration: number): [number, number][] {
  const out: [number, number][] = [];
  if (start > 0) out.push([0, start]);
  for (let i = 1; i < keep.length; i++) out.push([keep[i - 1][1], keep[i][0]]);
  if (end < duration) out.push([end, duration]);
  return out;
}
