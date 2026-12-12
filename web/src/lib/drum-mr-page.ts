// 검색용 페이지 "드럼 연습용 MR 만들기 / 드럼 빼고 듣기"(대표 승인 2026-12-08).
// 노린 검색어: 드럼 연습용 MR, 드럼 MR 만들기, 드럼 빼고 MR, 드럼 커버 반주, 드럼리스 MR(drumless track), 드럼 트랙 분리.
// 실제 제품 흐름만 쓴다(2026-12-08 코드 기준): MR 작업이 보컬·드럼·베이스·그 밖 4트랙을 함께 만들고,
// 결과 화면 "트랙별로 듣기" 믹서에서 트랙마다 S(솔로)·M(음소거)·볼륨, 받기는 트랙별 MP3뿐이다.
// 드럼만 뺀 한 파일로 받는 버튼은 없다 → 있는 척하지 않고 "트랙별로 받아 편집 프로그램에서 합치기"로 쓴다.
// 확인 안 된 숫자·후기·경쟁사 이름은 넣지 않는다.
import type { Lang } from "@/lib/i18n";
import { faqJsonLd, type LandingContent } from "@/lib/landing-page";

export const DRUM_MR_PATH = "/drum-mr";
/** 시작 버튼: 업로드 화면을 "악기 분리(Stem)" 제목으로 연다. */
export const DRUM_MR_START = "/app?tool=stem";

export type DrumMrContent = LandingContent & {
  tipsTitle: string;
  tips: string[];
  limitsTitle: string;
  limits: string[];
};

