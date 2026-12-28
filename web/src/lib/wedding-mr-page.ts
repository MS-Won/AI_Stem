// 검색용 페이지 "축가 MR 구하는 법과 준비 순서"(대표 지시 2026-12-08, 유입 스프린트 제안 5의 2순위).
// 노린 검색어: 축가 MR, 축가 MR 만들기, 축가 MR 준비, 축가 MR 구하는 법. 영어는 wedding song backing track.
// 키 내용은 /mr-key와 겹치지 않게 한 단락 + 링크만 둔다. 실제 제품 흐름만 쓴다(2026-12-08 코드 기준):
// 원키 복구 MR은 WAV(곡이 길면 FLAC, 아주 길면 MP3만)·MP3 320k, 키를 바꾼 MR은 MP3, 결과는 원곡과 길이가 같고 24시간 뒤 삭제.
// 12-16 갱신: 한국어 시작 버튼은 축가 화면(/wedding/make). 축가 화면 기능(키 −6~+6·빠르기 ±10%·앞뒤 자르기·간주 빼기·페이드 인/아웃·
// 연습용 MR·한 키 낮은 예비본, 미리듣기는 저음질 모노 64kbps, 받기는 WAV 16-bit·MP3 320kbps)만 쓴다. 확인 안 된 숫자·후기·경쟁사 이름은 넣지 않는다.
import type { Lang } from "@/lib/i18n";
import type { LandingPageContent } from "@/lib/landing-page";

export const WEDDING_MR_PATH = "/wedding-mr";

