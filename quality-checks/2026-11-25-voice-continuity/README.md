# Voice continuity within a sentence — 25 November 2026

## Cause
The model draws a new voice (pitch, timbre) for every generation. The old splitter cut any
sentence over 60 spoken units / 200 characters at an arbitrary word, so one sentence became
two independent generations — heard as two voices. Hindi and Marathi words are long, so their
sentences reach the limit sooner; English reached it too (315-character test sentence, cut at 200).

## Change
- A sentence stays in one generation up to 125 units / 700 characters (about 30 s of speech),
  bounded by the context size. Sentences are still grouped up to the old 60-unit / 200-character
  limit. Explicit `chunk_size` and reference-voice requests keep their previous limits.
- A sentence over the limit is cut into even pieces after commas (or other pauses) — no tiny leftovers.
- Default token budget for presets 2048 → 3072 so a whole sentence cannot be truncated.
- Not changed: sampling (temperature 0.75), prompt format, speaker labels, no reference audio,
  decoding, loudness, speed, API paths. Reference-voice anchoring was tried earlier and rejected
  for pronunciation (see 2026-10-15/pronunciation-rollback) and is not used.

## Evidence (en/hi/mr, male and female, one long sentence each)
Pitch step across the former cut position (pYIN, 4 s before vs after), in semitones:

| | recordings | mean step | share ≥ 2 st | largest |
| --- | --- | --- | --- | --- |
| before (4 runs) | 24 | 1.46 | 29% | 6.3 |
| after, HTTP | 6 | 0.69 | 0% | 1.7 |
| after, streaming | 6 | 0.62 | 0% | 1.0 |

Examples before: hi_male 106→153 Hz, en_female 201→247 Hz. Speaker-embedding similarity across the
cut averaged 0.59 before and 0.73 after (a noisy measure: a single generation scores 0.5–0.8).
Lowering the temperature was tested and rejected: it did not reliably reduce voice variation
between generations (mr_female got worse).

Latency (median of 3, 8 voices): time to first audio on streaming paths unchanged (1.01–1.05 s);
total time −3.7% HTTP, −6.6% HTTP stream, −0.8% WebSocket. Audio is 1–3 s shorter (no pause at the cut).
No clipping; durations match the old output; longest generation 25.8 s of a 50 s budget.

## Limits
- Measured on en/hi/mr only. Other languages were not generated in this check.
- Sentences longer than 125 units are still cut (at pauses); sentence-to-sentence joins are still
  separate generations. Pitch and speaker-embedding scores are proxies; listening is the real test.
- Pronunciation was not machine-checked (the STT service needs its own credentials).

Files: `before-http/` (old code), `after-http/`, `after-ws/` (streaming path used by the playground),
`latency-*.json`, `tools/` (set SPEECH_API_KEY to rerun).

## Long paragraphs (Hindi, Marathi; `long-paragraphs/http`, `long-paragraphs/ws`)
Seven-sentence paragraphs (~650 characters, ~260 units). Each sentence is whole, but sentences are
still separate generations (6–7 per paragraph). 50–58 s of audio, 0.19–0.23 s/unit (same as the
short clips, so no runaway or repeated speech), no clipping.
Pitch step at the sentence joins (pYIN): mean 1.2–1.5 st, largest 4.4 st (mr_female, streaming).
A single generation measures about 0.65 st at the same kind of position, so joins between sentences
can still sound like a small voice change. Not addressed by this fix.

## Voice changes between sentences (added after the Marathi male report)
**Cause.** Every separate generation picks its voice again, and about 1 in 10 comes out clearly different.
In 3 of 6 Marathi male paragraphs the last 17 s were a different-sounding voice (similarity to the opening
0.24–0.42, normal 0.7–0.8).

**Change.** Native presets only, from the second phrase on: after ~3 s of a phrase its voice profile
(48-band average spectrum, weighted by how much a voice normally varies between sentences:
`voice_match.py`, `voice_match_weights.npy`) is compared with the first phrase. If it differs, the phrase is
generated again (up to 2 times) before any of its audio is sent. First phrase untouched; prompts, sampling,
pronunciation untouched; no reference audio. `VOICE_MATCH_RETRIES=0` turns it off; `VOICE_MATCH_THRESHOLD` (1.2).
Measured on recordings not used for the weights: accuracy 0.998, catches 98% of different-sounding windows at
2% false alarms (a plain spectrum distance caught 65% at 5%).

| voice (paragraph, streaming) | recordings with a dip below 0.5 similarity | note |
| --- | --- | --- |
| Marathi male, no check | 3 of 6 (worst 0.27) | |
| Marathi male, check | 0 of 8, then 1 of 10 (one 0.25) | first audio 1.0 s, no playback gaps |
| Hindi male and female, check | 0 of 10 | |
| Marathi female | 2 of 6 without check, 2 of 8 with | check turned off for this voice |

**Marathi female is not fixed.** It uses very long generations (up to 160 units). Its model draws one of two
voice registers per generation: about 242 Hz or 226 Hz (spread ±3.7 Hz inside each; the lower one is also
brighter). Two independent generations in different registers score about 0.5 similarity, in the same
register about 0.8. The two halves of the test paragraph land in the same register only about half the time.
Tried, none usable:
- retry at the join: a retry lands in the right register about half the time; 2 retries 2/8 recordings still
  dipped, 4 retries 2/10, with 35–42% of sentences regenerated and 9–23% more generation time;
- short generations with the check (as for the other voices): worse, 6 of 8 recordings dipped, 25% regenerated,
  23% slower;
- one random seed shared by all phrases of a request: no gain (3 of 8 dipped, 35% regenerated).
Left as it was (approved long-generation mode, no check). Open options: pitch/brightness correction of the
mismatched generation (changes the audio slightly), reference-audio conditioning for this voice (rejected earlier
for pronunciation), or accepting the occasional change.

Files: `long-paragraphs-comparison/before-voice-check` (whole sentences, no check) and `after-final` (final
code), each with `http/` and `ws/` for hi/mr male/female. `long-paragraphs/` and
`long-paragraphs-before-voice-check/` (earlier copies) were deleted on 29 November 2026. `tools/make_voice_weights.py` rebuilds the weights.
