"use client";

import { useCallback, useEffect, useRef, useState } from "react";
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
  peaks,
  fadeGain,
  TEMPO,
  toEdit,
  totalLength,
  type WeddingSettings,
} from "@/lib/wedding";
import { KEY_POLL_MS, keyState, type KeyRow } from "@/lib/key-change";

const WAVE_BARS = 180;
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
  // 키 미리 듣기: Lab 키 조절(request_key_change)로 바꾼 키의 전곡 MR을 받아 재생한다(워터마크 없는 MR은 이 화면에서 이미 들림).
  const [keyRows, setKeyRows] = useState<Record<number, KeyRow>>({});
  const [keyUrls, setKeyUrls] = useState<Record<number, string>>({});
  const [keyErr, setKeyErr] = useState(false);
  const [wave, setWave] = useState<number[] | null>(null);
  // 파형: MR을 브라우저에서 낮은 샘플레이트로 풀어 막대 높이를 구한다(실패하면 막대 없이)
  useEffect(() => {
    if (!mrUrl) return;
    let off = false;
    (async () => {
      try {
        const buf = await (await fetch(mrUrl)).arrayBuffer();
        const ctx = new OfflineAudioContext(1, 1, 8000);
        const audio = await ctx.decodeAudioData(buf);
        const ch = Array.from({ length: audio.numberOfChannels }, (_, i) => audio.getChannelData(i));
        const p = peaks(ch, WAVE_BARS);
        const top = Math.max(...p) || 1;
        if (!off) setWave(p.map((v) => v / top));
      } catch {
        // 파형은 보조 표시라 실패해도 편집은 된다
      }
    })();
    return () => {
      off = true;
    };
  }, [mrUrl]);
  const [proText, setProText] = useState("");
  const [proContact, setProContact] = useState("");
  const [proBusy, setProBusy] = useState(false);
  const [proSent, setProSent] = useState(false);
  const [proErr, setProErr] = useState(false);
  const proOk = !!proText.trim() && /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(proContact.trim());

  async function sendPro() {
    setProBusy(true);
    setProErr(false);
    const { error: e } = await createClient().rpc("submit_pro_request", {
      p_job_id: jobId,
      p_body: proText.trim(),
      p_contact: proContact.trim(),
      p_settings: s,
    });
    setProBusy(false);
    if (e) setProErr(true);
    else setProSent(true);
  }
  const resumeAt = useRef<{ t: number; play: boolean } | null>(null);
  const keyNow = keyState(keyRows[s.key] ?? null, new Date());
  const keyUrl = s.key !== 0 ? keyUrls[s.key] : undefined;
  const src = keyUrl ?? mrUrl;
  const rate = 1 + s.tempo / 100;
  const listen = keyUrl ? "mr" : mode; // 키를 바꾼 MR에는 원래 키 보컬을 겹치지 않는다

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
    if (voc.current) voc.current.volume = listen === "practice" ? Math.min(1, 10 ** (s.guideDb / 20)) : 0;
  }, [listen, s.guideDb]);

  // 빠르기: 브라우저가 음정을 그대로 두고 빠르기만 바꿔 재생한다
  useEffect(() => {
    for (const a of [mr.current, voc.current]) if (a) {
      a.preservesPitch = true;
      a.playbackRate = rate;
    }
  }, [rate, src]);

  const refreshKeys = useCallback(async () => {
    const { data } = await createClient().from("key_requests").select("semitones, status, output_path, created_at").eq("job_id", jobId);
    if (data) setKeyRows(Object.fromEntries(data.map((r) => [r.semitones, r as KeyRow])));
  }, [jobId]);

  useEffect(() => {
    const id = setTimeout(refreshKeys, 0);
    return () => clearTimeout(id);
  }, [refreshKeys]);

  const keyPending = keyNow === "waiting" || keyNow === "working";
  useEffect(() => {
    if (!keyPending) return;
    const id = setInterval(refreshKeys, KEY_POLL_MS);
    return () => clearInterval(id);
  }, [keyPending, refreshKeys]);

  const keyPath = keyNow === "done" ? keyRows[s.key]?.output_path : null;
  useEffect(() => {
    if (!keyPath || keyUrls[s.key]) return;
    const k = s.key;
    let off = false;
    void createClient().storage.from("results").createSignedUrl(keyPath.replace(/.mp3$/, "_preview.mp3"), 3600).then(({ data }) => {
      if (!off && data) setKeyUrls((u) => ({ ...u, [k]: data.signedUrl }));
    });
    return () => {
      off = true;
    };
  }, [keyPath, s.key, keyUrls]);

  // 파일이 바뀌어도(키 미리 듣기 켜고 끔) 듣던 자리에서 이어 간다
  const prevSrc = useRef(src);
  if (prevSrc.current !== src) {
    prevSrc.current = src;
    resumeAt.current = { t: mr.current?.currentTime ?? 0, play: !!mr.current && !mr.current.paused };
  }
  function onLoaded() {
    const a = mr.current;
    const r = resumeAt.current;
    if (!a) return;
    a.preservesPitch = true;
    a.playbackRate = rate;
    if (!r) return;
    resumeAt.current = null;
    a.currentTime = r.t;
    if (r.play) void a.play();
  }

  async function previewKey() {
    setKeyErr(false);
    const { data, error: e } = await createClient().rpc("request_key_change", { p_job_id: jobId, p_semitones: s.key });
    const row = (data as KeyRow[] | null)?.[0];
    if (e || !row) return setKeyErr(true);
    setKeyRows((all) => ({ ...all, [s.key]: row }));
  }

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
    if (voc.current && !voc.current.paused && Math.abs(voc.current.currentTime - a.currentTime) > 0.15) voc.current.currentTime = a.currentTime;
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
      if (!keyUrl) void voc.current?.play();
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
    router.replace(`/wedding/make/${jobId}`); // ?edit=1을 떼고 Step 3(만드는 중) 화면으로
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
          <button type="button" className={listen === "mr" ? "on" : undefined} aria-pressed={listen === "mr"} onClick={() => setMode("mr")}>
            MR
          </button>
          <button type="button" className={listen === "practice" ? "on" : undefined} aria-pressed={listen === "practice"} onClick={() => setMode("practice")} disabled={!vocalsUrl || !!keyUrl} title={keyUrl ? "연습용은 원래 키로만 들을 수 있어요" : undefined}>
            연습용
          </button>
        </div>
        {mrUrl && (
          <audio ref={mr} src={src ?? undefined} preload="auto" onLoadedMetadata={onLoaded} onTimeUpdate={onTime} onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)} />
        )}
        {vocalsUrl && <audio ref={voc} src={vocalsUrl} preload="auto" />}
      </div>
      <p className="muted" style={{ marginTop: 8 }}>
        {mrUrl
          ? "여기서 듣는 소리는 미리듣기용 저음질(모노 64kbps)이에요. 완성본은 고음질(WAV · MP3 320kbps 스테레오)로 받아요."
          : "이 곡은 미리듣기 파일이 없어요. 곡을 다시 올려 주세요."}
      </p>

      <div className="block">
        <h3>길이 <Tier name="Basic" /></h3>
        <div className="muted">아래 막대를 눌러 그 위치로 이동해요. 짙은 부분은 완성본에서 빠져요.</div>
        <div
          className="wave"
          style={{ height: 72, cursor: "pointer" }}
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
          {wave && (
            <svg viewBox={`0 0 ${WAVE_BARS} 100`} preserveAspectRatio="none" aria-hidden="true">
              {wave.map((v, i) => {
                const t = ((i + 0.5) / WAVE_BARS) * duration;
                const g = fadeGain(t, s.keep, s.fadeIn, s.fadeOut);
                const kept = s.keep.some(([a, b]) => t >= a && t < b);
                const h = Math.max(1.5, v * 90 * (kept ? g : 1));
                const fading = kept && g < 0.999;
                return <rect key={i} x={i + 0.15} width={0.7} y={50 - h / 2} height={h} fill={fading ? "#FF3D7F" : "#2a2a2a"} opacity={kept ? 0.85 : 0.35} />;
              })}
            </svg>
          )}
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
        <div className="muted">페이드 인: 시작할 때 소리가 0에서 점점 커져요. 페이드 아웃: 끝날 때 소리가 점점 작아지며 사라져요.</div>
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
        <div className="muted" style={{ marginTop: 6 }}>위 파형에 페이드가 분홍색으로 표시돼요. 소리는 완성본에서 들어 볼 수 있어요.</div>
      </div>

      <div className="block">
        <h3>키 <Tier name="Advanced" /></h3>
        <div className="muted">반음 단위. 남자분이 여자 노래를 부르면 보통 −3 ~ −5, 반대는 +3 ~ +5가 편해요. 키를 고르고 &lsquo;이 키로 들어 보기&rsquo;를 누르면 1분쯤 뒤 위 플레이어가 그 키로 바뀌어요.</div>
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
        {s.key !== 0 && (
          <div className="chips" style={{ marginTop: 8 }}>
            {keyUrl ? (
              <span className="muted">지금 플레이어는 키 {s.key > 0 ? "+" : "−"}{Math.abs(s.key)}로 들려요.</span>
            ) : keyPending ? (
              <span className="muted">키 {s.key > 0 ? "+" : "−"}{Math.abs(s.key)} 만드는 중… (1분쯤)</span>
            ) : (
              <button type="button" className="chip" onClick={() => void previewKey()}>
                {keyNow === "failed" || keyNow === "stalled" ? "다시 들어 보기" : "이 키로 들어 보기"}
              </button>
            )}
          </div>
        )}
        {keyErr && <div className="muted" role="alert">키를 바꾸지 못했어요. 잠시 뒤 다시 눌러 주세요.</div>}
      </div>

      <div className="block">
        <h3>빠르기 <Tier name="Advanced" /></h3>
        <div className="muted">음정은 그대로 두고 빠르기만 바꿔요. 바로 위 플레이어에 반영돼요.</div>
        <div className="chips" role="group" aria-label="빠르기">
          {TEMPO.map((v) => (
            <button key={v} type="button" className={`chip${s.tempo === v ? " on" : ""}`} aria-pressed={s.tempo === v} onClick={() => update({ tempo: v })}>
              {v === 0 ? "원래 빠르기" : `${v > 0 ? "+" : "−"}${Math.abs(v)}% ${v > 0 ? "빠르게" : "느리게"}`}
            </button>
          ))}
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
        <div style={{ marginTop: 10 }}>
          <label className="muted" htmlFor="pro-text">원하시는 편집</label>
          <textarea
            id="pro-text"
            value={proText}
            onChange={(e) => setProText(e.target.value.slice(0, 1000))}
            rows={4}
            placeholder="예) 1:20~1:35를 줄이고, 마지막 후렴을 한 번 더 반복해 주세요."
            style={{ width: "100%", marginTop: 4, padding: 10, borderRadius: 10, border: "1px solid #ddd", font: "inherit" }}
          />
          <label className="muted" htmlFor="pro-contact" style={{ display: "block", marginTop: 8 }}>
            Pro를 선택하시는 경우, 해당 곡의 상세 편집내용 설명을 위해 이메일로 연락이 필요할 수 있습니다. 연락가능한 메일주소를 남겨주세요
          </label>
          <input id="pro-contact" type="email" value={proContact} onChange={(e) => setProContact(e.target.value.slice(0, 200))} placeholder="name@example.com" style={{ display: "block", width: "100%", marginTop: 4, padding: 8, borderRadius: 10, border: "1px solid #ddd", font: "inherit" }} />
          <div className="chips" style={{ marginTop: 8 }}>
            {proSent ? (
              <span className="muted">요청을 받았어요. 필요하면 남겨 주신 메일로 연락드릴게요.</span>
            ) : (
              <button type="button" className="chip" disabled={!proOk || proBusy} style={proOk ? undefined : { opacity: 0.5 }} onClick={() => void sendPro()}>
                {proBusy ? "보내는 중…" : "Pro 편집 요청하기"}
              </button>
            )}
          </div>
          {proErr && <div className="muted" role="alert">요청을 보내지 못했어요. 잠시 뒤 다시 누르거나 hello@ladidalab.com으로 보내 주세요.</div>}
          <div className="muted" style={{ marginTop: 6 }}>곡과 지금 설정이 함께 전달돼요. 이메일은 이 요청 연락에만 써요.</div>
        </div>
      </div>

      <div className="summary">
        <div>
          <span className="muted">완성본 길이</span>
          <br />
          <b>{fmtTime(totalLength(s.keep) / rate)}</b> <span className="muted">· 원곡 {fmtTime(duration)} · {s.key === 0 ? "원래 키" : `키 ${s.key > 0 ? "+" : "−"}${Math.abs(s.key)}`}{s.tempo !== 0 && ` · 빠르기 ${s.tempo > 0 ? "+" : "−"}${Math.abs(s.tempo)}%`}</span>
          <br />
          <span className="tier" style={{ margin: 0 }}>
            {PLAN_LABEL[plan]}
          </span>{" "}
          <span className="muted">{plan === "advanced" ? "키·빠르기·보컬 크기를 써서 Advanced로 받아요" : "Basic으로 받아요"} (Beta 기간 무료)</span>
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

