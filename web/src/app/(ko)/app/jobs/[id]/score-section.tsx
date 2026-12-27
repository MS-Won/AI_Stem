import { dict, fill } from "@/lib/dict";
import type { Lang } from "@/lib/i18n";
import { keyLabel, type ScoreInfo, type ScoreKind, type ScoreState } from "@/lib/score-view";

export type ScoreView = {
  info: ScoreInfo | undefined;
  mp3Url: string | null;
  pageUrls: string[];
  downloads: { key: string; label: string; primary: boolean; url: string | null }[];
};

/** Ladida Score: 피아노 악보(12-23)·드럼 악보(12-27), AI 초안. 첫 쪽은 바로, 나머지는 펼쳐서 본다. */
export function ScoreSection({ state, view, lang, kind = "piano" }: { state: ScoreState; view: ScoreView | null; lang: Lang; kind?: ScoreKind }) {
  const t = dict(lang).result;
  if (state === "none") return null;
  const drums = kind === "drums";
  const title = drums ? t.scoreDrumTitle : t.scoreTitle;
  const pageAlt = drums ? t.scoreDrumPageAlt : t.scorePageAlt;
  const head = (
    <div className="flex flex-col gap-1.5">
      <span className="font-mono text-xs tracking-[0.14em] text-accent">{t.scoreBadge}</span>
      <h2 className="m-0 text-[22px] font-bold">{title}</h2>
    </div>
  );
  if (state !== "ready" || !view || !view.pageUrls.length) {
    return (
      <section className="flex flex-col gap-3 border-t border-line pt-6">
        {head}
        <p className="m-0 text-sm text-text-sub">{state === "absent" ? (drums ? t.scoreNoDrums : t.scoreNoPiano) : drums ? t.scoreDrumFailed : t.scoreFailed}</p>
      </section>
    );
  }
  const [first, ...rest] = view.pageUrls;
  const info = view.info;
  return (
    <section className="flex flex-col gap-4 border-t border-line pt-6">
      {head}
      <p className="m-0 text-sm text-text-sub">{drums ? t.scoreDrumIntro : t.scoreIntro}</p>
      {info && (
        <p className="m-0 text-sm font-semibold text-text">
          {drums || !info.key
            ? fill(t.scoreDrumMeta, { tempo: info.tempo, pages: info.pages })
            : fill(t.scoreMeta, { tempo: info.tempo, key: keyLabel(info.key, lang), pages: info.pages })}
        </p>
      )}
      {view.mp3Url && (
        <div className="flex flex-col gap-1.5">
          <span className="text-sm text-ink-dimmer">{t.scorePlay}</span>
          <audio controls preload="none" src={view.mp3Url} className="w-full" />
        </div>
      )}
      <ScorePage url={first} alt={fill(pageAlt, { n: 1 })} />
      {rest.length > 0 && (
        <details className="flex flex-col gap-3">
          <summary className="cursor-pointer text-sm font-semibold text-text">{fill(t.scoreMorePages, { n: rest.length })}</summary>
          <div className="mt-3 flex flex-col gap-3">
            {rest.map((u, i) => (
              <ScorePage key={u} url={u} alt={fill(pageAlt, { n: i + 2 })} />
            ))}
          </div>
        </details>
      )}
      <div className="flex flex-wrap gap-3">
        {view.downloads.map((d) =>
          d.url ? (
            <a
              key={d.key}
              href={d.url}
              className={
                d.primary
                  ? "inline-flex min-h-[52px] items-center rounded-full bg-accent px-[26px] font-bold text-on-accent no-underline"
                  : "inline-flex min-h-[52px] items-center rounded-full border border-line px-[26px] text-text-sub no-underline"
              }
            >
              {d.label}
            </a>
          ) : null,
        )}
      </div>
      <p className="m-0 text-xs leading-relaxed text-text-sub">{t.scoreNote}</p>
    </section>
  );
}

function ScorePage({ url, alt }: { url: string; alt: string }) {
  // 휴대폰에선 그림이 작아 누르면 원래 크기로 연다. 서명된 저장소 주소라 next/image 최적화를 거치지 않는다
  return (
    <a href={url} target="_blank" rel="noopener noreferrer" className="block w-full max-w-[760px]">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={url} alt={alt} loading="lazy" className="block h-auto w-full border border-line bg-white" />
    </a>
  );
}
