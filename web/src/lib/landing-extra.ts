// 검색용 페이지 보강(2026-12-12). 구글이 12개 페이지를 "크롤링됨 - 현재 색인 미생성"으로 둔 뒤,
// 같은 틀에 단어만 바뀐 페이지로 보이지 않도록 페이지마다 그 주제에만 있는 절과 질문을 덧붙인다.
// 제품 기능은 실제 흐름만 쓴다(자르기·페이드·빠르기 조절·파트별 분리·악보 없음, 키 −6~+6반음, 5트랙, 24시간 삭제).
import type { Lang } from "@/lib/i18n";
import type { Faq, LandingNote } from "@/lib/landing-page";

export type LandingExtra = { notes: LandingNote[]; faq: Faq[] };

/** 페이지 내용을 마지막으로 크게 고친 날(화면·구조화 데이터·sitemap에 같이 쓴다). */
export const LANDING_UPDATED = "2026-12-12";

const WEDDING: Record<Lang, LandingExtra> = {
  ko: {
    notes: [
      {
        title: "축가 곡 고를 때 미리 볼 것",
        items: [
          "길이: 축가는 보통 한 곡을 다 부르지 않고 1절과 후렴 정도로 마칩니다. 어디서 끝낼지 먼저 정하고, MR에서 그 지점이 몇 분 몇 초인지 적어 두세요.",
          "음역: 가장 높은 음과 가장 낮은 음을 둘 다 확인하세요. 높은 음이 버거우면 키를 낮추면 되지만, 낮추면 가장 낮은 음이 너무 낮아질 수 있습니다.",
          "듀엣 곡: 원곡이 남녀 듀엣이면 두 사람의 키 차이가 이미 편곡에 들어가 있습니다. 한 사람에게 맞춰 키를 바꾸면 다른 사람 파트도 같이 움직이니 둘이 함께 들어 보고 정하세요.",
          "분위기: 식장 스피커는 낮은 소리가 뭉개지기 쉽습니다. 베이스가 강한 곡은 리허설에서 가사가 잘 들리는지 꼭 확인하세요.",
        ],
      },
      {
        title: "결혼식까지 준비 일정 예시",
        items: [
          "4주 전: 곡 확정, 공식 MR 찾기. 없으면 원곡으로 MR을 만들어 키 후보 2~3개를 들어 봅니다.",
          "2~3주 전: 키 확정, 그 MR 하나로만 연습. 휴대폰으로 연습을 녹음해 들어 보면 박자와 음정을 바로 고칠 수 있어요.",
          "1주 전: 식장에 파일 형식과 전달 방법(USB·이메일·현장 전달)을 묻고 파일을 보냅니다.",
          "전날: USB와 휴대폰에 파일이 있는지, 끝까지 재생되는지 한 번 더 확인합니다.",
          "당일: 리허설에서 첫 소절 신호와 끝나는 지점을 음향 담당과 맞춥니다.",
        ],
      },
    ],
    faq: [
      {
        q: "축가는 몇 분 정도가 적당한가요?",
        a: "정해진 길이는 없지만 보통 3~4분 안쪽으로 1절과 후렴까지 부르는 경우가 많습니다. 식순은 식장·사회자와 맞추세요. Ladida Lab은 MR 길이를 자르지 않으니, 끝낼 지점을 음향 담당에게 알려 그때 소리를 줄여 달라고 하면 됩니다.",
      },
      {
        q: "1절만 부르고 싶은데 MR을 짧게 만들 수 있나요?",
        a: "자르기 기능은 아직 없습니다. 받은 MR을 무료 편집 프로그램에서 원하는 지점까지 잘라 쓰거나, 식장 음향 담당에게 끝낼 시간(분·초)을 알려 줄여 달라고 하세요.",
      },
    ],
  },
  en: {
    notes: [
      {
        title: "Before you pick the song",
        items: [
          "Length: a wedding song is often sung through the first verse and chorus rather than in full. Decide where you will stop and note the minute and second in the backing track.",
          "Range: check both your highest and lowest notes. Lowering the key fixes high notes but can push the lowest ones too low.",
          "Duets: if the original is a duet, the gap between the two voices is already built into the arrangement. Changing the key for one singer moves the other part too, so decide together.",
          "Venue sound: venue speakers often blur low frequencies. With bass-heavy songs, check at the rehearsal that the words still come through.",
        ],
      },
      {
        title: "A sample timeline to the wedding",
        items: [
          "Four weeks out: settle the song and look for an official instrumental. If there is none, make one from the original and try two or three keys.",
          "Two to three weeks out: settle the key and practise with that one track only. Record yourself on your phone to catch timing and pitch.",
          "One week out: ask the venue which format they play and how to send it (USB, email, on the day), then send it.",
          "The day before: check the file is on both the USB stick and your phone and plays to the end.",
          "On the day: at the rehearsal, agree the cue for your first line and where the track stops.",
        ],
      },
    ],
    faq: [
      {
        q: "How long should a wedding song be?",
        a: "There's no fixed length, but many people sing three to four minutes, through the first verse and chorus. Agree the running order with the venue. Ladida Lab doesn't trim tracks, so tell the sound person where to fade out.",
      },
      {
        q: "Can I make the backing track shorter so I only sing one verse?",
        a: "There's no trimming yet. Cut the downloaded track in a free audio editor, or give the venue's sound person the time (minutes and seconds) to fade it out.",
      },
    ],
  },
};

