// 검색용 페이지 "MR 키 조절 / 축가 MR 키 낮추기"(대표 승인 2026-12-08).
// 노린 검색어: MR 키 조절, MR 키 낮추기, 축가 MR 키, 노래 키 변경 MR, 반주 키 바꾸기.
// 확인 안 된 숫자·후기·경쟁사 이름은 넣지 않는다. 키 범위는 key-change.ts(KEY_MIN..KEY_MAX)와 같게.
import type { Lang } from "@/lib/i18n";

export const MR_KEY_PATH = "/mr-key";

export type Faq = { q: string; a: string };
export type MrKeyContent = {
  title: string;
  description: string;
  eyebrow: string;
  h1: string;
  lead: string;
  cta: string;
  ctaNote: string;
  stepsTitle: string;
  steps: { title: string; text: string }[];
  whyTitle: string;
  why: { title: string; text: string }[];
  howMuchTitle: string;
  howMuch: string[];
  genderTitle: string;
  gender: string[];
  faqTitle: string;
  faq: Faq[];
  rights: string;
  rightsLink: string;
  bottomTitle: string;
};

const KO: MrKeyContent = {
  title: "MR 키 조절 · 축가 MR 키 낮추기 — 노래 키 변경 무료(Beta)",
  description:
    "가진 노래 음원으로 보컬을 지운 MR을 만들고, 키를 반음 단위로 낮추거나 올리세요(−6~+6, 빠르기 그대로). 축가·찬양·합창 반주도 합창 구간까지 꽉 차게. 지금 Beta는 로그인 없이 무료입니다.",
  eyebrow: "MR KEY CHANGE · 축가 · 찬양 · 합창",
  h1: "MR 키 조절 — 원하는 키로 낮추고 올리기 (축가·찬양·합창)",
  lead: "원곡 키가 너무 높거나 낮아서 못 부르겠다면, 노래 파일 하나로 보컬을 지운 MR을 만들고 내 목소리에 맞는 키로 바꿔 받으세요. 빠르기는 그대로 둡니다.",
  cta: "MR 만들고 키 바꾸기",
  ctaNote: "지금은 Beta — 로그인 없이 무료",
  stepsTitle: "3단계면 끝나요",
  steps: [
    { title: "곡 올리기", text: "가지고 있는 노래 파일(MP3, WAV, FLAC, M4A)을 올립니다. 휴대폰에서도 됩니다." },
    { title: "MR 만들기", text: "AI가 보컬을 지우고, 함께 비어 버린 반주를 원곡에서 되살린 MR을 만듭니다. 곡 길이에 따라 몇 분 걸려요." },
    { title: "키 고르고 받기", text: "결과 화면의 '키 바꾸기'에서 −6~+6 반음 중 하나를 고르고, 미리 들어 본 뒤 MP3로 받습니다." },
  ],
  whyTitle: "왜 여기서 하나요",
  why: [
    { title: "보컬 제거와 키 조절을 한 번에", text: "MR이 없는 곡도 원곡 파일만 있으면 됩니다. MR을 따로 구해서 다른 프로그램으로 키를 바꿀 필요가 없어요." },
    { title: "템포는 그대로", text: "높낮이만 바꾸고 빠르기는 원곡과 같게 둡니다. 연습한 박자 그대로 부를 수 있어요." },
    { title: "합창 구간도 꽉 찬 반주", text: "보컬을 지울 때 합창·코러스와 함께 사라지기 쉬운 반주를 원곡 믹스에서 다시 채웁니다. 축가·성가대·찬양팀 곡에 특히 도움이 됩니다." },
    { title: "무료 Beta, 로그인 없음", text: "가입 없이 바로 써 볼 수 있습니다. 같은 키는 한 번 만들면 다시 기다리지 않고 받아요." },
  ],
  howMuchTitle: "몇 키까지 바꿔도 자연스러울까요",
  howMuch: [
    "보통 ±2~3반음 안쪽은 원곡 느낌이 거의 그대로 남습니다.",
    "그보다 크게 바꿀수록 악기 음색이 조금씩 달라질 수 있어요(내리면 둔하게, 올리면 가볍게). 곡과 악기 구성에 따라 다르니, 받기 전에 미리 들어 보세요.",
    "확실하지 않다면 1반음씩 바꿔 가며 몇 개를 만들어 직접 불러 보는 것이 가장 정확합니다.",
  ],
  genderTitle: "남자가 여자 노래를(또는 반대로) 부를 때",
  gender: [
    "남녀 키 차이는 곡과 부르는 사람마다 달라서 '몇 키'라고 정할 수는 없습니다. 원곡보다 한 옥타브(12반음) 아래나 위에서 부르면 키를 안 바꿔도 맞는 경우도 많아요.",
    "가장 높은 소절을 편하게 낼 수 있는지로 고르세요. 그 소절이 버거우면 내리고, 낮은 소절이 안 들리면 올립니다.",
    "축가처럼 둘이 함께 부른다면 두 사람 모두 편한 키를 찾고, 행사 전에 그 MR로 꼭 맞춰 보세요.",
  ],
  faqTitle: "자주 묻는 질문",
  faq: [
    {
      q: "MR 키를 낮추면 노래 빠르기도 바뀌나요?",
      a: "아니요. 높낮이만 반음 단위로 바꾸고 빠르기(템포)는 원곡 그대로 둡니다.",
    },
    {
      q: "몇 키까지 바꿀 수 있나요?",
      a: "원키를 기준으로 −6반음부터 +6반음까지 1반음 단위로 고를 수 있습니다. ±2~3반음 안쪽이 가장 자연스럽고, 크게 바꿀수록 음색이 달라질 수 있어요.",
    },
    {
      q: "MR 파일이 없고 원곡(노래가 들어간 파일)만 있어도 되나요?",
      a: "네. 원곡 파일을 올리면 먼저 보컬을 지운 MR을 만들고, 그 MR의 키를 바꿉니다. 보컬 제거와 키 조절을 한 곳에서 할 수 있어요.",
    },
    {
      q: "축가 MR 키는 얼마나 낮추면 될까요?",
      a: "부르는 사람과 곡에 따라 달라서 정해진 값은 없습니다. 가장 높은 소절을 편하게 부를 수 있을 때까지 1반음씩 내려 보며 미리 듣기로 확인하는 방법을 권합니다.",
    },
    {
      q: "돈이 드나요? 로그인해야 하나요?",
      a: "지금은 Beta 기간이라 로그인 없이 무료로 쓸 수 있습니다. 유료로 바뀌게 되면 미리 알립니다.",
    },
    {
      q: "휴대폰에서도 되나요?",
      a: "네. 휴대폰 브라우저에서 파일을 올리고, 결과 화면에서 키를 골라 MP3로 받을 수 있습니다.",
    },
    {
      q: "만든 파일은 얼마나 보관되나요?",
      a: "올린 음원과 결과물은 업로드한 때부터 24시간이 지나면 삭제됩니다. 필요한 키는 그 안에 내려받아 주세요.",
    },
  ],
  rights:
    "자신이 이용할 권리를 가진 음원만 올려 주세요. 결과물은 개인 연습과 행사 준비에 쓰고, 파일을 인터넷에 올리거나 나눠 주지 마세요. 공개·배포·공연에 필요한 권리 확인은 이용자의 몫입니다.",
  rightsLink: "이용약관",
  bottomTitle: "내 키에 맞는 MR, 지금 만들어 보세요",
};

