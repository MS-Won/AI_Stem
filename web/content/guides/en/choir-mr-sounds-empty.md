> **In short**
>
> - A vocal remover deletes the slices it labels as voice. A choir shares wide areas with the band, so the band gets removed too.
> - That is why the track turns thin and quiet exactly where the choir sings. You need an extra step that puts the lost accompaniment back.
> - Ladida Lab restores only sound that was in the original recording. It cannot bring back what was never there.

If you have ever run a **song with a choir** — a worship song, an anthem, a musical theatre ensemble number — through a vocal remover, you have probably heard this:

- The solo verses sound fine.
- But **the moment the choir comes in, the accompaniment drops away and turns muffled.**
- Piano and strings flicker in and out, and the big climax ends up sounding hollow.

Rehearse with that track and the one part where you most need the band to hold the tempo and the pitch is the part where it disappears. Here is why it happens, and how to get a backing track that stays full through the choir sections.

## How a vocal remover works

Most vocal removers today use an AI source-separation model. The model slices the song into very short moments and narrow pitch bands, decides for each slice whether it is "voice" or "instrument", and removes the slices it labels as voice. What is left, stitched back together, is your backing track.

With a single lead singer this works well. One voice has a clear, narrow shape that is easy to tell apart from the instruments.

## Why choirs take the instruments with them

Choirs are different.

1. **The sound spreads out.** Dozens of singers at slightly different pitches and timings blur into a wide band instead of a single line, so the model removes a much wider area.
2. **It overlaps the band.** Choir passages are usually backed by strings, pads, organ or piano chords sustained in the same range. The choir and the accompaniment are sharing the same slices.
3. **The model treats shared slices as voice.** So when it removes the choir, it removes the accompaniment hiding in those slices too.

The vocals are gone, but the band has been shaved down with them: the level drops and the sound thins out exactly where the choir sings. This is less a bug in any one tool than a limit of the "remove the vocals" approach itself.

![Timeline diagram. In the original song, the voices spread much wider in the choir section than in the solo sections, while the band stays level. With the vocals removed only, the band in the choir section is cut away too, leaving a gap. After restoring the band, that gap is filled with accompaniment recovered from the original.](/guides/choir-mr-sounds-empty-1.en.svg)

## Keeping the backing track full

You need an extra step after removal: **finding the lost accompaniment and putting it back.** That is what [Ladida Lab](/en/voice-cut) is built for. It works in five steps.

1. **Separate the vocals**, combining the output of two open separation models.
2. **Find the choir sections**: the parts of the song where many voices overlap rather than a single soloist.
3. **Restore the accompaniment in those sections** from the original recording, recovering what was removed along with the voices.
4. **Match the level** so the track does not suddenly dip when the choir enters.
5. **Scan for leftover vocals** in the finished track and turn down only the spots where a voice remains.

![Flow diagram of Ladida Lab's five steps: separate the vocals, find the choir sections, restore the band from the original, match the level, turn down leftover vocals. Below, the rule: only sound that was in the original, and never louder than the original at any moment or pitch.](/guides/choir-mr-sounds-empty-2.en.svg)

> One rule matters most: **restoration only uses sound that was actually in the original recording.** Nothing is invented by a generative model, and the backing track is never allowed to be louder than the original at any moment or pitch. The result still sounds like the original arrangement, not a different one.

## Honest limits

- **It cannot bring back what was never there.** Where the choir completely covered the band, there is little left to recover.
- **Live recordings are harder.** Room echo and audience noise can make some passages sound choppy. Studio recordings work best.
- **A little vocal may remain.** Compare the original and the backing track on the result page, and if something sounds off, leave feedback with the timestamp. We use it directly to improve quality.

## Try it

1. On the [vocal remover page](/en/voice-cut), choose a song file (MP3, WAV, FLAC or M4A, up to 50 MB).
2. Press start and wait a few minutes.
3. On the result page, switch between the original and the backing track, and adjust the vocal and backing levels separately.
4. Download as WAV (16-bit) or MP3 (320 kbps).

During the Beta it is **free with no login**, and uploads and results are **deleted automatically after 24 hours.**

## Before you use it

> Please use the backing tracks you make **for personal practice**. Performing with them in public, publishing them in videos or selling them requires permission from the rights holder of the original song. See our [copyright notice](/en/copyright) for details.