const MEANING: Record<Lang, LandingExtra> = {
  ko: {
    notes: [
      {
        title: "이럴 땐 어떤 파일이 필요할까",
        items: [
          "노래 연습·노래방·축가: 보컬만 지운 MR. 반주 악기는 모두 남아 있어야 합니다. 결혼식 축가라면 [축가 MR 만들기](/wedding-mr)에 준비 순서를 정리했어요.",
          "방송·공연에서 목소리를 함께 재생해야 할 때: AR(원곡) 또는 가이드 보컬이 섞인 MR.",
          "악기 연습(드럼·베이스): 그 악기만 뺀 파일이나 그 악기만 있는 파일. 이럴 땐 Stem(악기별 트랙)으로 나눕니다. 드럼 연습용은 [드럼 MR 만들기](/drum-mr)를 보세요.",
          "합창단 파트 연습: 소프라노·알토·테너·베이스 파트별 연습 음원. 이것은 MR과 다른 자료라 따로 구해야 합니다(Ladida Lab은 파트별로 나누지 않습니다). 성가대·찬양대 전체 반주가 필요하다면 [성가 MR 만들기](/hymn-mr)를 참고하세요.",
        ],
      },
      {
        title: "함께 자주 나오는 용어",
        items: [
          "가이드 보컬: 부를 사람이 따라 부르기 쉽게 멜로디를 작게 넣어 둔 녹음. MR에 가이드가 섞여 있으면 공연에서 목소리가 두 겹으로 들립니다.",
          "원키 MR: 원곡과 같은 높이의 MR. 키를 바꾼 MR은 보통 '+2', '-3'처럼 반음 수로 표시합니다.",
          "반주(accompaniment): 노래를 받쳐 주는 악기 소리 전체. MR과 거의 같은 뜻으로 쓰입니다.",
          "멀티트랙: 녹음할 때 악기마다 따로 남긴 원본 트랙. 제작자만 가지고 있어 일반적으로 구하기 어렵고, 그래서 완성곡을 다시 나누는 Stem 분리가 쓰입니다.",
          "클릭 트랙: 연주자 귀에만 들리는 박자 소리. 찬양팀·밴드 공연에서 MR과 함께 씁니다.",
        ],
      },
    ],
    faq: [
      {
        q: "가이드 보컬이 들어간 MR은 무엇인가요?",
        a: "부를 사람이 따라 하기 쉽게 멜로디를 작은 목소리로 남겨 둔 MR입니다. 연습할 때는 편하지만, 공연에서 재생하면 내 목소리와 겹쳐 들리니 공연용으로는 가이드 없는 MR을 쓰세요.",
      },
      {
        q: "원키 MR은 무슨 뜻인가요?",
        a: "원곡과 같은 높이의 MR입니다. 부르기 편하게 높이를 바꾼 것은 '키 변경 MR'이라고 하고, 보통 반음 수로 '+2', '-3'처럼 표시합니다.",
      },
    ],
  },
  en: {
    notes: [
      {
        title: "Which file do you actually need?",
        items: [
          "Singing practice, karaoke, a wedding song: a backing track with only the vocals removed. Every instrument should still be there. For a wedding, see [wedding song backing tracks](/wedding-mr) for a step-by-step plan.",
          "Broadcast or a show where the voice must play too: the full song (AR) or a backing track with a guide vocal.",
          "Instrument practice (drums, bass): a file without that instrument, or with only that instrument. That is what stem separation is for. For drummers, see [drumless backing tracks](/drum-mr).",
          "Choir part practice: rehearsal tracks for soprano, alto, tenor and bass. These are a different thing from a backing track and need to be found separately (Ladida Lab doesn't split voice parts). If your choir needs the full accompaniment, see [hymn backing tracks](/hymn-mr).",
        ],
      },
      {
        title: "Related terms you'll run into",
        items: [
          "Guide vocal: a quiet melody line left in a track to help the singer. If a backing track has one, you'll hear two voices on stage.",
          "Original key: a track at the same pitch as the original song. Key-changed tracks are usually labelled in semitones, such as +2 or −3.",
          "Accompaniment: everything that supports the singer. Used almost interchangeably with backing track.",
          "Multitrack: the separate recordings of each instrument made in the studio. Only the producers have them, which is why separating a finished mix into stems is common.",
          "Click track: a metronome only the players hear, used alongside backing tracks by bands and worship teams.",
        ],
      },
    ],
    faq: [
      {
        q: "What is a backing track with a guide vocal?",
        a: "A track that keeps a quiet melody line so the singer can follow it. Handy for practice, but on stage it doubles your voice, so use a track without the guide for performing.",
      },
      {
        q: "What does 'original key' mean for a backing track?",
        a: "The track is at the same pitch as the original song. A key-changed track is usually labelled with the number of semitones, such as +2 or −3.",
      },
    ],
  },
};