const KO: LandingPageContent = {
  title: "축가 MR 구하는 법과 준비 순서 — 축가 MR 만들기부터 식장 USB·리허설까지",
  description:
    "축가 MR을 못 찾았거나 키가 안 맞나요? 원곡 음원으로 축가 MR 만들기, 키 낮추기, 앞뒤 자르기·간주 빼기·페이드, 연습용 MR, 식장에 넘길 USB 준비와 리허설까지 결혼식 축가 MR 준비 순서를 정리했습니다. 지금 Beta는 로그인 없이 무료입니다.",
  eyebrow: "WEDDING SONG · 축가 MR · 결혼식 준비",
  h1: "축가 MR 준비 — 구하는 법부터 식장에 넘기기까지",
  lead: "축가는 한 번뿐이라 반주에서 생긴 실수는 되돌릴 수 없어요. 공식 MR을 먼저 찾고, 없으면 원곡으로 만들고, 내 키와 길이에 맞춘 뒤 식장 담당자에게 넘기기까지 순서대로 정리했습니다.",
  cta: "원곡으로 축가 MR 만들기",
  ctaNote: "지금은 Beta — 로그인 없이 무료",
  stepsTitle: "축가 MR 준비 3단계",
  steps: [
    {
      title: "MR 구하기 — 공식 MR 먼저",
      text: "음원 사이트에 같은 곡의 Inst.(반주) 버전이 있는지, 반주 음원을 파는 곳이 있는지 먼저 찾아보세요. 없거나 원곡 느낌과 다르면 가진 원곡 파일(MP3, WAV, FLAC, M4A, 50MB까지)을 올려 보컬을 지운 MR을 만듭니다.",
    },
    {
      title: "키 맞추고 그 MR로 연습",
      text: "조정 화면에서 MR을 들으며 키를 반음씩 바꿔 미리 들어 보고, 앞뒤 자르기·간주 빼기·페이드 인/아웃으로 길이를 맞춥니다. 정한 키의 완성본 하나로만 연습해야 본식에서 헷갈리지 않아요. 연습용 MR(원곡 보컬을 작게 남긴 것)도 함께 받습니다.",
    },
    {
      title: "식장에 넘기고 리허설",
      text: "받은 파일을 USB와 휴대폰에 함께 담아 식장 음향 담당에게 미리 전하고, 리허설에서 식장 스피커로 한 번 재생해 봅니다.",
    },
  ],
  whyTitle: "축가 MR을 여기서 만들면",
  why: [
    {
      title: "원곡 파일만 있으면 돼요",
      text: "노래방 버전이나 공식 MR이 없는 곡도 원곡 음원으로 MR을 만들 수 있습니다.",
    },
    {
      title: "코러스·합창이 들어간 축가도",
      text: "보컬을 지울 때 코러스·합창과 함께 사라지기 쉬운 반주를 원곡 믹스에서 다시 채워, 후렴이 텅 비지 않게 합니다.",
    },
    {
      title: "식장용 MR 세트",
      text: "본식용 MR(WAV 16-bit·MP3 320kbps), 연습용 MR, 당일 컨디션에 대비한 한 키 낮은 MR을 한 번에 받습니다. 식장 스피커에 맞춰 음량도 맞춰 드려요.",
    },
    {
      title: "들어 보고 고르기, 무료 Beta",
      text: "가입 없이 바로 써 볼 수 있어요. 조정 화면은 미리듣기용 저음질로 들려 드리고, 받는 파일은 고음질입니다.",
    },
  ],
  notes: [
    {
      title: "키가 안 맞을 때",
      items: [
        "조정 화면에서 원키 기준 −6~+6반음을 고를 수 있고, 빠르기도 음정은 그대로 둔 채 ±10% 바꿀 수 있습니다. 본식은 리허설과 컨디션이 다를 수 있으니 가장 높은 소절이 편한 키로 고르세요. 몇 키를 바꿀지 고르는 법과 남녀 키 차이는 MR 키 조절 페이지에 따로 정리했습니다.",
      ],
      link: { href: "/mr-key", label: "MR 키 조절 자세히 보기 →" },
    },
    {
      title: "식장에 넘길 파일 준비",
      items: [
        "파일 이름을 '축가_곡명_키'처럼 알아보기 쉽게 바꾸고, USB에는 축가 MR만 넣어 다른 파일과 헷갈리지 않게 합니다.",
        "USB가 안 읽히는 경우에 대비해 같은 파일을 휴대폰에도 받아 두세요.",
        "식장 음향 담당에게 어떤 형식(MP3·WAV)을 어떻게 틀지 미리 물어보세요. 장비에 따라 읽는 형식이 다를 수 있어요.",
        "전주가 길면 조정 화면에서 앞을 자르거나 페이드 인을 넣을 수 있어요. 그래도 어디서 노래가 시작되는지 식장 담당자에게 미리 알려 두세요.",
        "받은 파일은 보관 기간이 지나면 지워지니, 받는 즉시 USB와 휴대폰에 옮겨 두세요.",
      ],
    },
    {
      title: "리허설에서 확인할 것",
      items: [
        "식장 스피커로 들었을 때 MR과 마이크 소리의 크기가 맞는지.",
        "전주가 끝나고 첫 소절에 들어가는 신호를 음향 담당과 맞췄는지.",
        "노래가 끝난 뒤 MR을 어디서 멈출지(끝까지 틀지, 중간에 줄일지).",
        "둘이 부른다면 마이크가 두 개 준비돼 있는지.",
      ],
    },
    {
      title: "축가 MR의 솔직한 한계",
      items: [
        "라이브 녹음이나 음질이 낮은 파일은 결과가 떨어질 수 있어요. 가능하면 스튜디오 음원을 쓰세요.",
        "보컬이 아주 작게 남는 곳이 있을 수 있어, 결과 화면에 '보컬이 남았을 수 있는 곳'을 표시합니다. 받기 전에 그 부분을 꼭 들어 보세요.",
        "곡 구성을 바꾸는 편집(후렴 반복, 두 곡 잇기 등)은 화면에서 직접 할 수 없고, Pro 요청으로 받습니다.",
      ],
    },
  ],
  related: ["/mr-key", "/guides/backing-track-from-existing-song", "/guides/instrumental-version-copyright"],
  faqTitle: "축가 MR 자주 묻는 질문",
  faq: [
    {
      q: "축가 MR은 어디서 구하나요?",
      a: "음원 사이트에 같은 곡의 Inst.(반주) 버전이 있는지, 반주 음원을 파는 곳이 있는지 먼저 찾아보세요. 둘 다 없거나 원곡과 느낌이 다르면, 가진 원곡 파일로 보컬을 지운 MR을 직접 만들 수 있습니다.",
    },
    {
      q: "원곡 파일만 있어도 축가 MR을 만들 수 있나요?",
      a: "네. 노래가 들어간 원곡 파일(MP3, WAV, FLAC, M4A, 50MB까지)을 올리면 AI가 보컬을 지우고, 함께 비어 버린 반주를 원곡에서 되살린 MR을 만듭니다. 곡 길이에 따라 몇 분 걸려요.",
    },
    {
      q: "축가 MR 키도 여기서 바꿀 수 있나요?",
      a: "네. 조정 화면에서 원키 기준 −6~+6반음을 고르고 미리 들어 본 뒤 완성본으로 받습니다. 빠르기도 ±10% 바꿀 수 있어요. 키 고르는 법은 MR 키 조절 페이지에 정리했습니다.",
    },
    {
      q: "식장에는 어떤 파일로 가져가야 하나요?",
      a: "식장 장비에 따라 다르니 식장 담당자에게 미리 물어보세요. 본식용 MR은 WAV(16-bit 44.1kHz)와 MP3(320kbps) 두 가지로 받습니다. USB와 휴대폰에 같은 파일을 두 벌 준비하면 안심이에요.",
    },
    {
      q: "코러스가 많은 곡이라 MR 후렴이 텅 비어 들려요.",
      a: "보컬을 지우면 코러스·합창과 함께 그 뒤의 반주까지 빠지기 쉽습니다. Ladida Lab은 그 구간의 반주를 원곡 믹스에서 다시 채운 MR을 만들고, 결과 화면에서 일반 분리와 비교해 들을 수 있어요.",
    },
    {
      q: "결혼식에서 재생해도 저작권 문제는 없나요?",
      a: "행사에서 음악을 재생하는 것이 허용되는지는 상황마다 달라 저희가 판단해 드릴 수 없습니다. 식장 측에 확인해 주세요. 만든 MR 파일을 인터넷에 올리거나 다른 사람에게 나눠 주지는 마세요. 법률 자문이 아닙니다.",
    },
    {
      q: "결혼식 날까지 파일을 보관해 주나요?",
      a: "아니요. 올린 음원과 결과물은 보관 기간이 지나면 삭제됩니다. 받은 파일을 USB와 휴대폰에 옮겨 두세요. 지워졌다면 원곡을 다시 올리면 됩니다.",
    },
  ],
  rights:
    "자신이 이용할 권리를 가진 음원만 올려 주세요. 결과물은 축가 연습과 행사 준비에 쓰고, 파일을 인터넷에 올리거나 나눠 주지 마세요. 공개·배포·공연에 필요한 권리 확인은 이용자의 몫입니다.",
  rightsLink: "저작권 안내",
  rightsHref: "/copyright",
  bottomTitle: "축가 MR, 지금 원곡으로 만들어 보세요",
};

