// 검색용 페이지 "노래에서 베이스만 추출"(대표 지시 2026-12-08, 유입 스프린트 제안 5의 3순위).
// 노린 검색어: 베이스 추출, 음원 베이스 추출, 베이스 소리 추출, 베이스 연습 MR. 영어는 bass extractor / isolate bass.
// 실제 제품 흐름만 쓴다(2026-12-08 코드 기준): 4트랙 믹서 '트랙별로 듣기'에서 트랙마다 S(솔로, 여러 개 함께 가능)·M(음소거)·볼륨(0~100%,
// 원래보다 키우지는 못함), 받기는 트랙별 MP3('베이스 · MP3'). 악보·타브·음 이름은 만들지 않는다 → 페이지에서 밝힌다.
// 베이스 뺀 한 파일 받기 버튼은 없다(드럼 페이지와 같은 방법 → 한 단락 + /drum-mr 링크).
import type { Lang } from "@/lib/i18n";
import type { LandingPageContent } from "@/lib/landing-page";

export const BASS_EXTRACT_PATH = "/bass-extract";

const KO: LandingPageContent = {
  title: "베이스 추출 — 노래에서 베이스만 듣고 받기 · 베이스 연습용 MR (무료 Beta)",
  description:
    "음원 베이스 추출: 노래 파일을 올리면 보컬·드럼·베이스·피아노·현악·그 밖 악기 6트랙으로 나눠, 베이스만 솔로로 듣거나 베이스 MP3로 받을 수 있습니다. 베이스를 끄고 연습할 수도 있어요. 악보는 만들지 않습니다.",
  eyebrow: "BASS EXTRACT · 베이스 카피 · 베이스 연습",
  h1: "노래에서 베이스만 추출하기 — 베이스 카피·연습용",
  lead: "섞인 곡에서는 베이스 라인이 잘 안 들려 카피하기 어렵죠. 노래 파일 하나를 올려 베이스를 따로 떼어 듣고, 받아서 반복해 들으세요. 반대로 베이스만 끄면 내가 칠 자리가 빈 연습용 MR이 됩니다.",
  cta: "곡 올리고 베이스 추출하기",
  ctaNote: "지금은 Beta — 로그인 없이 무료",
  stepsTitle: "베이스 추출 3단계",
  steps: [
    {
      title: "곡 올리기",
      text: "가지고 있는 노래 파일(MP3, WAV, FLAC, M4A, 50MB까지)을 올립니다. 휴대폰에서도 됩니다.",
    },
    {
      title: "6트랙으로 나누기",
      text: "AI가 곡을 보컬·드럼·베이스·피아노·현악·그 밖 악기로 나눕니다. 곡 길이에 따라 몇 분 걸려요.",
    },
    {
      title: "베이스 솔로로 듣고 받기",
      text: "결과 화면 '트랙별로 듣기'에서 베이스 줄의 S(솔로)를 누르면 베이스만 들립니다. 파일은 받기 목록의 '베이스 · MP3'로 받아요.",
    },
  ],
  whyTitle: "이렇게 쓸 수 있어요",
  why: [
    {
      title: "베이스 라인 카피",
      text: "베이스만 솔로로 들으면 기타·건반에 묻혀 있던 음이 드러납니다. 받은 베이스 MP3를 반복해서 들으며 따라 치세요.",
    },
    {
      title: "베이스 끈 연습용 MR",
      text: "베이스 줄의 M(음소거)을 누르면 보컬·드럼·피아노·현악·그 밖 악기는 그대로 나오고 베이스 자리만 비어, 그 위에 직접 쳐 볼 수 있습니다.",
    },
    {
      title: "드럼과 베이스만 함께",
      text: "드럼과 베이스의 S를 함께 누르면 리듬 파트만 남습니다. 킥과 베이스가 어떻게 맞물리는지 듣기 좋아요.",
    },
    {
      title: "다른 트랙을 줄여 듣기",
      text: "트랙마다 볼륨을 줄일 수 있어, 전체를 켜 둔 채 다른 악기만 낮춰 베이스가 잘 들리게 할 수 있습니다.",
    },
  ],
  notes: [
    {
      title: "낮은 음 잘 듣는 법",
      items: [
        "휴대폰·노트북 스피커는 베이스 음을 거의 못 냅니다. 이어폰이나 헤드폰으로 들으세요.",
        "베이스만 솔로로 음을 찾은 뒤, 다시 전체를 켜고 따라 쳐서 맞는지 확인하면 실수가 줄어요.",
        "받은 베이스 MP3는 원곡과 길이가 같아서, 편집 프로그램에 원곡과 나란히 0초에 놓으면 그대로 맞습니다.",
      ],
    },
    {
      title: "베이스만 뺀 파일 하나가 필요할 때",
      items: [
        "베이스만 뺀 믹스를 한 번에 받는 버튼은 아직 없습니다. 보컬·드럼·피아노·현악·그 밖 악기 MP3를 받아 편집 프로그램에서 0초부터 겹쳐 내보내면 됩니다. 같은 방법을 드럼 연습용 MR 페이지에 자세히 적었어요.",
      ],
      link: { href: "/drum-mr", label: "트랙 합치는 법 자세히 보기 →" },
    },
    {
      title: "만들지 않는 것과 한계",
      items: [
        "악보·타브(TAB)는 만들지 않습니다. 음 이름이나 코드도 알려 주지 않아요. 베이스 소리만 떼어 줍니다.",
        "킥드럼이나 낮은 건반·신스처럼 음역이 겹치는 소리가 베이스 트랙에 조금 섞이거나, 베이스 소리가 다른 트랙에 남을 수 있습니다.",
        "라이브 녹음, 오래된 녹음, 음질이 낮은 파일은 분리 품질이 떨어질 수 있어요.",
        "빠르기 조절과 구간 반복은 아직 없습니다. 올린 음원과 결과물은 24시간 뒤 삭제됩니다.",
      ],
    },
  ],
  related: ["/drum-mr", "/stem", "/mr-meaning"],
  faqTitle: "베이스 추출 자주 묻는 질문",
  faq: [
    {
      q: "베이스 악보나 타브도 만들어 주나요?",
      a: "아니요. 악보·타브·음 이름은 만들지 않습니다. 노래에서 베이스 소리만 떼어 들려주고 MP3로 받게 해 드려요. 받은 소리를 들으며 직접 카피해 주세요.",
    },
    {
      q: "베이스 트랙만 파일로 받을 수 있나요?",
      a: "네. 결과 화면 받기 목록의 '베이스 · MP3'를 누르면 베이스 트랙만 받습니다. 보컬·드럼·피아노·현악·그 밖 악기도 따로 받을 수 있어요.",
    },
    {
      q: "베이스만 빼고 나머지로 연습할 수 있나요?",
      a: "네. '트랙별로 듣기'에서 베이스 줄의 M(음소거)을 누르면 됩니다. 파일로 필요하면 보컬·드럼·피아노·현악·그 밖 악기 MP3를 받아 편집 프로그램에서 0초부터 겹쳐 내보내세요.",
    },
    {
      q: "베이스가 너무 작게 들려요.",
      a: "먼저 이어폰이나 헤드폰으로 들어 보세요. 스피커가 작으면 낮은 음이 거의 안 들립니다. 믹서에서 다른 트랙의 볼륨을 줄이거나 베이스를 솔로로 들으면 더 잘 들려요. 베이스 볼륨을 원래보다 키우는 기능은 없습니다.",
    },
    {
      q: "베이스 트랙에 킥드럼 소리가 섞여 들려요.",
      a: "킥드럼·낮은 건반·신스는 베이스와 음역이 겹쳐 조금 섞일 수 있습니다. 지금 AI 분리의 한계예요. 드럼 트랙을 함께 들어 보면 어느 소리가 베이스인지 구분하기 쉬워요.",
    },
    {
      q: "받은 베이스 파일을 편집 프로그램에서 원곡과 맞출 수 있나요?",
      a: "네. 모든 트랙이 원곡과 길이가 같아서, 원곡과 함께 0초에 놓으면 박자가 그대로 맞습니다.",
    },
  ],
  rights:
    "자신이 이용할 권리를 가진 음원만 올려 주세요. 추출한 트랙은 개인 연습에 쓰고, 인터넷에 올리거나 나눠 주지 마세요. 공개·배포·공연에 필요한 권리 확인은 이용자의 몫입니다.",
  rightsLink: "저작권 안내",
  rightsHref: "/copyright",
  bottomTitle: "베이스 라인, 지금 따로 떼어 들어 보세요",
};

