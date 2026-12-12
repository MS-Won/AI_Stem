// 검색용 페이지 "MR·AR·보컬 제거·Stem 뜻 정리"(대표 지시 2026-12-08, 유입 스프린트 제안 5의 4순위).
// 노린 검색어: MR 뜻, MR 제거 뜻, 노래방 MR 뜻, 노래방 MR 차이, 스템 분리 뜻, AR 뜻, 인스트 뜻.
// 넓은 말로 들어온 사람을 보컬 제거·MR 만들기로 안내하는 입구. 저작권·합창 MR 이야기는 가이드에 있으니 한 단락 + 링크만.
// 실제 제품: 결과로 복구 MR·일반 분리 MR·보컬·드럼·베이스·피아노·현악·그 밖 악기를 받는다(2026-12-08 코드 기준).
import type { Lang } from "@/lib/i18n";
import type { LandingPageContent } from "@/lib/landing-page";

export const MR_MEANING_PATH = "/mr-meaning";

const KO: LandingPageContent = {
  title: "MR 뜻 · AR 뜻 · 'MR 제거' 뜻 정리 — 노래방 MR, 보컬 제거, 스템 분리까지",
  description:
    "MR은 노래가 빠진 반주, AR은 노래까지 들어간 원곡입니다. 'MR 제거'로 검색해도 실제로 하려는 건 대개 보컬 제거예요. 노래방 MR, 인스트(Inst.), Stem·스템 분리 뜻을 쉽게 정리하고, 가진 노래로 MR을 만드는 법까지 안내합니다.",
  eyebrow: "MR · AR · INST. · STEM — 용어 정리",
  h1: "MR·AR·보컬 제거·Stem 뜻 — \"MR 제거\"는 사실 보컬 제거예요",
  lead: "MR, AR, 인스트, 노래방 MR, 스템 분리… 비슷해 보이는 말이 많죠. 무엇이 무엇인지 한 번에 정리하고, 원하는 반주를 직접 만드는 방법까지 알려 드릴게요.",
  cta: "가진 노래로 MR 만들기",
  ctaNote: "지금은 Beta — 로그인 없이 무료",
  stepsTitle: "가진 노래로 MR(반주) 만드는 3단계",
  steps: [
    {
      title: "AR(원곡) 올리기",
      text: "노래가 들어간 원곡 파일(MP3, WAV, FLAC, M4A, 50MB까지)을 올립니다.",
    },
    {
      title: "보컬 제거",
      text: "AI가 목소리를 지우고, 그때 함께 비어 버린 반주를 원곡에서 되살려 MR을 만듭니다. 동시에 보컬·드럼·베이스·피아노·현악·그 밖 악기 6트랙(Stem)으로도 나눠요.",
    },
    {
      title: "듣고 받기",
      text: "결과 화면에서 MR을 들어 보고 받습니다. 목소리만 남은 보컬 트랙이나 악기별 트랙도 따로 받을 수 있어요.",
    },
  ],
  whyTitle: "용어 한눈에 보기",
  why: [
    {
      title: "MR (엠알)",
      text: "노래(목소리)를 빼고 반주만 담은 음원입니다. 흔히 Music Recorded의 줄임말로 설명하는 한국식 표현이고, 영어권에서는 instrumental, backing track, karaoke track이라고 부릅니다.",
    },
    {
      title: "AR (에이알)",
      text: "반주와 노래가 모두 들어간 음원, 곧 우리가 듣는 원곡입니다. 흔히 All Recorded의 줄임말로 설명합니다.",
    },
    {
      title: "인스트 (Inst.)",
      text: "Instrumental의 줄임말로, 음원 사이트에서 'Inst.'가 붙은 곡은 가수가 공식으로 낸 반주 버전입니다. 있다면 가장 깨끗한 MR이에요.",
    },
    {
      title: "노래방 MR",
      text: "노래방 기계용 반주입니다. 대개 노래방 업체가 새로 편곡·녹음한 것이라 원곡 반주와 소리·구성이 다를 수 있어요.",
    },
    {
      title: "보컬 제거",
      text: "원곡(AR)에서 목소리만 지워 MR을 만드는 일입니다. 요즘은 AI로 섞인 소리를 나눠서 합니다.",
    },
    {
      title: "Stem (스템) · 스템 분리",
      text: "곡을 보컬·드럼·베이스·피아노·현악·그 밖 악기처럼 소리 묶음별로 나눈 트랙을 스템이라고 하고, 섞인 곡을 AI로 다시 이렇게 나누는 것을 스템 분리라고 합니다.",
    },
  ],
  notes: [
    {
      title: "'MR 제거'로 검색했다면",
      items: [
        "말 그대로 MR(반주)을 지우면 목소리만 남습니다. 하지만 'MR 제거'로 찾는 분들 대부분은 노래에서 목소리를 지워 MR을 만들고 싶은 경우예요. 그건 '보컬 제거'입니다.",
        "정말 반주를 지우고 목소리만 필요하다면, 같은 결과 화면에서 보컬 트랙(목소리만)도 받을 수 있습니다.",
        "노래방 MR이 원곡과 달라서 아쉬웠다면, 원곡에서 보컬만 지운 MR은 원곡 반주 그대로라 느낌이 같습니다.",
      ],
    },
    {
      title: "보컬을 지웠더니 MR이 텅 비어 들린다면",
      items: [
        "보컬 제거는 합창·코러스가 나오는 구간에서 반주까지 함께 지우기 쉽습니다. 왜 그런지와 해결법은 가이드에 따로 정리했어요.",
      ],
      link: { href: "/guides/choir-mr-sounds-empty", label: "합창 구간이 비는 이유 보기 →" },
    },
    {
      title: "MR에도 저작권이 있나요",
      items: [
        "보컬을 지운다고 곡을 마음대로 쓸 수 있게 되지는 않습니다. 곡과 음원의 권리, 연습과 공개 사용의 차이는 가이드에 쉬운 말로 정리했어요.",
      ],
      link: { href: "/guides/instrumental-version-copyright", label: "MR 저작권 쉽게 보기 →" },
    },
  ],
  related: ["/voice-cut", "/stem", "/guides/backing-track-from-existing-song", "/mr-copyright"],
  faqTitle: "MR 용어 자주 묻는 질문",
  faq: [
    {
      q: "MR 제거는 무슨 뜻인가요?",
      a: "글자 그대로는 반주(MR)를 지운다는 뜻이지만, 대부분은 노래에서 목소리를 지워 MR을 만든다는 뜻으로 씁니다. 정확한 말은 '보컬 제거'예요.",
    },
    {
      q: "MR과 AR은 무엇의 줄임말인가요?",
      a: "흔히 MR은 Music Recorded(반주만), AR은 All Recorded(반주와 노래 모두)의 줄임말로 설명합니다. 한국에서 주로 쓰는 표현이고, 영어권에서는 MR을 instrumental이나 backing track이라고 부릅니다.",
    },
    {
      q: "노래방 MR과 원곡 MR은 뭐가 다른가요?",
      a: "노래방 MR은 대개 노래방 업체가 새로 편곡·녹음한 반주라 원곡과 소리가 다를 수 있습니다. 원곡 MR은 가수가 낸 Inst. 버전이나, 원곡에서 보컬만 지운 반주를 말해요.",
    },
    {
      q: "스템 분리(Stem 분리)는 무슨 뜻인가요?",
      a: "섞여 있는 곡을 보컬·드럼·베이스·피아노·현악·그 밖 악기 같은 소리 묶음별 트랙으로 다시 나누는 것입니다. Ladida Lab은 곡을 올리면 MR과 함께 이 6트랙도 만들어요.",
    },
    {
      q: "멀티트랙과 스템은 같은 말인가요?",
      a: "다릅니다. 멀티트랙은 녹음할 때 악기마다 따로 녹음한 원본 트랙들이라 보통 제작사만 갖고 있습니다. 스템은 그 소리를 몇 개 묶음으로 나눈 트랙이고, 완성된 곡에서 AI로 나눠 만들 수도 있어요.",
    },
    {
      q: "반대로 반주를 지우고 목소리만 뽑을 수도 있나요?",
      a: "네. 결과 화면에서 목소리만 담긴 보컬 트랙을 MP3로 받을 수 있습니다. 반주가 아주 조금 섞여 들릴 수 있어요.",
    },
    {
      q: "인스트(Inst.)가 있으면 따로 MR을 만들 필요가 없나요?",
      a: "네, 공식 Inst. 버전이 있으면 그게 가장 깨끗합니다. Inst.가 없는 곡이나 키를 바꿔야 할 때 원곡으로 MR을 만들어 쓰세요.",
    },
  ],
  rights:
    "자신이 이용할 권리를 가진 음원만 올려 주세요. 만든 MR은 개인 연습에 쓰고, 인터넷에 올리거나 나눠 주지 마세요. 공개·배포·공연에 필요한 권리 확인은 이용자의 몫입니다.",
  rightsLink: "저작권 안내",
  rightsHref: "/copyright",
  bottomTitle: "용어는 알았으니, 이제 MR을 만들어 보세요",
};