const EN: LandingPageContent = {
  title: "Wedding Song Backing Track — How to Find or Make One and Get It Ready for the Ceremony",
  description:
    "Singing at a wedding and can't find a backing track? Look for an official instrumental first, make one from the original song if there is none, set the key, prepare a USB stick and check it at the rehearsal. Free during Beta, no sign-in.",
  eyebrow: "WEDDING SONG · BACKING TRACK · CEREMONY",
  h1: "Wedding song backing track — from finding one to handing it to the venue",
  lead: "You only get one go at a wedding song, so the backing track has to be right. Here is the order to follow: look for an official instrumental, make one from the original if needed, fit the key to your voice, and hand it to the venue's sound person.",
  cta: "Make a wedding backing track from the original",
  ctaNote: "Free during Beta, no sign-in",
  stepsTitle: "Get your backing track ready in three steps",
  steps: [
    {
      title: "Find one — official first",
      text: "Check whether a music service has an instrumental version of the song, or whether a backing track is sold. If not, upload the original song file you have (MP3, WAV, FLAC, M4A, up to 50MB) and make an instrumental with the vocals removed.",
    },
    {
      title: "Set the key and practise with that track",
      text: "Listen on the result page. If it sits too high, lower it a semitone at a time under 'Change key' and preview. Practise with one final track only, so nothing surprises you on the day.",
    },
    {
      title: "Hand it over and rehearse",
      text: "Put the file on a USB stick and on your phone, give it to the venue's sound person ahead of time, and play it once through the venue speakers at the rehearsal.",
    },
  ],
  whyTitle: "Making it here",
  why: [
    {
      title: "The original song is enough",
      text: "Songs with no karaoke or official instrumental version can still get a backing track from the original recording.",
    },
    {
      title: "Songs with backing vocals or a choir",
      text: "Accompaniment that tends to vanish along with backing vocals and choirs is filled back in from the original mix, so the chorus doesn't fall flat.",
    },
    {
      title: "Files a venue can play",
      text: "The original-key track comes as WAV (FLAC for long songs) and MP3 320k; a key-changed track comes as MP3.",
    },
    {
      title: "Free Beta, no sign-in",
      text: "Try it right away, and make a few keys to compare if you like.",
    },
  ],
  notes: [
    {
      title: "If the key doesn't fit",
      items: [
        "On the result page, 'Change key' shifts the track −6 to +6 semitones from the original without changing the tempo. On the day you may not sing quite as you did at rehearsal, so pick a key where the highest phrase feels easy. How far to shift, and singing a song written for another voice, are covered on the key change page.",
      ],
      link: { href: "/mr-key", label: "More on changing the key →" },
    },
    {
      title: "Preparing the file for the venue",
      items: [
        "Rename the file so it is easy to spot (for example 'wedding-song-title-key') and keep only this track on the USB stick.",
        "Keep the same file on your phone in case the USB stick won't read.",
        "Ask the venue's sound person which format (MP3 or WAV) they play and how. Equipment differs.",
        "The track is exactly as long as the original, so any silence or intro before the singing is kept. Tell the sound person where the vocal starts.",
        "Uploads and results are deleted after 24 hours, so copy the files to your USB stick and phone straight away.",
      ],
    },
    {
      title: "What to check at the rehearsal",
      items: [
        "Whether the track and the microphone are balanced through the venue speakers.",
        "The cue for your first line after the intro, agreed with the sound person.",
        "Where the track should stop after you finish singing.",
        "If it is a duet, that two microphones are ready.",
      ],
    },
    {
      title: "Honest limits for wedding tracks",
      items: [
        "Live or low-quality recordings may give a weaker result. Use a studio version if you can.",
        "A little vocal may remain in places, so the result page marks them as 'Possible leftover vocals'. Listen to them before downloading.",
        "There is no trimming, fade-out or tempo control yet.",
      ],
    },
  ],
  related: ["/mr-key", "/guides/backing-track-from-existing-song", "/guides/instrumental-version-copyright"],
  faqTitle: "Wedding backing track FAQ",
  faq: [
    {
      q: "Where can I get a backing track for a wedding song?",
      a: "First check whether a music service has an instrumental version, or whether a backing track is sold. If neither exists or it doesn't sound like the original, you can make one from the original song file.",
    },
    {
      q: "Can I make a wedding backing track from the original song alone?",
      a: "Yes. Upload the song with vocals (MP3, WAV, FLAC, M4A, up to 50MB) and AI removes the vocals and restores the accompaniment that went missing with them. It takes a few minutes depending on the length.",
    },
    {
      q: "Can I change the key of the wedding track here too?",
      a: "Yes. Under 'Change key' on the result page, choose −6 to +6 semitones, preview, and download the MP3. The tempo stays the same. The key change page explains how to choose.",
    },
    {
      q: "What file should I bring to the venue?",
      a: "It depends on the venue's equipment, so ask the sound person. The original-key track comes as WAV (FLAC for long songs) and MP3 320k, and key-changed tracks as MP3. Bring the file on both a USB stick and your phone.",
    },
    {
      q: "The chorus of my backing track sounds empty. Why?",
      a: "Removing vocals often takes the accompaniment behind backing vocals or a choir with it. Ladida Lab fills that accompaniment back in from the original mix, and you can compare it with a plain separation on the result page.",
    },
    {
      q: "Is it fine to play it at the wedding?",
      a: "Whether playing music at an event is allowed depends on the situation, and we can't decide that for you. Check with the venue. Don't post the backing track online or share it. This is not legal advice.",
    },
    {
      q: "Will you keep the file until the wedding day?",
      a: "No. Uploads and results are deleted 24 hours after upload. Copy the file to a USB stick and your phone. If it is gone, just upload the song again.",
    },
  ],
  rights:
    "Only upload audio you have the right to use. Use the results to practise and prepare for the event, and do not post or share the files. Clearing rights for public use, distribution or performance is your responsibility.",
  rightsLink: "Copyright",
  rightsHref: "/copyright",
  bottomTitle: "Make your wedding song backing track now",
};

export function weddingMrContent(lang: Lang): LandingPageContent {
  return lang === "en" ? EN : KO;
}