const KO: DrumMrContent = {
  title: "드럼 연습용 MR 만들기 — 드럼 빼고 듣는 드럼리스 MR · 드럼 트랙 분리",
  description:
    "가진 노래 파일을 올리면 보컬·드럼·베이스·피아노·현악·그 밖 악기 6트랙으로 나눕니다. 드럼만 끄고 들으며 드럼 커버를 연습하거나, 트랙별 MP3로 받으세요. 지금 Beta는 로그인 없이 무료입니다.",
  eyebrow: "DRUMLESS · 드럼 연습 · 드럼 커버",
  h1: "드럼 연습용 MR 만들기 — 노래에서 드럼만 빼고 듣기",
  lead: "드럼 커버나 입시 곡 연습에 드럼 없는 반주가 필요하다면, 노래 파일 하나를 올려 보컬·드럼·베이스·피아노·현악·그 밖 악기로 나누고 드럼 트랙만 꺼 보세요. 원곡 드럼 파트만 따로 들으며 카피할 수도 있어요.",
  cta: "곡 올리고 드럼 트랙 분리하기",
  ctaNote: "지금은 Beta — 로그인 없이 무료",
  stepsTitle: "3단계면 끝나요",
  steps: [
    {
      title: "곡 올리기",
      text: "가지고 있는 노래 파일(MP3, WAV, FLAC, M4A, 50MB까지)을 고르고 'MR 만들기 시작'을 누릅니다. 휴대폰에서도 됩니다.",
    },
    {
      title: "6트랙으로 나누기",
      text: "AI가 곡을 보컬·드럼·베이스·피아노·현악·그 밖 악기 6트랙으로 나누고, 보컬을 지운 MR도 함께 만듭니다. 곡 길이에 따라 몇 분 걸려요.",
    },
    {
      title: "드럼 끄고 연습하기",
      text: "결과 화면 '트랙별로 듣기'에서 드럼 줄의 M(음소거)을 누르면 드럼 빼고 나머지가 그대로 나옵니다. 파일이 필요하면 트랙별 MP3로 받으세요.",
    },
  ],
  whyTitle: "왜 여기서 하나요",
  why: [
    {
      title: "드럼만 빼고 나머지는 그대로",
      text: "보컬·베이스·피아노·현악·그 밖 악기는 살려 두고 드럼만 끕니다. 원곡을 들으며 치는 느낌 그대로 드럼 커버를 연습할 수 있어요.",
    },
    {
      title: "드럼 트랙 분리로 카피",
      text: "드럼 줄의 S(솔로)를 누르면 드럼만 들립니다. 잘 안 들리던 하이햇·필인을 따라 칠 때 좋아요. 드럼 MP3도 따로 받을 수 있어요.",
    },
    {
      title: "보컬 없는 드럼 MR도",
      text: "보컬과 드럼을 함께 끄면 베이스·피아노·현악·그 밖 악기만 남는 반주가 됩니다. 드럼 MR 만들기를 따로 할 필요가 없어요.",
    },
    {
      title: "무료 Beta, 로그인 없음",
      text: "가입 없이 바로 써 볼 수 있습니다. 합창·오케스트라가 들어간 곡도 보컬을 지우며 비는 반주를 원곡에서 채운 뒤 나눠요.",
    },
  ],
  tipsTitle: "드럼만 뺀 파일 하나가 필요할 때",
  tips: [
    "드럼만 뺀 믹스를 한 번에 받는 버튼은 아직 없습니다. 지금은 결과 화면에서 드럼을 끄고 바로 들으며 연습하는 방법이 가장 간단해요.",
    "파일로 가지고 다니려면 보컬·베이스·피아노·현악·그 밖 악기 MP3를 트랙별로 받아, 쓰는 편집 프로그램(DAW·멀티트랙 앱)에 나머지 트랙을 0초부터 나란히 놓고 하나로 내보내세요. 모든 트랙은 원곡과 길이가 같아 시작점만 맞추면 됩니다.",
    "보컬 없는 드럼리스 반주가 필요하면 베이스·피아노·현악·그 밖 악기 두 트랙만 합치면 됩니다.",
  ],
  limitsTitle: "드럼 분리의 솔직한 한계",
  limits: [
    "라이브 녹음, 오래된 녹음, 음질이 낮은 파일은 분리 품질이 떨어질 수 있어요. 가능하면 스튜디오 음원을 쓰세요.",
    "드럼 소리가 다른 트랙에 조금 남거나, 드럼 트랙에 다른 악기 소리가 섞일 수 있습니다.",
    "빠르기 조절과 구간 반복은 아직 없습니다.",
    "올린 음원과 결과물은 업로드한 때부터 24시간이 지나면 삭제됩니다.",
  ],
  faqTitle: "자주 묻는 질문",
  faq: [
    {
      q: "드럼만 뺀 MR을 파일 하나로 받을 수 있나요?",
      a: "드럼만 뺀 믹스를 한 번에 받는 버튼은 아직 없습니다. 결과 화면에서 드럼을 음소거하고 바로 들으며 연습할 수 있고, 파일이 필요하면 보컬·베이스·피아노·현악·그 밖 악기 MP3를 트랙별로 받아 편집 프로그램에서 0초부터 겹쳐 내보내면 됩니다.",
    },
    {
      q: "드럼 트랙만 따로 들을 수 있나요?",
      a: "네. 결과 화면 '트랙별로 듣기'에서 드럼 줄의 S(솔로)를 누르면 드럼만 들리고, 드럼 MP3도 따로 받을 수 있습니다.",
    },
    {
      q: "보컬도 빼고 드럼 없는 반주만 들을 수 있나요?",
      a: "네. 보컬과 드럼을 함께 음소거하면 베이스·피아노·현악·그 밖 악기만 남습니다. 파일로는 베이스·피아노·현악·그 밖 악기 MP3를 받아 합치면 됩니다.",
    },
    {
      q: "라이브 영상에서 뽑은 음원도 되나요?",
      a: "올릴 수는 있지만 관객 소리·울림이 섞인 라이브 녹음은 분리 품질이 낮을 수 있습니다. 가능하면 스튜디오 음원을 권합니다. 자신이 이용할 권리를 가진 파일만 올려 주세요.",
    },
    {
      q: "드럼 연습용 MR 만들기는 무료인가요?",
      a: "지금은 Beta 기간이라 로그인 없이 무료로 쓸 수 있습니다. 유료로 바뀌게 되면 미리 알립니다.",
    },
    {
      q: "휴대폰으로 드럼을 끄고 들을 수 있나요?",
      a: "네. 휴대폰 브라우저에서 파일을 올리고, 결과 화면에서 드럼을 끄고 듣거나 트랙별 MP3를 받을 수 있습니다.",
    },
    {
      q: "나눈 드럼·악기 트랙은 얼마나 보관되나요?",
      a: "올린 음원과 결과물은 업로드한 때부터 24시간이 지나면 삭제됩니다. 필요한 트랙은 그 안에 내려받아 주세요.",
    },
  ],
  rights:
    "자신이 이용할 권리를 가진 음원만 올려 주세요. 결과물은 개인 연습에 쓰고, 파일을 인터넷에 올리거나 나눠 주지 마세요. 공개·배포·공연에 필요한 권리 확인은 이용자의 몫입니다.",
  rightsLink: "이용약관",
  bottomTitle: "드럼 연습용 MR, 지금 만들어 보세요",
};