const HYMN: Record<Lang, LandingExtra> = {
  ko: {
    notes: [
      {
        title: "성가대 연습에 MR을 쓰는 방법",
        items: [
          "반주자가 없는 날: 성가 MR을 재생하고 전체가 맞춰 부르면 박자와 음정을 함께 잡을 수 있습니다.",
          "개인 연습: 결과 화면에서 목소리 트랙을 같이 받아 두면, 원곡 목소리를 들으며 익힌 뒤 MR로 혼자 불러 보는 순서로 연습할 수 있어요.",
          "템포는 녹음 그대로입니다. 실제 미사·예배에서 반주자가 다르게 연주하면 그 빠르기에 맞춰 부르는 연습도 따로 해 두세요.",
          "회중이 함께 부르는 곡이라면 키를 1~2반음 낮춰 보고 성가대와 회중 모두 편한 높이를 고르세요.",
        ],
      },
      {
        title: "직접 녹음한 성가로 MR을 만들 때",
        items: [
          "울림이 큰 성당에서는 녹음기를 성가대와 반주 악기 사이, 너무 멀지 않은 곳에 두면 목소리와 반주가 덜 뭉개집니다.",
          "휴대폰으로 녹음해도 되지만 바람 소리·박수·말소리가 적은 부분을 골라 올리세요.",
          "오르간·피아노 반주가 함께 녹음돼 있어야 MR에 반주가 남습니다. 무반주로 부른 녹음은 목소리를 지우면 거의 비어 있게 됩니다.",
          "녹음에 나오는 사람들에게 녹음과 연습용 사용을 미리 알리고 동의를 받아 두세요.",
        ],
      },
    ],
    faq: [
      {
        q: "오르간 반주만 있는 성가도 MR로 만들 수 있나요?",
        a: "네. 오르간·피아노 반주와 목소리가 함께 녹음된 파일이면 목소리를 지우고 반주를 남깁니다. 울림이 큰 녹음은 목소리가 조금 남을 수 있어 결과 화면에 그 구간을 표시합니다.",
      },
      {
        q: "무반주(아카펠라) 성가도 되나요?",
        a: "무반주 녹음은 목소리를 지우면 남는 반주가 없어 MR로 쓰기 어렵습니다. 대신 목소리 트랙은 깨끗하게 받을 수 있어 파트를 익히는 데 쓸 수 있어요.",
      },
    ],
  },
  en: {
    notes: [
      {
        title: "Using a backing track in choir rehearsal",
        items: [
          "When the accompanist is away: play the track and sing together to hold the tempo and pitch.",
          "Personal practice: download the voice track too. Learn the line with the voices, then sing alone over the backing track.",
          "The tempo is the recording's tempo. If your accompanist plays it differently at Mass or the service, practise at that speed too.",
          "For hymns the congregation sings, try lowering the key one or two semitones and pick a pitch that suits both choir and congregation.",
        ],
      },
      {
        title: "Making one from your own recording",
        items: [
          "In a reverberant church, put the recorder between the choir and the instruments and not too far away, so voices and accompaniment blur less.",
          "A phone recording is fine, but choose a take with little wind, applause or talking.",
          "The organ or piano must be on the recording for anything to remain once the voices are removed. An unaccompanied recording leaves almost nothing.",
          "Tell the people on the recording how it will be used for rehearsal and get their agreement first.",
        ],
      },
    ],
    faq: [
      {
        q: "Can I make a backing track from a hymn with only organ accompaniment?",
        a: "Yes. If the organ or piano was recorded along with the singing, the voices are removed and the accompaniment stays. Reverberant recordings may keep a little voice, and the result page marks those spots.",
      },
      {
        q: "Does it work for unaccompanied (a cappella) hymns?",
        a: "Not as a backing track: with the voices removed there is no accompaniment left. You can still get a clean voice track to learn the parts.",
      },
    ],
  },
};

