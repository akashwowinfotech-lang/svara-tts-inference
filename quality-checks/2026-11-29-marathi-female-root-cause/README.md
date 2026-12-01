# Marathi voice changes — findings (29 Nov 2026)

**Status:** Hindi and English are fine. Marathi (female and male) still changes voice in some long paragraphs.

## Cause
The model picks a voice only from a text label ("Marathi (Female)"). Each generation re-draws it, and Marathi has two
clearly different voices. Same text, two draws sound like different voices: Marathi female 50%, Marathi male 16%,
Hindi male 4%, English male 0%. For some texts the model always lands in the other voice, so retries cannot fix those.
Likely reason (unproven): the Marathi labels are backed by more than one real voice in the training data.

## Results (paragraphs that change voice)
| | Before | Now |
| --- | --- | --- |
| Hindi, English (4 voices) | 0 of 12 | 0 of 12 |
| Marathi female | 5 of 10 | 3 of 9 (with 4 candidates) |
| Marathi male | 0 of 10 | 2 of 9 (new 90 s paragraph) |

## What was tried
- **Greedy opening** (first frames at temperature 0): made it worse, pauses got longer. Removed.
- **Reference-audio cloning:** model returns empty or runaway audio for Marathi. Our prompt matches the official one. Not usable.
- **Candidate selection** (4 openings in parallel, keep the closest to the first voice): Marathi female 5 of 10 -> 1 of 10
  in one test, 3 of 9 in the final check. No added latency. Code default edited but **not yet deployed**: run
  `deploy/safe-restart.sh`. Turn off with `VOICE_CANDIDATES=1`.

## Next options
1. Audio correction of a mismatched generation (needs listening approval first).
2. Re-split a phrase that fails all retries (untested).
3. LoRA fine-tune of one speaker per Marathi voice.

Details, tools and recordings: this folder. Measurement: `tools/timeline.py`. Listening pages: `listen3.html`.
