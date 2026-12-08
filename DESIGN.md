# Astral Age Sprint — "One Minute of Star Magic"

A 60-second vertical pilot for an 80s New Age space-magic fantasy series,
generated end to end by `generate_video.py` (Pillow + numpy + ffmpeg).
Every visual and every sound is synthesized by that program: no footage,
no stock art, no samples, no borrowed characters.

## Story in eight shots

1. **Arrival** — the hooded traveller stands under a rising golden sigil ring.
2. **Crystal Valley** — chrome pyramids and glowing crystal shards; the traveller walks.
3. **The Gate** — the traveller raises a staff; a rune circle blooms and sparks rise.
4. **Star Whale** — a dotted-light comet whale crosses the deep sky.
5. **Chrome Lotus** — a temple lotus opens and pours out light.
6. **The Gift** — close on the traveller holding a glowing crystal orb.
7. **Ascent** — floating steps climb toward a moon gate ringed with runes.
8. **Return** — back at the first clearing, twin rings complete; the traveller holds the orb.

The traveller appears in the first shot and returns in the last; the sheet
of 8 stills (`keyframes.jpg`, made with the exact commands from the brief)
is what `main.py` hands to the gate as `/output/entry.png`.

## Sound

A synthesized synthwave pad progression (Am add9 – Fmaj7 – Cmaj7 – G6)
with a pentatonic sparkle arpeggio and a soft sub pulse, written by the
same program and muxed as AAC.
