// 검색용 페이지 "성가 MR이 없을 때"(대표 지시 2026-12-08, 유입 스프린트 제안 5의 5순위).
// 노린 검색어: 성가 MR, 가톨릭 성가 MR, 복음성가 MR, 성가 반주. 영어는 hymn backing track / Catholic hymn accompaniment.
// 기존 가이드(찬양 MR=개신교 찬양팀, 합창 MR=합창단)와 겹치지 않게 성당·성가 쪽에 맞추고, 합창 구간은 한 단락 + 링크.
// 실제 제품만: 파일을 올려야 한다(유튜브 주소로 만들지 않음, 대표 확정). 파트(소프라노·알토 등)별로 나누지 않는다. 악보 없음.
// 공식 반주 음반이 '있다'고 단정하지 않는다(확인 못 함) → "있는지 물어보세요"로 쓴다.
import type { Lang } from "@/lib/i18n";
import type { LandingPageContent } from "@/lib/landing-page";

export const HYMN_MR_PATH = "/hymn-mr";

const KO: LandingPageContent = {
  title: "성가 MR이 없을 때 — 가톨릭 성가·복음성가 연습용 반주 만들기",
  description:
    "가톨릭 성가 MR, 복음성가 MR을 못 찾았나요? 공식 반주 음원과 본당 반주자를 먼저 확인하고, 그래도 없으면 가진 성가 음원으로 보컬을 지운 연습용 MR을 만드세요. 공개 영상을 쓸 때의 권리 주의점도 정리했습니다.",
  eyebrow: "HYMN · 가톨릭 성가 · 복음성가 · 성가대",
  h1: "성가 MR이 없을 때 — 가톨릭 성가·복음성가 연습용 반주",
  lead: "성가대 연습이나 혼자 성가를 익힐 때 반주가 있으면 훨씬 수월하죠. 공식 반주를 먼저 찾고, 없을 때 가진 성가 음원으로 연습용 MR을 만드는 순서와, 성당·교회 영상을 쓸 때 조심할 점을 정리했습니다.",
  cta: "성가 음원으로 연습용 MR 만들기",
  ctaNote: "지금은 Beta — 로그인 없이 무료",
  stepsTitle: "성가 반주 구하는 순서",
  steps: [
    {
      title: "공식 반주부터 확인",
      text: "그 성가의 반주 음원이나 음반이 나와 있는지 본당 반주자·성가대 지휘자나 교구 성음악 담당, 가톨릭 서점에 먼저 물어보세요. 반주자가 직접 녹음해 줄 수 있다면 그게 가장 좋습니다.",
    },
    {
      title: "없으면 성가 음원으로 MR 만들기",
      text: "가지고 있는 성가 음원 파일(MP3, WAV, FLAC, M4A, 50MB까지)을 올리면 AI가 노래를 지우고 반주만 남긴 연습용 MR을 만듭니다.",
    },
    {
      title: "키 맞추고 연습",
      text: "결과 화면에서 들어 보고, 성가대나 회중이 부르기 높으면 '키 바꾸기'에서 반음씩 낮춰 MP3로 받습니다.",
    },
  ],
  whyTitle: "성가 연습에 쓰기 좋은 점",
  why: [
    {
      title: "합창으로 부른 성가도",
      text: "합창 음원에서 노래를 지우면 반주까지 함께 비기 쉬운데, Ladida Lab은 그 구간의 반주를 원곡 믹스에서 다시 채웁니다.",
    },
    {
      title: "부르기 편한 키로",
      text: "원키 기준 −6~+6반음, 빠르기는 그대로 바꿀 수 있어 성가대·회중 음역에 맞출 수 있습니다.",
    },
    {
      title: "목소리 트랙도 따로",
      text: "노래만 남은 보컬 트랙도 받을 수 있어, 반주 없이 선율만 다시 들으며 익힐 때 쓸 수 있습니다.",
    },
    {
      title: "무료 Beta, 로그인 없음",
      text: "가입 없이 바로 써 볼 수 있어요. 휴대폰에서도 됩니다.",
    },
  ],
  notes: [
    {
      title: "성당·교회 공개 영상을 쓸 때 주의",
      items: [
        "유튜브 등에 올라온 미사·예배 영상이나 성가대 영상의 음원은 올린 본당·성가대·제작사에 권리가 있을 수 있습니다. 직접 녹음했거나 이용할 권리를 가진 파일만 올려 주세요.",
        "유튜브 주소를 넣어 바로 MR을 만드는 기능은 없습니다. 파일을 직접 올려야 해요. 영상 사이트에서 소리를 내려받는 것 자체가 그 사이트 약관에 어긋날 수 있습니다.",
        "만든 MR을 미사·예배 중에 틀거나 영상으로 올리는 것은 연습과 다릅니다. 본당·교회의 방침과 이용 허락을 먼저 확인하세요.",
      ],
    },
    {
      title: "합창 성가 MR이 텅 비어 들린다면",
      items: [
        "합창이 나오는 구간에서 반주가 비는 이유와 꽉 차게 만드는 방법은 합창 MR 가이드에 자세히 적었습니다.",
      ],
      link: { href: "/guides/choir-backing-track-from-recording", label: "합창 MR 만드는 법 보기 →" },
    },
    {
      title: "성가 MR의 솔직한 한계",
      items: [
        "소프라노·알토·테너·베이스 같은 파트별로는 나누지 않습니다. 노래는 한 트랙(보컬)으로 묶여요.",
        "울림이 큰 성당에서 녹음한 음원이나 라이브 녹음은 분리 품질이 떨어질 수 있습니다.",
        "악보는 만들지 않습니다. 올린 음원과 결과물은 24시간 뒤 삭제됩니다.",
      ],
    },
  ],
  related: ["/guides/choir-backing-track-from-recording", "/guides/worship-backing-tracks", "/mr-key", "/guides/instrumental-version-copyright"],
  faqTitle: "성가 MR 자주 묻는 질문",
  faq: [
    {
      q: "가톨릭 성가 MR은 어디서 구하나요?",
      a: "그 성가의 반주 음원이나 음반이 있는지 본당 반주자·성가대 지휘자, 교구 성음악 담당, 가톨릭 서점에 먼저 물어보세요. 구할 수 없을 때 가진 성가 음원으로 연습용 MR을 만들 수 있습니다.",
    },
    {
      q: "복음성가 MR도 만들 수 있나요?",
      a: "네. 장르와 관계없이 노래가 들어간 음원 파일이면 보컬을 지워 MR을 만들 수 있습니다. 공식 MR이 있다면 그것을 먼저 쓰세요.",
    },
    {
      q: "성당에서 직접 녹음한 성가대 음원으로도 되나요?",
      a: "올릴 수 있습니다. 다만 울림이 크거나 휴대폰으로 녹음한 라이브 음원은 노래가 조금 남거나 반주가 흐려질 수 있어요. 가능하면 깨끗한 음원을 쓰세요.",
    },
    {
      q: "소프라노·알토처럼 파트별로 나눠 주나요?",
      a: "아니요. 노래는 보컬 한 트랙으로 묶여 나옵니다. 파트별 연습 음원이 필요하면 지휘자나 반주자에게 파트 녹음을 부탁하는 방법이 가장 확실해요.",
    },
    {
      q: "유튜브 성가 영상 주소로 MR을 만들 수 있나요?",
      a: "아니요. 주소로 만드는 기능은 없고, 이용할 권리를 가진 음원 파일을 직접 올려야 합니다. 공개 영상의 음원은 올린 곳에 권리가 있을 수 있어요.",
    },
    {
      q: "만든 성가 MR을 미사 중에 재생해도 되나요?",
      a: "연습용으로 만든 MR을 전례나 예배 중에 재생하는 것은 본당·교회의 방침과 권리 확인이 필요해, 저희가 판단해 드릴 수 없습니다. 담당 신부님이나 성음악 담당과 먼저 상의하세요.",
    },
    {
      q: "회중이 부르기 편하게 성가 키를 낮출 수 있나요?",
      a: "네. 결과 화면 '키 바꾸기'에서 원키 기준 −6~+6반음을 골라 미리 들어 보고 MP3로 받습니다. 빠르기는 그대로예요.",
    },
  ],
  rights:
    "자신이 이용할 권리를 가진 음원만 올려 주세요. 만든 MR은 개인·성가대 연습에 쓰고, 인터넷에 올리거나 나눠 주지 마세요. 공개·배포·공연에 필요한 권리 확인은 이용자의 몫입니다.",
  rightsLink: "저작권 안내",
  rightsHref: "/copyright",
  bottomTitle: "성가 연습용 반주, 지금 만들어 보세요",
};

