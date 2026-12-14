// 검색용 페이지 "MR·반주 저작권 Q&A"(대표 지시 2026-12-12).
// 근거: 서치콘솔 28일 노출 검색어 대부분이 "are instrumental versions of songs copyrighted", "can instrumental music be copyrighted",
// "is instrumental music copyright free" 같은 영문 저작권 질문. 가이드 「MR에도 저작권이 있나요」는 원리 설명,
// 이 페이지는 상황별 질문·답. 12-14 검색 전략: "저작권이 있나?"(일반)는 가이드가, "내 상황에 써도 되나?"는 이 페이지가 맡는다(카니발 방지).
// FAQPage 구조화 데이터는 내용 이해용(구글은 2023-08부터 FAQ 리치 결과를 정부·보건 사이트에만 보여 줘 펼쳐짐은 기대하지 않음).
// 내용은 가이드와 같은 입장(일반 정보, 법률 자문 아님). 12-14 새 문안은 법무팀 검토 반영.
import type { Lang } from "@/lib/i18n";
import type { LandingPageContent } from "@/lib/landing-page";

export const MR_COPYRIGHT_PATH = "/mr-copyright";

const KO: LandingPageContent = {
  title: "유튜브·축가·예배 MR 저작권 Q&A — 보컬 지운 MR, 어디까지 써도 될까?",
  description:
    "유튜브 커버·라이브 방송, 결혼식 축가, 예배·합창단 연습, 개인 연습까지. 보컬을 지운 MR을 상황별로 어디까지 써도 되는지, 자주 묻는 질문에 쉬운 말로 답합니다. 일반 정보이며 법률 자문이 아닙니다.",
  eyebrow: "MR · INSTRUMENTAL · COPYRIGHT — 상황별 Q&A",
  h1: "이 MR, 여기에 써도 될까? 유튜브·축가·예배 상황별 답",
  lead: "\"MR에도 저작권이 있나?\"의 짧은 답은 \"대부분 있다\"입니다(자세한 이유는 MR 저작권 쉽게 정리 글에 있어요). 이 페이지는 그다음 질문, 내 상황에서 써도 되는지를 다룹니다. 혼자 하는 연습부터 축가·예배, 유튜브 게시, 판매까지 차례로 정리했습니다. 이 글은 일반 정보이며 법률 자문이 아니고, 법은 나라마다 다릅니다.",
  cta: "개인 연습용 MR 만들기",
  ctaNote: "지금은 Beta — 로그인 없이 무료, 파일은 24시간 뒤 자동 삭제",
  stepsTitle: "내 경우를 스스로 따져 보는 3단계",
  steps: [
    {
      title: "보호 기간이 끝났나",
      text: "곡은 한국 기준 작사·작곡가 사후 70년, 음원은 발행 후 70년 동안 보호받는 것이 원칙입니다. 오래된 곡이라도 최근 녹음·편곡은 따로 보호받아요.",
    },
    {
      title: "무엇에 쓰나",
      text: "집에서 혼자 연습 → 단체 연습 → 공개 공연 → 영상 게시·방송 → 파일 공유 → 판매 순으로, 아래로 갈수록 허락이 필요할 가능성이 커집니다.",
    },
    {
      title: "이미 가진 허락이 있나",
      text: "공식 MR을 샀다면 이용 조건을, 교회·학교·공연장이라면 그곳이 가진 이용 허락의 범위를 확인하세요. 모르겠으면 권리자나 변호사에게 묻는 게 가장 확실합니다.",
    },
  ],
  whyTitle: "먼저 알아 둘 것 — MR에 걸린 권리 두 겹",
  why: [
    {
      title: "곡(작품)의 권리",
      text: "멜로디·화성·가사에 대한 권리로, 보통 작사·작곡가와 음악 출판사의 것입니다. 한국에서는 흔히 한국음악저작권협회 같은 단체가 관리합니다. 가사를 지워도 멜로디와 화성에 대한 권리는 남습니다.",
    },
    {
      title: "음원(녹음)의 권리",
      text: "지금 듣는 바로 그 녹음에 대한 권리로, 한국에서는 음반제작자와 실연자(가수·연주자)의 저작인접권입니다. 원곡에서 보컬만 지운 MR은 이 녹음을 그대로 쓰는 것이라 이 권리도 남습니다.",
    },
    {
      title: "보컬 제거는 새 작품이 아니다",
      text: "AI로 목소리를 지우거나 키·빠르기를 바꿔도, 결과는 원래 음원을 고친 복제본입니다. 만든 사람에게 새 권리가 생기지 않아요.",
    },
  ],
  notes: [
    {
      title: "연습할 때",
      items: [
        "집에서 혼자, 또는 가족과 연습하는 데 쓰는 것은 한국 저작권법의 '사적이용을 위한 복제'(영리 목적 없이 개인·가정 안에서의 복제) 범위에 들 가능성이 큽니다.",
        "합창단·밴드·찬양팀처럼 여럿이 함께 쓰는 연습은 '개인·가정' 범위를 넘을 수 있어 덜 분명합니다. 단원들에게 파일을 나눠 주는 것도 복제·배포가 될 수 있어요.",
        "사적이용은 정당하게 얻은 원본을 전제로 합니다. 불법으로 퍼진 파일로 만든 MR은 개인 연습이라도 문제가 될 수 있습니다.",
      ],
    },
    {
      title: "공연할 때 — 축가·예배·연주회·대회",
      items: [
        "한국 저작권법은 영리 목적이 없고, 청중에게서 어떤 명목으로도 대가를 받지 않으며, 출연자에게 보수를 주지 않는 공연에는 예외를 둡니다. 다만 이건 곡을 '공연'하는 것에 대한 예외이고, 남의 음원으로 MR을 만들거나 복제하는 일까지 자동으로 허락해 주지는 않습니다.",
        "결혼식장·공연장·대회처럼 행사를 여는 쪽이 이용 허락을 가진 경우가 많습니다. 축가는 예식장에, 대회는 주최 측에 MR 사용 규정을 먼저 물어보세요.",
        "가장 안전한 길은 공식 MR(Inst.)을 사서 이용 조건 안에서 쓰거나, 반주자가 직접 연주하는 것입니다.",
      ],
    },
    {
      title: "온라인에 올릴 때 — 유튜브·인스타·라이브 방송",
      items: [
        "커버 영상은 곡에 대한 허락이 필요합니다. 유튜브 같은 플랫폼은 단체와 계약해 곡 사용을 일부 처리하지만, 음원(녹음)까지 처리해 주지는 않는 경우가 많습니다.",
        "원곡에서 보컬만 지운 MR 위에 노래하면 원곡 음원이 그대로 들어가므로, 자동 감지(Content ID 등)로 수익이 권리자에게 가거나 영상이 막힐 수 있습니다.",
        "직접 연주·녹음한 반주나, 온라인 게시를 허용하는 공식 MR을 쓰는 편이 훨씬 안전합니다.",
      ],
    },
  ],
  related: ["/guides/instrumental-version-copyright", "/wedding-mr", "/hymn-mr", "/mr-meaning"],
  faqTitle: "MR·반주 저작권 자주 묻는 질문",
  faq: [
    {
      q: "라이브 방송(유튜브 라이브·치지직 등)에서 MR을 재생해도 되나요?",
      a: "플랫폼과 권리자에 따라 다릅니다. 플랫폼이 음악 저작권 단체와 맺은 계약이 있더라도 그 범위는 플랫폼마다 다르고, 음원(녹음)의 권리까지 포함하는지는 플랫폼의 음악 정책에서 확인해야 해요. 원곡에서 보컬만 지운 MR에는 원곡 음원이 그대로 들어 있어 자동 감지로 소리가 꺼지거나 방송·다시보기가 막힐 수 있습니다. 방송 사용을 허락하는 공식 MR을 쓰는 편이 위험이 낮습니다. 직접 녹음한 반주는 남의 음원을 쓰지 않는 방법이지만, 곡(작사·작곡)의 권리는 그대로 남습니다.",
    },
    {
      q: "노래방 반주를 녹음해서 MR로 써도 되나요?",
      a: "노래방 반주는 노래방 회사가 따로 연주·녹음한 음원이라, 곡(작사·작곡)의 저작권과 별도로 그 회사의 음원 권리가 있습니다. 혼자 연습하는 것과 달리, 녹음한 반주를 영상에 쓰거나 파일로 공유하려면 보통 권리자의 허락이 필요합니다.",
    },
    {
      q: "AI로 보컬을 지워 만든 MR은 내 것이 되나요?",
      a: "아니요. 보컬을 지우거나 키를 바꾸는 것은 원래 음원을 고친 것일 뿐이라, 만든 사람에게 새 권리가 생기지 않습니다. 곡과 음원의 권리는 원래 권리자에게 남습니다.",
    },
    {
      q: "직접 만든 MR로 집에서 연습하는 건 괜찮나요?",
      a: "한국에서는 영리 목적 없이 개인·가정 안에서 쓰는 복제를 허용하는 규정이 있어, 정당하게 가진 음원으로 혼자 연습하는 것은 대체로 위험이 낮습니다. 나라마다 규칙이 다르니 사는 곳의 법을 확인하세요.",
    },
    {
      q: "합창단·밴드 연습용으로 단원들에게 MR을 나눠 줘도 되나요?",
      a: "조심해야 합니다. 단체 연습은 개인·가정 범위를 넘을 수 있고, 파일을 나눠 주는 것은 복제·배포가 될 수 있어요. 공식 MR을 단체 이용 조건으로 사거나 권리자에게 허락을 받는 것이 안전합니다.",
    },
    {
      q: "축가나 교회 예배에서 MR을 재생해도 되나요?",
      a: "비영리·무료 행사의 공연에는 예외가 있지만, 남의 음원으로 만든 MR을 재생하는 것까지 늘 허용되는 것은 아닙니다. 예식장·교회가 가진 이용 허락을 확인하거나, 이용 조건이 분명한 공식 MR을 쓰는 것이 안전합니다.",
    },
    {
      q: "보컬 지운 MR로 유튜브 커버 영상을 올려도 되나요?",
      a: "위험합니다. 원곡 음원이 그대로 들어 있어 자동 감지로 수익이 권리자에게 가거나 영상이 막힐 수 있고, 곡과 음원 모두 허락이 필요할 수 있습니다. 직접 연주한 반주나 온라인 게시를 허용하는 공식 MR을 쓰세요.",
    },
    {
      q: "출처(원곡 가수)를 밝히면 괜찮지 않나요?",
      a: "출처 표시는 예의이지만 허락을 대신하지 않습니다. 허락이 필요한 사용이라면 출처를 밝혀도 여전히 허락이 필요합니다.",
    },
    {
      q: "몇 초까지는 써도 되는 기준이 있나요?",
      a: "어디서나 통하는 '안전한 길이'는 없습니다. 짧게 써도 상황에 따라 허락이 필요할 수 있어요.",
    },
    {
      q: "오래된 찬송가·클래식이나 민요로 만든 MR은 자유인가요?",
      a: "곡 자체는 보호 기간이 끝났을 수 있지만, 그 곡을 최근에 녹음한 음원과 새 편곡은 따로 보호받습니다. 옛 곡이라도 요즘 음원에서 보컬을 지웠다면 그 음원의 권리가 남아요.",
    },
    {
      q: "직접 만든 MR 파일을 팔거나 인터넷에 올려도 되나요?",
      a: "보통 안 됩니다. 원곡으로 만든 MR 파일을 판매·공유하려면 곡과 음원 권리자 모두의 허락이 필요합니다.",
    },
    {
      q: "Ladida Lab에서 만든 결과는 어떻게 쓰면 되나요?",
      a: "쓸 권리가 있는 음원만 올리고, 더 넓은 허락이 없다면 결과는 개인 연습용으로만 써 주세요. 결과를 공개·공유하는 기능은 없고, 올린 파일과 결과는 24시간 뒤 자동으로 지워집니다.",
    },
  ],
  rights:
    "이 페이지는 일반 정보이며 법률 자문이 아닙니다. 특정 사용이 허용되는지는 권리자나 변호사에게 확인하세요. Ladida Lab에는 이용할 권리가 있는 음원만 올려 주세요.",
  rightsLink: "저작권 안내",
  rightsHref: "/copyright",
  bottomTitle: "개인 연습용 MR이 필요하다면",
};