const BASS: Record<Lang, LandingExtra> = {
  ko: {
    notes: [
      {
        title: "베이스 라인 카피하는 순서",
        items: [
          "먼저 베이스를 솔로로 두고 곡 전체를 한 번 들으며 반복되는 구간(벌스·후렴)을 나눕니다. 반복 구간 하나만 익히면 곡의 절반이 끝나는 경우가 많아요.",
          "음 하나하나보다 코드가 바뀌는 첫 박의 음(대개 루트)을 먼저 찾고, 그다음 사이를 잇는 음을 채웁니다.",
          "리듬은 드럼과 같이 들어야 정확합니다. 베이스와 드럼만 켜 두고 킥드럼과 맞물리는 박을 확인하세요.",
          "다 익혔으면 베이스를 끄고 나머지 트랙에 맞춰 쳐 보세요. 원곡과 같은 자리에 소리가 비어 있어 바로 틀린 곳이 들립니다.",
        ],
      },
      {
        title: "베이스 소리 종류별로 알아 둘 것",
        items: [
          "일렉 베이스: 가장 흔한 경우로, 소리가 분명해서 잘 나뉘는 편입니다.",
          "신스 베이스·808: 킥드럼과 음역·소리가 겹쳐 드럼 트랙과 섞이기 쉽습니다. 드럼 트랙도 함께 들어 보세요.",
          "콘트라베이스(재즈·클래식): 울림이 많아 다른 트랙에 조금 남거나 작게 들릴 수 있습니다.",
          "피아노 왼손이 베이스 역할을 하는 곡은 그 음이 피아노 트랙에 들어갈 수 있습니다.",
        ],
      },
    ],
    faq: [
      {
        q: "신스 베이스나 808도 따로 뽑히나요?",
        a: "뽑히지만 킥드럼과 소리가 겹쳐 드럼 트랙과 서로 조금씩 섞일 수 있습니다. 베이스 트랙과 드럼 트랙을 함께 들어 보고 필요한 쪽을 쓰세요.",
      },
      {
        q: "베이스 라인을 익히는 가장 빠른 방법은 무엇인가요?",
        a: "베이스를 솔로로 두고 반복 구간을 나눈 뒤, 코드가 바뀌는 첫 박의 음부터 찾으세요. 다 익히면 베이스를 끄고 나머지 트랙에 맞춰 쳐 보며 확인합니다.",
      },
    ],
  },
  en: {
    notes: [
      {
        title: "A routine for learning a bass line",
        items: [
          "Solo the bass and listen through once, marking the sections that repeat (verse, chorus). Learning one repeating section often covers half the song.",
          "Find the note on the first beat of each chord change (usually the root) before the notes in between.",
          "Rhythm is clearest with the drums. Play bass and drums together and check which beats lock with the kick.",
          "Once you have it, mute the bass and play along with the rest. The gap is exactly where your part goes, so mistakes stand out.",
        ],
      },
      {
        title: "What to expect by bass sound",
        items: [
          "Electric bass: the most common case, and usually separates cleanly.",
          "Synth bass and 808s: they share range and attack with the kick drum, so they can bleed into the drum track. Listen to the drum track too.",
          "Upright bass (jazz, classical): lots of resonance, so it may sound quieter or leave a little in other tracks.",
          "When a piano's left hand carries the bass line, those notes may land in the piano track.",
        ],
      },
    ],
    faq: [
      {
        q: "Does it separate synth bass and 808s?",
        a: "Yes, but they overlap with the kick drum and the two tracks may share a little of each other. Listen to both the bass and drum tracks and use whichever you need.",
      },
      {
        q: "What's the quickest way to learn a bass line?",
        a: "Solo the bass, mark the repeating sections, and find the note on the first beat of each chord change first. Then mute the bass and play along with the rest to check.",
      },
    ],
  },
};