const EN: LandingPageContent = {
  title: "Hymn Backing Tracks When You Can't Find One — Catholic Hymns and Gospel Songs",
  description:
    "No accompaniment track for a Catholic hymn or gospel song? Ask about official accompaniment and your parish musicians first, and if there is none, make a rehearsal track from a hymn recording you have. Includes what to watch for with public videos.",
  eyebrow: "HYMNS · CATHOLIC · GOSPEL · CHOIR",
  h1: "No backing track for your hymn? Make a rehearsal accompaniment",
  lead: "Learning a hymn, alone or with the choir, is much easier with accompaniment. Here is the order to follow: official accompaniment first, then a rehearsal track made from a hymn recording you have, plus what to watch for with church videos.",
  cta: "Make a rehearsal track from a hymn recording",
  ctaNote: "Free during Beta, no sign-in",
  stepsTitle: "Where to get hymn accompaniment",
  steps: [
    {
      title: "Ask about official accompaniment",
      text: "Ask your parish organist, choir director, diocesan music office or a Catholic bookshop whether an accompaniment recording of the hymn exists. If your organist can record one, that is best.",
    },
    {
      title: "If not, make one from a recording",
      text: "Upload a hymn recording you have (MP3, WAV, FLAC, M4A, up to 50MB) and AI removes the singing, leaving a rehearsal backing track.",
    },
    {
      title: "Set the key and rehearse",
      text: "Listen on the result page. If it is too high for the choir or congregation, lower it a semitone at a time under 'Change key' and download the MP3.",
    },
  ],
  whyTitle: "Why it helps with hymns",
  why: [
    {
      title: "Choral recordings too",
      text: "Removing a choir often takes the accompaniment with it. Ladida Lab fills that accompaniment back in from the original mix.",
    },
    {
      title: "A comfortable key",
      text: "Shift −6 to +6 semitones from the original without changing the tempo, to suit the choir or congregation.",
    },
    {
      title: "The singing on its own",
      text: "A vocal-only track is available too, for going over the melody without accompaniment.",
    },
    {
      title: "Free Beta, no sign-in",
      text: "Try it right away, on a phone as well.",
    },
  ],
  notes: [
    {
      title: "Using public church videos",
      items: [
        "Audio from Mass, service or choir videos posted online may belong to the parish, choir or producer who posted it. Only upload recordings you made or have the right to use.",
        "There is no way to make a track from a video link. You upload a file yourself. Downloading audio from a video site may itself break that site's terms.",
        "Playing the track during Mass or a service, or posting it in a video, is different from rehearsal. Check your parish or church's policy and permissions first.",
      ],
    },
    {
      title: "If the choir sections sound empty",
      items: [
        "Why accompaniment drops out where the choir sings, and how to keep it full, is covered in the choir backing track guide.",
      ],
      link: { href: "/guides/choir-backing-track-from-recording", label: "Choir backing track guide →" },
    },
    {
      title: "Honest limits for hymn tracks",
      items: [
        "It does not split soprano, alto, tenor and bass parts. All singing comes out as one vocal track.",
        "Recordings made in very reverberant churches, and live recordings, may separate less cleanly.",
        "It does not make sheet music. Uploads and results are deleted after 24 hours.",
      ],
    },
  ],
  related: ["/guides/choir-backing-track-from-recording", "/guides/worship-backing-tracks", "/mr-key", "/guides/instrumental-version-copyright"],
  faqTitle: "Hymn backing track FAQ",
  faq: [
    {
      q: "Where can I find accompaniment for a Catholic hymn?",
      a: "Ask your parish organist or choir director, your diocesan music office or a Catholic bookshop whether a recording exists. If you can't get one, make a rehearsal track from a hymn recording you have.",
    },
    {
      q: "Does it work for gospel songs too?",
      a: "Yes. Any recording with singing can have the vocals removed, whatever the genre. If an official backing track exists, use that first.",
    },
    {
      q: "Can I use a recording of our choir made in church?",
      a: "You can upload it. Very reverberant or phone-recorded live audio may leave a little singing or blur the accompaniment, so use the cleanest recording you have.",
    },
    {
      q: "Does it split soprano, alto, tenor and bass parts?",
      a: "No. All singing comes out as one vocal track. For part rehearsal tracks, asking your director or organist to record each part is the most reliable option.",
    },
    {
      q: "Can I make a track from a hymn video link?",
      a: "No. There is no link option; you upload an audio file you have the right to use. Audio in public videos may belong to whoever posted it.",
    },
    {
      q: "Can we play the track during Mass?",
      a: "Using a rehearsal track during the liturgy or a service depends on your parish or church's policy and on permissions, which we can't decide for you. Talk to your priest or music director first.",
    },
    {
      q: "Can I lower the key so the congregation can sing it?",
      a: "Yes. Under 'Change key' on the result page, choose −6 to +6 semitones, preview, and download the MP3. The tempo stays the same.",
    },
  ],
  rights:
    "Only upload audio you have the right to use. Use the tracks for personal or choir rehearsal, and do not post or share them. Clearing rights for public use, distribution or performance is your responsibility.",
  rightsLink: "Copyright",
  rightsHref: "/copyright",
  bottomTitle: "Make your hymn rehearsal track now",
};

export function hymnMrContent(lang: Lang): LandingPageContent {
  return lang === "en" ? EN : KO;
}
