"use client";

import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { createClient } from "@/lib/supabase/client";
import { startJob } from "@/lib/start-job";
import { saveFirstTouch } from "@/lib/first-touch-client";
import { checkAudioFile } from "@/lib/audio-file";
import { formatSize, pickDroppedFile } from "@/lib/job-view";
import { dict, type AppTool, type Dict } from "@/lib/dict";
import { loadNames, rememberNames, saveNames } from "@/lib/job-names";
import type { Lang } from "@/lib/i18n";

/** 업로드 영역: 끌어다 놓거나 눌러서 곡을 고르고, "MR 만들기 시작"을 눌러야 올린다(대표 요청 2026-12-03). */
export function DropZone({
  userId,
  credits,
  unlimited,
  lang,
  tool,
}: {
  userId: string;
  credits: number;
  unlimited: boolean;
  lang: Lang;
  tool: AppTool;
}) {
  const t = dict(lang);
  const router = useRouter();
  const input = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [over, setOver] = useState(false);
  const [picked, setPicked] = useState<File | null>(null);
  const [crowd, setCrowd] = useState(false); // 관객 소리 지우기(12-14): 라이브 곡용 선택. 기본 꺼짐
  const [scoreKinds, setScoreKinds] = useState<Record<ScoreKind, boolean>>({ piano: true, drums: true }); // 악보 종류(12-27)
  const noCredits = !unlimited && credits < 1;
  const [message, setMessage] = useState<string | null>(noCredits ? t.errors.noCredits : null);
  const disabled = busy || noCredits;

  /** 고르기만 한다. 형식·크기가 틀리면 바로 알려 주고 고르지 않은 것으로 둔다. */
  function pick(file: File | null) {
    if (!file || disabled) return;
    const check = checkAudioFile(file.name, file.size, lang);
    if (input.current) input.current.value = "";
    if (!check.ok) {
      setPicked(null);
      setMessage(check.reason);
      return;
    }
    setMessage(null);
    setPicked(file);
  }

  async function send(file: File | null) {
    if (!file || disabled) return;
    setBusy(true);
    setMessage(null);
    const supabase = createClient();
    await saveFirstTouch(supabase); // 익명 생성 때 못 붙였으면(구글 로그인·기존 사용자) 첫 작업 때 붙인다
    const bucket = supabase.storage.from("uploads");
    const result = await startJob(file, {
      userId,
      newId: () => crypto.randomUUID(),
      upload: (path, f) =>
        bucket.upload(path, f, { contentType: f.type || "application/octet-stream", upsert: false }),
      remove: (path) => bucket.remove([path]),
      createJob: async (jobId, inputPath, originalName) => {
        const r = await supabase.rpc("create_job", {
          p_job_id: jobId,
          p_input_path: inputPath,
          p_original_name: originalName,
          p_tool: tool,
          p_crowd: tool === "score" ? false : crowd,
          // 악보 종류(12-27). 마이그레이션 20261227120000 원격 적용 확인 뒤 다시 보냄(12-30).
          // DB 함수에 없는 인자를 보내면 create_job 전체가 실패하니, 인자를 늘릴 땐 원격 적용을 먼저 한다.
          p_score_kinds: (Object.keys(scoreKinds) as ScoreKind[]).filter((k) => scoreKinds[k]),
        });
        if (!r.error) saveNames(rememberNames(loadNames(), [{ id: jobId, original_name: originalName }]));
        return r;
      },
    }, lang);
    setBusy(false);
    if (result.ok) {
      setPicked(null);
      router.refresh();
    }
    else setMessage(result.message);
  }

  return (
    <div className="flex flex-col gap-3">
      {tool === "score" && <ScorePicker t={t.drop} on={scoreKinds} setOn={setScoreKinds} disabled={busy} />}
      <label
        htmlFor="file"
        onDragOver={(e) => {
          e.preventDefault();
          if (!disabled) setOver(true);
        }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setOver(false);
          pick(pickDroppedFile(e.dataTransfer.files));
        }}
        className={`relative flex min-h-[240px] flex-col items-center justify-center gap-4 rounded-3xl border-[1.5px] border-dashed bg-surface p-8 text-center sm:min-h-[280px] ${
          over ? "border-accent" : "border-wave-plain"
        } ${disabled ? "cursor-not-allowed opacity-60" : "cursor-pointer"}`}
      >
        <svg width="48" height="48" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="var(--accent)" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
          <path d="M12 16V4M7 9l5-5 5 5" />
          <path d="M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3" />
        </svg>
        <span className="text-xl font-bold sm:text-[22px]">
          {busy ? t.drop.uploading : t.drop.prompt}
        </span>
        <span className="font-mono text-[13px] text-ink-dimmer">{t.drop.formats}</span>
        <input
          ref={input}
          id="file"
          type="file"
          accept=".mp3,.wav,.flac,.m4a,audio/*"
          disabled={disabled}
          onChange={(e) => pick(e.target.files?.[0] ?? null)}
          className="sr-only"
        />
      </label>
      {tool !== "score" && (
      <label className="flex cursor-pointer items-start gap-3 rounded-[20px] border border-line bg-surface p-4 sm:p-5">
        <input
          type="checkbox"
          checked={crowd}
          disabled={busy}
          onChange={(e) => setCrowd(e.target.checked)}
          className="mt-1 h-5 w-5 flex-none accent-[var(--accent)]"
        />
        <span className="flex flex-col gap-1">
          <span className="font-semibold">{t.drop.crowd}</span>
          <span className="text-sm text-text-sub">{t.drop.crowdHint}</span>
        </span>
      </label>
      )}
      {picked && (
        <div className="flex flex-col gap-4 rounded-[20px] border border-line bg-surface p-5 sm:flex-row sm:items-center sm:justify-between sm:p-6">
          <div className="flex min-w-0 flex-col gap-1">
            <span className="font-mono text-xs text-ink-dimmer">{t.drop.picked}</span>
            <span className="text-lg font-bold break-all">{picked.name}</span>
            <span className="font-mono text-[13px] text-ink-dimmer">{formatSize(picked.size)}</span>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={() => setPicked(null)}
              disabled={busy}
              className="min-h-11 rounded-full border border-line px-5 text-text disabled:opacity-60"
            >
              {t.drop.other}
            </button>
            <button
              type="button"
              onClick={() => void send(picked)}
              disabled={disabled}
              className="min-h-12 rounded-full bg-accent px-7 font-bold text-on-accent disabled:opacity-60"
            >
              {busy ? t.drop.uploading : startLabel(tool, t.drop)}
            </button>
          </div>
        </div>
      )}
      {message && (
        <p role="alert" className="text-accent">
          {message}
        </p>
      )}
    </div>
  );
}