const DRUM: Record<Lang, LandingExtra> = {
  ko: {
    notes: [
      {
        title: "드럼리스 MR로 연습하는 순서",
        items: [
          "원곡을 끝까지 들으며 구간(인트로·벌스·후렴·브리지)과 필인 위치를 적어 둡니다.",
          "드럼을 솔로로 두고 구간마다 기본 패턴과 필인을 익힙니다. 하이햇·심벌처럼 작은 소리도 솔로에서 더 잘 들려요.",
          "드럼을 끄고 나머지 트랙에 맞춰 칩니다. 원곡 드럼이 빠진 자리라 내 연주가 박자에서 벗어나면 바로 들립니다.",
          "연습을 녹음해 원곡과 비교하면 서두르거나 끌리는 곳을 찾기 쉽습니다.",
        ],
      },
      {
        title: "전자드럼·이어폰으로 연습할 때",
        items: [
          "전자드럼 모듈에 AUX(외부 입력) 단자가 있으면 휴대폰이나 컴퓨터를 연결해 MR과 드럼 소리를 한 헤드폰으로 들을 수 있습니다.",
          "블루투스 이어폰은 소리가 조금 늦게 들려 박자가 밀린 것처럼 느껴질 수 있어요. 가능하면 유선 헤드폰을 쓰세요.",
          "어쿠스틱 드럼은 소리가 커서 이어폰만으로는 MR이 묻힙니다. 소리를 막아 주는 헤드폰이 편합니다.",
        ],
      },
    ],
    faq: [
      {
        q: "블루투스 이어폰으로 들으면 박자가 밀려요.",
        a: "블루투스는 소리가 조금 늦게 전달돼서 드럼을 치는 손과 MR이 어긋나게 느껴질 수 있습니다. 연습할 때는 유선 헤드폰이나 전자드럼 모듈의 헤드폰 단자를 쓰세요.",
      },
      {
        q: "전자드럼에 MR을 연결하려면 어떻게 하나요?",
        a: "모듈에 AUX(외부 입력) 단자가 있으면 휴대폰·컴퓨터를 케이블로 연결하세요. 결과 화면에서 드럼을 끄고 재생하면 MR과 내 드럼 소리를 한 헤드폰으로 함께 들을 수 있습니다.",
      },
    ],
  },
  en: {
    notes: [
      {
        title: "A practice routine with a drumless track",
        items: [
          "Listen to the original through and note the sections (intro, verse, chorus, bridge) and where the fills are.",
          "Solo the drums and learn the groove and fills for each section. Hi-hats and cymbals are easier to hear soloed.",
          "Mute the drums and play along with the rest. Your part fills the gap, so drifting off the beat is obvious.",
          "Record yourself and compare with the original to spot where you rush or drag.",
        ],
      },
      {
        title: "Practising on an e-kit or with earphones",
        items: [
          "If your drum module has an AUX input, connect your phone or computer and hear the track and your kit in one pair of headphones.",
          "Bluetooth earphones add a small delay that can make you feel behind the beat. Use wired headphones if you can.",
          "An acoustic kit is loud enough to bury the track in plain earphones. Isolating headphones help.",
        ],
      },
    ],
    faq: [
      {
        q: "With Bluetooth earphones the track feels late. Why?",
        a: "Bluetooth adds a small delay, so your hands and the track can feel out of step. Use wired headphones or the headphone jack on your drum module for practice.",
      },
      {
        q: "How do I play the track through my electronic drum kit?",
        a: "If the module has an AUX input, connect your phone or computer with a cable. Mute the drums on the result page and play: you'll hear the track and your kit in the same headphones.",
      },
    ],
  },
};

