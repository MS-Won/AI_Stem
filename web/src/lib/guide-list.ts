// 가이드(글) 목록. 파일을 읽지 않는 순수 데이터라 어디서나 가져다 쓸 수 있다.
// 글을 하나 늘릴 때: ① 여기 GUIDES에 한 줄 ② content/guides/<slug>.md(한국어)와 content/guides/en/<slug>.md(영어)
// ③ app/guides/<slug>/page.tsx와 app/en/guides/<slug>/page.tsx (두 줄짜리, 기존 글을 복사). 모든 글은 두 언어 모두 있어야 한다(테스트가 확인).

import type { Lang } from "@/lib/i18n";

export type GuideText = { title: string; description: string };
export type Guide = {
  slug: string;
  /** 처음 올린 날(YYYY-MM-DD). */
  date: string;
  ko: GuideText;
  en: GuideText;
  /** 글 끝 안내 버튼. 기본은 보컬 제거, "score"는 악보 만들기(12-27). */
  cta?: "score";
};

/** 새 글이 위로 오게 쌓는다. */
export const GUIDES: readonly Guide[] = [
  {
    slug: "worship-song-piano-sheet-music",
    date: "2027-01-01",
    cta: "score",
    ko: {
      title: "찬양곡 피아노 악보 만들기 — 공식 악보 없는 새 CCM, AI 채보로 뽑는 법",
      description:
        "새로 나온 찬양곡은 공식 피아노 악보가 아직 없는 경우가 많습니다. 음원에서 피아노만 분리해 채보하는 법, 찬양곡에서 특히 조심할 점(라이브 합창·신스 패드), 피아노가 늦게 들어오는 곡을 반주자가 바로 쓸 수 있게 정리하는 법까지 담았습니다.",
    },
    en: {
      title: "How to Get Piano Sheet Music for a Worship Song With No Official Score Yet",
      description:
        "New worship songs can go months without an official piano score. How to separate the piano and transcribe it, what makes worship recordings harder (live congregation vocals, synth pads), and how a late piano entry gets handled.",
    },
  },
  {
    slug: "piano-sheet-music-from-audio",
    date: "2026-12-27",
    cta: "score",
    ko: {
      title: "노래 음원으로 피아노 악보 만드는 법 — MP3를 악보로 바꾸는 AI 채보",
      description:
        "음원(MP3)을 피아노 악보로 바꾸려면 피아노만 먼저 떼어 낸 뒤 채보하는 것이 가장 정확합니다. AI 채보가 잘 되는 곡과 어려운 곡, 받은 악보를 MuseScore에서 고치는 법, 저작권 주의점까지 정리했습니다.",
    },
    en: {
      title: "How to Turn a Song (MP3) into Piano Sheet Music with AI",
      description:
        "Separate the piano first, then transcribe it. Which recordings work well, how to check and fix the AI draft in MuseScore, and what you can do with a transcription of a copyrighted song.",
    },
  },
  {
    slug: "drum-sheet-music-from-song",
    date: "2026-12-27",
    cta: "score",
    ko: {
      title: "드럼 악보 따는 법 — 노래에서 드럼만 듣고 악보 만들기 (AI 드럼 채보)",
      description:
        "노래에서 드럼 악보를 따려면 드럼만 분리해 듣는 것이 시작입니다. 드럼 악보 읽는 법(어느 줄이 어느 북인지), AI 드럼 채보로 초안을 받고 고치는 법, 아직 어려운 부분을 정리했습니다.",
    },
    en: {
      title: "How to Get Drum Sheet Music from a Song (Drum Transcription)",
      description:
        "Start by isolating the drums. How to read drum notation, how to get an AI drum transcription draft and fix it, and where automatic drum transcription still struggles.",
    },
  },
  {
    slug: "instrumental-version-copyright",
    date: "2026-12-06",
    ko: {
      title: "MR에도 저작권이 있을까? 짧은 답: 대부분 있어요 — MR 저작권 쉽게 정리",
      description:
        "대부분 있습니다. 보호받는 곡으로 만든 MR은 보컬을 지워도 곡(작사·작곡)과 음원(녹음)의 권리가 그대로 남아요. 보호 기간이 끝난 경우, 연습과 공개 사용의 차이를 쉽게 정리했습니다. 법률 자문이 아닙니다.",
    },
    en: {
      title: "Are Instrumentals Copyrighted? Short Answer: Usually, Yes",
      description:
        "Usually, yes. Removing the vocals doesn't make a song copyright-free: if the song and recording are protected, both sets of rights remain. When private practice is lower-risk, and when you need permission.",
    },
  },
  {
    slug: "worship-backing-tracks",
    date: "2026-12-06",
    ko: {
      title: "MR이 없는 찬양곡, 찬양 MR 구하고 만드는 법",
      description:
        "공식 MR·멀티트랙을 먼저, 교회의 이용 허락을 그다음에 확인하세요. 그래도 없을 때 스튜디오 음원으로 찬양팀 연습용 MR을 만드는 방법을 정리했습니다.",
    },
    en: {
      title: "Worship Backing Tracks for Songs That Don't Have One",
      description:
        "Official tracks and multitracks first, church licences second, and when nothing exists, how to make a rehearsal track for your worship team from a studio recording.",
    },
  },
  {
    slug: "musical-theatre-backing-tracks",
    date: "2026-12-06",
    ko: {
      title: "뮤지컬 MR을 못 찾을 때 — 오디션·입시 준비용 반주 구하는 법",
      description:
        "오디션이나 시험은 다가오는데 뮤지컬 MR이 없나요? 무엇이 요구되는지 확인하고, 공식 MR을 찾거나, 피아노 반주를 녹음하거나, 캐스트 음반으로 연습용 MR을 만드는 방법을 정리했습니다.",
    },
    en: {
      title: "Musical Theatre Backing Tracks: What to Do When You Can't Find One",
      description:
        "Audition or exam coming up and no backing track? Check what is required, find an official track, record a pianist, or make a practice track from a cast recording.",
    },
  },
  {
    slug: "backing-track-from-existing-song",
    date: "2026-12-06",
    ko: {
      title: "원곡으로 MR 만들기 — 보컬제거부터 키 조절, 내려받기까지",
      description:
        "노래방 버전이 없는 곡도 MR을 직접 만들 수 있습니다. 알맞은 파일 고르기, AI로 보컬 제거하기, 결과 들어 보기, 키 바꾸기, 알맞은 형식으로 내려받기까지 순서대로 정리했습니다.",
    },
    en: {
      title: "How to Make a Backing Track From an Existing Song",
      description:
        "Make an instrumental version of a song yourself: choosing the right file, removing vocals with AI, checking the result, changing the key and exporting in the right format.",
    },
  },
  {
    slug: "choir-backing-track-from-recording",
    date: "2026-12-06",
    ko: {
      title: "음원으로 합창 MR 만드는 법 — 성가대·합창단 연습용 반주",
      description:
        "합창곡 반주 음원이 없나요? 공식 반주 음원부터 찾아보고, 없으면 음원으로 연습용 합창 MR을 만들면서 합창 구간이 텅 비지 않게 하는 방법을 정리했습니다.",
    },
    en: {
      title: "How to Make a Choir Backing Track From a Recording",
      description:
        "No accompaniment track for your choir piece? Check for an official one first, then learn how to make a rehearsal backing track from a recording and keep the choir sections from sounding thin.",
    },
  },
  {
    slug: "choir-mr-sounds-empty",
    date: "2026-12-04",
    ko: {
      title: "합창이 나오는 곡은 왜 MR이 텅 비어 들릴까 — 합창 구간까지 꽉 찬 MR 만들기",
      description:
        "보컬제거로 MR을 만들면 합창·코러스 구간에서 반주까지 같이 빠져 텅 비어 들립니다. 왜 그런지, 그리고 원곡에 있던 반주를 되살려 합창 MR·성가대 MR을 꽉 차게 만드는 방법을 정리했습니다.",
    },
    en: {
      title: "Why Backing Tracks Sound Empty When the Choir Comes In — and How to Fix It",
      description:
        "Vocal removers often strip the accompaniment along with a choir, leaving a hollow backing track. Here is why it happens and how to restore the instruments from the original mix for a full choir backing track.",
    },
  },
];

export const GUIDES_BASE = "/guides";

export function guideBase(slug: string): string {
  return `${GUIDES_BASE}/${slug}`;
}

/** 한국어 기준 주소(목록 + 글마다). sitemap에 싣는다. */
export const GUIDE_PATHS: readonly string[] = [GUIDES_BASE, ...GUIDES.map((g) => guideBase(g.slug))];

export function findGuide(slug: string): Guide | undefined {
  return GUIDES.find((g) => g.slug === slug);
}

export function guideText(g: Guide, lang: Lang): GuideText {
  return g[lang];
}