const EN: LandingPageContent = {
  title: "Backing Track Copyright Q&A: Weddings, Church, YouTube Covers",
  description:
    "Can you play a vocal-removed backing track at a wedding, in church or under a YouTube cover? Situation-by-situation answers, from private practice to performing, posting and selling. Not legal advice.",
  eyebrow: "INSTRUMENTALS · BACKING TRACKS · COPYRIGHT — Q&A",
  h1: "Can I use this backing track? Answers for weddings, church, YouTube and more",
  lead: "Are instrumentals copyrighted at all? Usually, yes, and our guide explains why. This page answers the next question: can you use a vocal-removed backing track in your situation? Below are the situations people ask about most, from private practice to performing, posting and selling. This is general information, not legal advice, and the law differs by country.",
  cta: "Make a practice backing track",
  ctaNote: "Free during Beta, no sign-in, files deleted after 24 hours",
  stepsTitle: "Three questions to check your own case",
  steps: [
    {
      title: "Has protection expired?",
      text: "Songs are typically protected for decades after the songwriter's death (70 years in Korea, the US and the EU), and recordings separately. An old song can still sit inside a recent, protected recording or arrangement.",
    },
    {
      title: "What will you use it for?",
      text: "Private practice, group rehearsal, public performance, posting or streaming, sharing the file, selling: the further down that list, the more likely you need permission.",
    },
    {
      title: "Do you already have permission?",
      text: "If you bought an official instrumental, read its licence. If you perform at a church, school or venue, check what its licences actually cover. When in doubt, ask the rights holders or a lawyer.",
    },
  ],
  whyTitle: "First: two layers of rights in a backing track",
  why: [
    {
      title: "The composition",
      text: "Rights in the melody, harmony and lyrics, usually held by songwriters and their publishers and often administered by collecting societies. Removing the lyrics doesn't remove the rights in the music.",
    },
    {
      title: "The sound recording",
      text: "Rights in the specific recording you hear, held by the label and, in many countries, the performers. A vocal-removed track still uses that recording, so these rights remain too.",
    },
    {
      title: "Vocal removal isn't a new work",
      text: "Removing the voice with AI, or changing key or tempo, gives you a modified copy of the original recording. It doesn't give the person who made it new rights.",
    },
  ],
  notes: [
    {
      title: "Practising",
      items: [
        "Using an instrumental for practice at home is generally the lowest-risk use, but the rules differ. Korea, for example, allows non-commercial copying for personal or household use; the US has no general personal-use exception and relies on case-by-case fair use.",
        "Group rehearsals (choirs, bands, worship teams) are less clear, because personal-use exceptions are often limited to individuals and households. Handing the file to members can count as copying and distribution.",
        "Personal-use rules usually assume a lawfully obtained source. A backing track made from a pirated file can be a problem even for practice.",
      ],
    },
    {
      title: "Performing: weddings, church services, concerts, contests",
      items: [
        "Some countries have exceptions for non-profit performances with no admission charge and unpaid performers. These usually cover performing the song, not making or copying a backing track from someone else's recording.",
        "Venues, churches, schools and contest organisers often hold licences. Ask the venue or organiser what backing tracks are allowed before the day.",
        "The safest options are an official instrumental used within its licence terms, or a live accompanist.",
      ],
    },
    {
      title: "Posting online: YouTube, Instagram, livestreams",
      items: [
        "A cover needs permission for the song. Platforms such as YouTube have deals that cover some composition uses, but they often don't cover the original sound recording.",
        "Singing over a vocal-removed version of the original puts the original recording in your video, so automated systems such as Content ID may send revenue to the rights holder or block the video.",
        "A backing track you recorded yourself, or an official instrumental licensed for online use, is much safer.",
      ],
    },
  ],
  related: ["/guides/instrumental-version-copyright", "/wedding-mr", "/hymn-mr", "/mr-meaning"],
  faqTitle: "Instrumental and backing track copyright FAQ",
  faq: [
    {
      q: "Can I play a backing track on a livestream (YouTube Live, Twitch)?",
      a: "It depends on the platform and the rights holders. Some platforms have licences with music rights organisations for certain uses of songs, but what they cover differs by platform and country, and they don't necessarily cover the original sound recording. A vocal-removed version of the original still contains that recording, so it can be detected automatically and the stream or replay may be muted, claimed or blocked. Check the platform's music policy, or use a backing track whose licence covers streaming. A backing track you recorded yourself avoids using someone else's recording, but the song itself is still protected.",
    },
    {
      q: "Can I record a karaoke backing track and use it as my instrumental?",
      a: "A karaoke track is a separate recording made by the karaoke company, so it carries that company's recording rights on top of the song's copyright. Unlike private practice, using a recorded karaoke track in a video or sharing it as a file usually needs permission from the rights holders.",
    },
    {
      q: "If I remove the vocals with AI, do I own the instrumental?",
      a: "No. Removing vocals or changing the key modifies the original recording; it doesn't create new rights for you. The composition and recording rights stay with the original owners.",
    },
    {
      q: "Can I use an instrumental I made to practise at home?",
      a: "Private practice from a lawfully obtained copy is generally the lowest-risk use. Some countries, such as Korea, explicitly allow non-commercial personal copying; others, such as the US, have no general exception, so check the rules where you live.",
    },
    {
      q: "Can I share a backing track with my choir or band?",
      a: "Be careful. Group use can fall outside personal-use exceptions, and sending the file to members can count as copying and distribution. Buying an official track with a group licence, or asking the rights holders, is safer.",
    },
    {
      q: "Can I play a backing track at a wedding or church service?",
      a: "Some countries exempt non-profit, free performances, but that doesn't always cover playing a track made from someone else's recording. Check the venue's or church's licences, or use an official instrumental with clear terms.",
    },
    {
      q: "Can I post a YouTube cover over a vocal-removed track?",
      a: "It's risky. The original recording is still in the track, so Content ID may claim the revenue or block the video, and you may need permission for both the song and the recording. Use your own recording or an official instrumental licensed for online use.",
    },
    {
      q: "Is crediting the original artist enough?",
      a: "No. Credit is courteous, but it doesn't replace permission. If a use needs permission, it still needs it with credit.",
    },
    {
      q: "Is there a safe number of seconds I can use?",
      a: "No. There is no universal safe length; even short uses can need permission depending on the situation.",
    },
    {
      q: "Are backing tracks of old hymns, classical pieces or folk songs free?",
      a: "The song itself may be out of protection, but recent recordings and new arrangements are protected separately. If you removed the vocals from a modern recording, that recording's rights still apply.",
    },
    {
      q: "Can I sell or upload the instrumental files I made?",
      a: "Usually not. Selling or sharing a backing track made from the original needs permission from both the song and the recording rights holders.",
    },
    {
      q: "How should I use results from Ladida Lab?",
      a: "Only upload audio you have the right to use, and unless you have wider permission, keep the results for personal practice. There is no public sharing feature, and uploads and results are deleted automatically after 24 hours.",
    },
  ],
  rights:
    "This page is general information, not legal advice. Check with the rights holders or a lawyer whether a specific use is allowed. Only upload audio you have the right to use.",
  rightsLink: "Copyright",
  rightsHref: "/copyright",
  bottomTitle: "Need a backing track for personal practice?",
};

export function mrCopyrightContent(lang: Lang): LandingPageContent {
  return lang === "en" ? EN : KO;
}