const KEY: Record<Lang, LandingExtra> = {
  ko: {
    notes: [
      {
        title: "내게 맞는 키 찾는 법",
        items: [
          "원키 MR로 곡에서 가장 높은 소절을 불러 봅니다. 목을 조이거나 소리가 갈라지면 1반음씩 내려 가며 다시 불러 보세요.",
          "편해진 키에서 가장 낮은 소절도 불러 봅니다. 낮은 음이 너무 작게 나오면 그 사이에서 타협하는 키를 고릅니다.",
          "아침보다 저녁에, 연습 초반보다 몸이 풀린 뒤에 목소리가 잘 나옵니다. 실제로 부를 시간대와 비슷한 때에 골라 보세요.",
          "후보 키 2~3개를 만들어 휴대폰으로 녹음해 들어 보면, 부를 때와 들을 때 느낌이 다른 것까지 확인할 수 있습니다.",
        ],
      },
      {
        title: "키를 바꾼 MR을 쓸 때 함께 챙길 것",
        items: [
          "악보를 쓰는 합창단·찬양팀이라면 같은 반음 수만큼 악보도 조옮김해야 합니다. MR만 바꾸고 악보를 그대로 두면 반주자와 부르는 사람이 서로 다른 키로 움직입니다.",
          "노래방에서 말하는 '1키'는 보통 반음 하나입니다. '2키 낮춤'은 −2반음으로 고르면 됩니다.",
          "같은 곡이라도 행사마다 부르는 사람이 다르면 키를 따로 만들어 파일 이름에 '+2', '-3'처럼 적어 두세요.",
        ],
      },
    ],
    faq: [
      {
        q: "노래방의 '1키'는 몇 반음인가요?",
        a: "보통 반음 하나를 1키라고 합니다. 노래방에서 2키 낮춰 부르던 곡이라면 결과 화면 '키 바꾸기'에서 −2를 고르면 비슷한 높이가 됩니다.",
      },
      {
        q: "MR 키를 바꾸면 악보도 바꿔야 하나요?",
        a: "반주자나 합창단이 악보를 함께 쓴다면 네. 같은 반음 수만큼 악보를 조옮김해야 MR과 맞습니다. 혼자 MR에 맞춰 부른다면 악보 없이도 됩니다.",
      },
    ],
  },
  en: {
    notes: [
      {
        title: "Finding the right key for your voice",
        items: [
          "Sing the highest phrase of the song over the original-key track. If you strain or crack, go down one semitone at a time and try again.",
          "In the key that feels easy, sing the lowest phrase too. If it gets too quiet, pick a key in between.",
          "Voices sit better in the evening and after warming up. Choose at a time of day close to when you'll actually sing.",
          "Make two or three candidate keys and record yourself on your phone. How it feels and how it sounds aren't always the same.",
        ],
      },
      {
        title: "When you use a key-changed track",
        items: [
          "Choirs and worship teams reading sheet music need to transpose the music by the same number of semitones. Otherwise players and singers end up in different keys.",
          "Karaoke 'keys' usually mean semitones, so 'two keys down' is −2.",
          "If different people sing the same song at different events, make a separate key for each and put the shift in the file name, such as +2 or −3.",
        ],
      },
    ],
    faq: [
      {
        q: "How many semitones is one karaoke 'key'?",
        a: "Usually one. If you sing a song two keys down at karaoke, choose −2 under 'Change key' on the result page for about the same pitch.",
      },
      {
        q: "If I change the key of the backing track, do I need to change the sheet music?",
        a: "If an accompanist or choir reads from it, yes: transpose the music by the same number of semitones. If you're singing alone over the track, you don't need it.",
      },
    ],
  },
};

/** 페이지 키(LandingKey) → 덧붙임. 저작권 Q&A는 처음부터 고유 내용이라 없음. */
export const LANDING_EXTRA: Record<string, Record<Lang, LandingExtra>> = {
  weddingMr: WEDDING,
  mrMeaning: MEANING,
  hymnMr: HYMN,
  bassExtract: BASS,
  drumMr: DRUM,
  mrKey: KEY,
};