const EN: DrumMrContent = {
  title: "Drumless Track Maker — Remove Drums From a Song for Drum Practice (Free Beta)",
  description:
    "Upload a song you own and get six tracks: vocals, drums, bass, piano, strings and other instruments. Mute the drums to play along, or download each track as an MP3. Free during Beta, no sign-in.",
  eyebrow: "DRUMLESS · DRUM PRACTICE · DRUM COVERS",
  h1: "Make a drumless practice track — take the drums out of a song",
  lead: "Need a backing track without drums for a drum cover or an audition piece? Upload one song file, split it into vocals, drums, bass, piano, strings and other instruments, and mute the drums. You can also solo the original drum part to learn it.",
  cta: "Upload a song and split the drums",
  ctaNote: "Free during Beta, no sign-in",
  stepsTitle: "Three steps",
  steps: [
    {
      title: "Upload a song",
      text: "Pick a song file you have (MP3, WAV, FLAC, M4A, up to 50MB) and press Start. Works on a phone too.",
    },
    {
      title: "Split into 6 tracks",
      text: "AI splits the song into vocals, drums, bass, piano, strings and other instruments, and makes a vocal-free instrumental too. It takes a few minutes depending on the song length.",
    },
    {
      title: "Mute the drums and practise",
      text: "On the result page, under 'Listen by track', press M (mute) on the drums row and everything else keeps playing. Need files? Download each track as an MP3.",
    },
  ],
  whyTitle: "Why use it",
  why: [
    {
      title: "Only the drums go",
      text: "Vocals, bass, piano, strings and other instruments stay; only the drums are muted. Practise your drum cover as if playing along with the record.",
    },
    {
      title: "Solo the drums to learn the part",
      text: "Press S (solo) on the drums row to hear only the drums, handy for hi-hat patterns and fills. The drum MP3 can be downloaded too.",
    },
    {
      title: "No vocals either, if you like",
      text: "Mute vocals and drums together and only bass, piano, strings and other instruments remain.",
    },
    {
      title: "Free Beta, no sign-in",
      text: "Try it right away. Songs with choirs or orchestras are split after the accompaniment lost with the vocals is filled back in from the original mix.",
    },
  ],
  tipsTitle: "When you need one drumless file",
  tips: [
    "There is no button yet to download a drumless mix in one go. Right now the simplest way is to mute the drums on the result page and play along.",
    "To keep a file, download the vocals, bass, piano, strings and other MP3s and line the tracks up from 0:00 in your editor (a DAW or multitrack app), then export one file. All tracks are the same length as the original, so only the start point needs to match.",
    "For a drumless track without vocals, combine just the bass and other tracks.",
  ],
  limitsTitle: "Honest limits of drum separation",
  limits: [
    "Live recordings, old recordings and low-quality files may separate less cleanly. Use a studio version if you can.",
    "A little drum sound may remain in other tracks, or other instruments may leak into the drum track.",
    "There is no tempo control or loop yet.",
    "Uploaded songs and results are deleted 24 hours after upload.",
  ],
  faqTitle: "FAQ",
  faq: [
    {
      q: "Can I download the song without drums as one file?",
      a: "There is no button yet to download a drumless mix in one go. You can mute the drums on the result page and play along, or download the vocals, bass, piano, strings and other MP3s and line them up from 0:00 in an editor to export one file.",
    },
    {
      q: "Can I hear just the drum track?",
      a: "Yes. Under 'Listen by track' on the result page, press S (solo) on the drums row, and you can download the drum MP3 too.",
    },
    {
      q: "Can I remove the vocals as well as the drums?",
      a: "Yes. Mute vocals and drums together and only bass, piano, strings and other instruments remain. As a file, download the bass, piano, strings and other MP3s and combine them.",
    },
    {
      q: "Does it work with audio from a live video?",
      a: "You can upload it, but live recordings with crowd noise and room sound may separate less cleanly. A studio version is recommended. Only upload files you have the right to use.",
    },
    { q: "Is making a drumless track free?", a: "During Beta it is free and needs no sign-in. If it becomes paid, we will announce it in advance." },
    {
      q: "Can I mute the drums on my phone?",
      a: "Yes. Upload from your phone's browser, then mute the drums on the result page or download each track as an MP3.",
    },
    {
      q: "How long are the separated tracks kept?",
      a: "Uploaded songs and results are deleted 24 hours after upload. Download the tracks you need within that time.",
    },
  ],
  rights:
    "Only upload audio you have the right to use. Use the results for personal practice, and do not post or share the files. Clearing rights for public use, distribution or performance is your responsibility.",
  rightsLink: "Terms of Service",
  bottomTitle: "Make your drum practice track now",
};

export function drumMrContent(lang: Lang): DrumMrContent {
  return lang === "en" ? EN : KO;
}

/** FAQPage 구조화 데이터. 화면의 FAQ와 같은 데이터에서 만든다. */
export function drumMrFaqJsonLd(lang: Lang) {
  return faqJsonLd(drumMrContent(lang).faq, lang);
}