const EN: LandingPageContent = {
  title: "MR, AR, Instrumental, Stem: Vocal Remover Terms Explained in Plain English",
  description:
    "MR means a backing track without vocals and AR the full song with vocals, in Korean usage. Here are those terms plus instrumental, karaoke track, vocal removal, stems and stem separation, explained simply, and how to make a backing track from a song you own.",
  eyebrow: "MR · AR · INSTRUMENTAL · STEM — GLOSSARY",
  h1: "MR, AR, vocal removal and stems — what they mean",
  lead: "Instrumental, backing track, karaoke track, MR, stems, stem separation… many words sound alike. Here they are side by side, followed by how to make the backing track you need yourself.",
  cta: "Make a backing track from a song",
  ctaNote: "Free during Beta, no sign-in",
  stepsTitle: "Make a backing track in three steps",
  steps: [
    {
      title: "Upload the full song",
      text: "Upload the original song with vocals (MP3, WAV, FLAC, M4A, up to 50MB).",
    },
    {
      title: "Remove the vocals",
      text: "AI removes the voice and restores the accompaniment that went missing with it. It also splits the song into 6 stems: vocals, drums, bass, piano, strings and other instruments.",
    },
    {
      title: "Listen and download",
      text: "Play the backing track on the result page and download it. The vocal-only track and each instrument track can be downloaded too.",
    },
  ],
  whyTitle: "The terms at a glance",
  why: [
    {
      title: "MR",
      text: "A Korean term for a track with the accompaniment only and no vocals, often explained as short for 'Music Recorded'. In English it is an instrumental, backing track or karaoke track.",
    },
    {
      title: "AR",
      text: "The Korean term for the full track with vocals and accompaniment, i.e. the song as released. Often explained as 'All Recorded'.",
    },
    {
      title: "Instrumental (Inst.)",
      text: "A version without vocals released by the artist, often marked 'Inst.' on music services. If one exists, it is the cleanest backing track.",
    },
    {
      title: "Karaoke track",
      text: "A backing track made for karaoke. Often re-recorded by a karaoke company, so it can sound different from the original.",
    },
    {
      title: "Vocal removal",
      text: "Taking the voice out of a finished song to get a backing track. Today this is done with AI that separates the mixed sound.",
    },
    {
      title: "Stems and stem separation",
      text: "Stems are tracks grouped by sound, such as vocals, drums, bass, piano, strings and other instruments. Stem separation is splitting a mixed song back into them with AI.",
    },
  ],
  notes: [
    {
      title: "Want the vocals instead?",
      items: [
        "Removing the backing track leaves the voice. Most people searching for a backing track want the opposite, which is vocal removal.",
        "If you really want only the voice, the result page also has a vocal-only track to download.",
        "If a karaoke version sounded wrong to you, a backing track made by removing the vocals from the original keeps the original accompaniment.",
      ],
    },
    {
      title: "If the backing track sounds empty",
      items: [
        "Vocal removal tends to strip the accompaniment where a choir or backing vocals come in. Why this happens and how to fix it is in a separate guide.",
      ],
      link: { href: "/guides/choir-mr-sounds-empty", label: "Why choir sections sound empty →" },
    },
    {
      title: "Is an instrumental copyrighted?",
      items: [
        "Removing the vocals doesn't make a song free to use. Composition and recording rights, and practice versus public use, are explained in a plain-English guide.",
      ],
      link: { href: "/guides/instrumental-version-copyright", label: "Instrumental copyright, explained →" },
    },
  ],
  related: ["/voice-cut", "/stem", "/guides/backing-track-from-existing-song", "/mr-copyright"],
  faqTitle: "Glossary FAQ",
  faq: [
    {
      q: "What does 'MR removal' mean?",
      a: "Literally it would mean removing the backing track (MR), but people almost always mean removing the voice from a song to get a backing track. The accurate term is vocal removal.",
    },
    {
      q: "What do MR and AR stand for?",
      a: "In Korean usage MR is often explained as 'Music Recorded' (accompaniment only) and AR as 'All Recorded' (accompaniment and vocals). In English an MR is called an instrumental or backing track.",
    },
    {
      q: "How is a karaoke track different from the original instrumental?",
      a: "A karaoke track is often re-recorded by a karaoke company and can sound different. The original instrumental is the artist's own Inst. version, or the original with only the vocals removed.",
    },
    {
      q: "What is stem separation?",
      a: "Splitting a mixed song back into tracks grouped by sound, such as vocals, drums, bass, piano, strings and other instruments. Ladida Lab makes these six stems along with the backing track when you upload a song.",
    },
    {
      q: "Are multitracks and stems the same thing?",
      a: "No. Multitracks are the original per-instrument recordings from the session, usually held only by the producers. Stems group the sound into a few tracks and can also be made from a finished song with AI.",
    },
    {
      q: "Can I remove the music and keep only the vocals?",
      a: "Yes. The result page offers a vocal-only track as an MP3. A little accompaniment may still be audible.",
    },
    {
      q: "If an official instrumental exists, do I still need to make one?",
      a: "No, an official instrumental is the cleanest option. Make one from the original when there is no instrumental or when you need a different key.",
    },
  ],
  rights:
    "Only upload audio you have the right to use. Use the backing tracks for personal practice, and do not post or share them. Clearing rights for public use, distribution or performance is your responsibility.",
  rightsLink: "Copyright",
  rightsHref: "/copyright",
  bottomTitle: "Now make your backing track",
};

export function mrMeaningContent(lang: Lang): LandingPageContent {
  return lang === "en" ? EN : KO;
}