const EN: MrKeyContent = {
  title: "Change the Key of a Backing Track — Lower or Raise Any Song (Free Beta)",
  description:
    "Remove the vocals from a song you own and change the key of the instrumental in semitones (−6 to +6) without changing the tempo. Choir sections stay full. Free during Beta, no sign-in.",
  eyebrow: "KEY CHANGE · WEDDINGS · WORSHIP · CHOIR",
  h1: "Change the key of your backing track — lower or raise it to fit your voice",
  lead: "If the original key is too high or too low, upload one song file, get an instrumental with the vocals removed, and download it in the key that fits you. The tempo stays the same.",
  cta: "Make an instrumental and change the key",
  ctaNote: "Free during Beta, no sign-in",
  stepsTitle: "Three steps",
  steps: [
    { title: "Upload a song", text: "Upload a song file you have (MP3, WAV, FLAC, M4A). Works on a phone too." },
    { title: "Make the instrumental", text: "AI removes the vocals and restores the accompaniment that disappeared with them. It takes a few minutes depending on the song length." },
    { title: "Pick a key and download", text: "On the result page, choose −6 to +6 semitones under 'Change key', preview it, and download the MP3." },
  ],
  whyTitle: "Why use it",
  why: [
    { title: "Vocal removal and key change in one place", text: "No backing track? The original song is enough. No need to find an instrumental and use another app to change the key." },
    { title: "Same tempo", text: "Only the pitch changes. You can sing at the speed you practised." },
    { title: "Full accompaniment in choir sections", text: "Accompaniment that tends to vanish along with choirs and backing vocals is filled back in from the original mix." },
    { title: "Free Beta, no sign-in", text: "Try it right away. Once a key is made, you can download it again without waiting." },
  ],
  howMuchTitle: "How far can you shift it?",
  howMuch: [
    "Within about ±2–3 semitones the track usually sounds much like the original.",
    "Larger shifts can change the tone of the instruments a little (duller when lowered, lighter when raised). It depends on the song, so preview before downloading.",
    "If unsure, make a few versions one semitone apart and sing along to each.",
  ],
  genderTitle: "Singing a song written for another voice",
  gender: [
    "The right shift depends on the song and the singer, so there is no fixed number. Often singing an octave (12 semitones) lower or higher works without any key change.",
    "Choose by the highest phrase: if it strains, go down; if the low phrases disappear, go up.",
    "For a duet, find a key that suits both singers and rehearse with that track before the event.",
  ],
  faqTitle: "FAQ",
  faq: [
    { q: "Does lowering the key change the tempo?", a: "No. Only the pitch moves, in semitone steps. The tempo stays the same as the original." },
    {
      q: "How far can I change the key?",
      a: "From −6 to +6 semitones from the original key, one semitone at a time. Shifts within ±2–3 sound most natural; bigger shifts may change the tone.",
    },
    {
      q: "I only have the original song with vocals. Is that enough?",
      a: "Yes. Upload the song and we first make an instrumental with the vocals removed, then change its key.",
    },
    {
      q: "How much should I lower a wedding song?",
      a: "It depends on the singer and the song. Lower it one semitone at a time until the highest phrase feels comfortable, checking with the preview.",
    },
    { q: "Is it free? Do I need an account?", a: "During Beta it is free and needs no sign-in. If it becomes paid, we will announce it in advance." },
    { q: "Does it work on a phone?", a: "Yes. Upload from your phone's browser, pick a key on the result page and download the MP3." },
    {
      q: "How long are files kept?",
      a: "Uploaded songs and results are deleted 24 hours after upload. Download the keys you need within that time.",
    },
  ],
  rights:
    "Only upload audio you have the right to use. Use the results for personal practice and event preparation, and do not post or share the files. Clearing rights for public use, distribution or performance is your responsibility.",
  rightsLink: "Terms of Service",
  bottomTitle: "Make a backing track in your key",
};

export function mrKeyContent(lang: Lang): MrKeyContent {
  return lang === "en" ? EN : KO;
}

/** 검색 결과에 질문·답이 펼쳐질 수 있게 FAQPage 구조화 데이터. 화면의 FAQ와 같은 문구여야 한다. */
export function mrKeyFaqJsonLd(lang: Lang) {
  return {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    inLanguage: lang,
    mainEntity: mrKeyContent(lang).faq.map((f) => ({
      "@type": "Question",
      name: f.q,
      acceptedAnswer: { "@type": "Answer", text: f.a },
    })),
  };
}