/** 보컬 제거/악기 분리/악보 생성, 들어온 메뉴에 맞는 시작 버튼 문구(대표 12-27: 셋 다 '보컬 제거 시작'으로 뜨던 문제). */
function startLabel(tool: AppTool, t: Dict["drop"]): string {
  return tool === "stem" ? t.startStem : tool === "score" ? t.startScore : t.startMr;
}

type ScoreKind = "piano" | "drums";

/** 악보 종류 고르기(대표 12-26, 12-27 선택 해제 가능하게·실제 작업에 반영되게 수정). 피아노·드럼은 곡에 없으면
 * 건너뛰고, 나머지는 준비 중. 최소 하나는 선택돼 있어야 해서 마지막 하나는 끌 수 없다. 고른 것만 create_job에
 * 실려 가서, 엔진도 고른 악보만 만든다(worker/main.py score_stem_tracks). */
function ScorePicker({
  t,
  on,
  setOn,
  disabled,
}: {
  t: Dict["drop"];
  on: Record<ScoreKind, boolean>;
  setOn: (update: (prev: Record<ScoreKind, boolean>) => Record<ScoreKind, boolean>) => void;
  disabled: boolean;
}) {
  function toggle(kind: ScoreKind) {
    setOn((prev) => {
      const next = !prev[kind];
      if (!next && Object.values(prev).filter(Boolean).length <= 1) return prev; // 마지막 하나는 끄지 못한다
      return { ...prev, [kind]: next };
    });
  }

  const items: [ScoreKind, string][] = [
    ["piano", t.scorePiano],
    ["drums", t.scoreDrums],
  ];

  return (
    <fieldset className="m-0 flex flex-col gap-3 rounded-[20px] border border-line bg-surface p-4 sm:p-5">
      <legend className="sr-only">{t.scorePick}</legend>
      <span aria-hidden="true" className="font-semibold">{t.scorePick}</span>
      <div className="flex flex-wrap gap-2">
        {items.map(([kind, name]) => (
          <label
            key={kind}
            className={`inline-flex min-h-11 cursor-pointer items-center gap-2 rounded-full border-[1.5px] px-4 font-semibold ${
              on[kind] ? "border-accent" : "border-line text-ink-dimmer"
            }`}
          >
            <input
              type="checkbox"
              checked={on[kind]}
              onChange={() => toggle(kind)}
              disabled={disabled}
              className="h-4 w-4 accent-[var(--accent)]"
            />
            {name}
          </label>
        ))}
        {t.scoreOthers.map((name) => (
          <label key={name} className="inline-flex min-h-11 items-center gap-2 rounded-full border border-line px-4 text-ink-dimmer">
            <input type="checkbox" disabled className="h-4 w-4" />
            {name}
            <span className="font-mono text-[11px]">{t.scoreSoon}</span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}
