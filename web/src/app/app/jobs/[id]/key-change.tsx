"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { createClient } from "@/lib/supabase/client";
import { dict, fill } from "@/lib/dict";
import { localePath, type Lang } from "@/lib/i18n";
import {
  KEY_POLL_MS,
  keyDownloadName,
  keyLabel,
  keyState,
  stepKey,
  KEY_MAX,
  KEY_MIN,
  type KeyRow,
  type KeyState,
} from "@/lib/key-change";

type Props = {
  jobId: string;
  originalName: string;
  /** 서명 URL 유효 시간(초): 작업 파일이 지워질 때까지 */
  ttl: number;
  /** 이미 있는 요청(반음 → 행). 만든 키는 다시 만들지 않고 바로 받는다. */
  initial: Record<number, KeyRow>;
  lang: Lang;
};

type Urls = { play: string; download: string };
const PENDING: KeyState[] = ["waiting", "working", "stalled"];

/** MR 키 조절(Beta 무료·무제한, 결제 도입 시 유료 기능 후보). */
export function KeyChange({ jobId, originalName, ttl, initial, lang }: Props) {
  const t = dict(lang).keyChange;
  const [n, setN] = useState(0);
  const [rows, setRows] = useState<Record<number, KeyRow>>(initial);
  const [urls, setUrls] = useState<Record<number, Urls>>({});
  const [now, setNow] = useState(() => new Date());
  const [sending, setSending] = useState(false);
  const [error, setError] = useState(false);

  const state = keyState(rows[n] ?? null, now);
  const anyPending = Object.values(rows).some((r) => PENDING.includes(keyState(r, now)));

  const refresh = useCallback(async () => {
    const { data } = await createClient()
      .from("key_requests")
      .select("semitones, status, output_path, created_at")
      .eq("job_id", jobId);
    if (data) setRows(Object.fromEntries(data.map((r) => [r.semitones, r as KeyRow])));
    setNow(new Date());
  }, [jobId]);

  useEffect(() => {
    if (!anyPending) return;
    const id = setInterval(refresh, KEY_POLL_MS);
    return () => clearInterval(id);
  }, [anyPending, refresh]);

  // 완료된 키는 서명 URL을 한 번만 만든다(미리 듣기용 + 받기용 파일 이름)
  const row = rows[n];
  const path = state === "done" ? row?.output_path : null;
  useEffect(() => {
    if (!path || urls[n]) return;
    let off = false;
    const bucket = createClient().storage.from("results");
    Promise.all([
      bucket.createSignedUrl(path, ttl),
      bucket.createSignedUrl(path, ttl, { download: keyDownloadName(originalName, n, lang) }),
    ]).then(([a, b]) => {
      if (off || !a.data || !b.data) return;
      setUrls((u) => ({ ...u, [n]: { play: a.data.signedUrl, download: b.data.signedUrl } }));
    });
    return () => {
      off = true;
    };
  }, [path, n, urls, ttl, originalName, lang]);

  async function make() {
    setSending(true);
    setError(false);
    const { data, error: e } = await createClient().rpc("request_key_change", { p_job_id: jobId, p_semitones: n });
    setSending(false);
    const r = (data as KeyRow[] | null)?.[0];
    if (e || !r) {
      setError(true);
      return;
    }
    setNow(new Date());
    setRows((all) => ({ ...all, [n]: r }));
  }

  const round = "flex min-h-12 min-w-12 items-center justify-center rounded-full border border-line text-2xl text-text disabled:opacity-40";
  const label = keyLabel(n, lang);
  const u = urls[n];

  return (
    <section className="flex flex-col gap-4 border-t border-line pt-6">
      <div className="flex flex-col gap-1">
        <h2 className="m-0 text-[22px] font-bold">{t.title}</h2>
        <p className="m-0 text-sm text-text-sub">{t.desc}</p>
        <Link href={localePath("/mr-key", lang)} className="w-fit text-sm text-text-sub underline underline-offset-4 hover:text-accent">
          {t.guide}
        </Link>
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-2">
          <button type="button" aria-label={t.down} className={round} disabled={n <= KEY_MIN} onClick={() => setN((v) => stepKey(v, -1))}>
            −
          </button>
          <output aria-live="polite" className="min-w-[7.5rem] text-center text-xl font-extrabold tabular-nums">
            {label}
          </output>
          <button type="button" aria-label={t.up} className={round} disabled={n >= KEY_MAX} onClick={() => setN((v) => stepKey(v, 1))}>
            +
          </button>
        </div>
        {n !== 0 && (state === "none" || state === "failed") && (
          <button
            type="button"
            onClick={make}
            disabled={sending}
            className="min-h-12 rounded-full bg-text px-6 font-semibold text-bg disabled:opacity-60"
          >
            {t.make}
          </button>
        )}
      </div>

      {n === 0 && <p className="m-0 text-sm text-text-sub">{t.original}</p>}
      {n !== 0 && state === "waiting" && <p className="m-0 text-sm text-text-sub">{t.waiting}</p>}
      {n !== 0 && state === "working" && <p className="m-0 text-sm text-text-sub">{t.working}</p>}
      {n !== 0 && state === "stalled" && <p className="m-0 text-sm text-text-sub">{t.stalled}</p>}
      {n !== 0 && state === "failed" && <p className="m-0 text-sm text-accent">{t.failed}</p>}
      {error && <p className="m-0 text-sm text-accent">{t.error}</p>}
      {n !== 0 && state === "done" && u && (
        <div className="flex flex-col gap-3">
          <audio controls preload="none" src={u.play} aria-label={fill(t.preview, { key: label })} className="w-full" />
          <a
            href={u.download}
            className="inline-flex min-h-[52px] w-fit items-center gap-2.5 rounded-full bg-accent px-[26px] font-bold text-on-accent no-underline"
          >
            {fill(t.download, { key: label })}
          </a>
        </div>
      )}
    </section>
  );
}