const EN: LandingPageContent = {
  title: "Bass Extractor — Isolate the Bass From a Song to Learn or Play Along (Free Beta)",
  description:
    "Upload a song and it is split into vocals, drums, bass, piano, strings and other instruments. Solo the bass, download it as an MP3, or mute it to play along. It does not make sheet music or tabs. Free during Beta, no sign-in.",
  eyebrow: "BASS EXTRACTOR · LEARN BASS LINES · PLAY ALONG",
  h1: "Isolate the bass from a song — to learn it or play along",
  lead: "Bass lines are hard to hear in a full mix. Upload one song, listen to the bass on its own, and download it to loop in your own player. Mute it instead and you get a backing track with room for your bass.",
  cta: "Upload a song and isolate the bass",
  ctaNote: "Free during Beta, no sign-in",
  stepsTitle: "Three steps to the bass track",
  steps: [
    {
      title: "Upload a song",
      text: "Upload a song file you have (MP3, WAV, FLAC, M4A, up to 50MB). Works on a phone too.",
    },
    {
      title: "Split into 6 tracks",
      text: "AI splits the song into vocals, drums, bass, piano, strings and other instruments. It takes a few minutes depending on the length.",
    },
    {
      title: "Solo the bass and download",
      text: "Under 'Listen by track' on the result page, press S (solo) on the bass row to hear only the bass. Download it from the list as 'Bass · MP3'.",
    },
  ],
  whyTitle: "What you can do with it",
  why: [
    {
      title: "Learn the bass line",
      text: "Soloing the bass brings out notes buried under guitars and keys. Loop the bass MP3 and play along.",
    },
    {
      title: "A bassless practice track",
      text: "Press M (mute) on the bass row: vocals, drums, piano, strings and other instruments keep playing with a gap for you to fill.",
    },
    {
      title: "Bass and drums together",
      text: "Press S on both drums and bass to hear just the rhythm section and how the kick and bass lock together.",
    },
    {
      title: "Turn the others down",
      text: "Each track has its own volume, so you can keep everything on and lower the other instruments until the bass stands out.",
    },
  ],
  notes: [
    {
      title: "Hearing low notes",
      items: [
        "Phone and laptop speakers barely play bass. Use earphones or headphones.",
        "Find the notes with the bass soloed, then turn everything back on and check you are playing along correctly.",
        "The bass MP3 is exactly as long as the original, so it lines up when both start at 0:00 in an editor.",
      ],
    },
    {
      title: "When you need one file without bass",
      items: [
        "There is no button yet to download a bassless mix in one go. Download the vocals, drums, piano, strings and other MP3s and line them up from 0:00 in an editor, then export one file. The drumless track page explains the same method in detail.",
      ],
      link: { href: "/drum-mr", label: "How to combine tracks →" },
    },
    {
      title: "What it doesn't do, and limits",
      items: [
        "It does not make sheet music or tabs, and it doesn't name notes or chords. It only gives you the bass sound.",
        "Sounds in the same range, like a kick drum or low keys and synths, may leak into the bass track, and a little bass may remain in other tracks.",
        "Live, old or low-quality recordings may separate less cleanly.",
        "There is no tempo control or loop yet. Uploads and results are deleted after 24 hours.",
      ],
    },
  ],
  related: ["/drum-mr", "/stem", "/mr-meaning"],
  faqTitle: "Bass extractor FAQ",
  faq: [
    {
      q: "Does it make bass sheet music or tabs?",
      a: "No. It does not make sheet music, tabs or note names. It separates the bass sound so you can listen and download it as an MP3, and you transcribe it yourself.",
    },
    {
      q: "Can I download only the bass track?",
      a: "Yes. Press 'Bass · MP3' in the download list on the result page. Vocals, drums, piano, strings and other instruments can be downloaded separately too.",
    },
    {
      q: "Can I practise with everything except the bass?",
      a: "Yes. Press M (mute) on the bass row under 'Listen by track'. For a file, download the vocals, drums, piano, strings and other MP3s and combine them from 0:00 in an editor.",
    },
    {
      q: "The bass sounds very quiet. What can I do?",
      a: "Try earphones or headphones first; small speakers barely play low notes. Lower the other tracks in the mixer or solo the bass. There is no way to boost the bass above its original level.",
    },
    {
      q: "Why do I hear the kick drum in the bass track?",
      a: "Kick drums, low keys and synths share the bass range and can leak in a little. That is a limit of current AI separation. Listening to the drum track alongside helps tell them apart.",
    },
    {
      q: "Will the bass file line up with the original in my editor?",
      a: "Yes. All tracks are exactly as long as the original, so placing them at 0:00 keeps them in time.",
    },
  ],
  rights:
    "Only upload audio you have the right to use. Use the extracted tracks for personal practice, and do not post or share them. Clearing rights for public use, distribution or performance is your responsibility.",
  rightsLink: "Copyright",
  rightsHref: "/copyright",
  bottomTitle: "Hear the bass line on its own now",
};

export function bassExtractContent(lang: Lang): LandingPageContent {
  return lang === "en" ? EN : KO;
}
