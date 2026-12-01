> **SUPERSEDED (29 November 2026):** the plan below (pitch/brightness correction first) and the 'two registers' description are outdated. See `../2026-11-29-marathi-female-root-cause/README.md` for the root cause, what was deployed (candidate selection) and the open options.

# Marathi female tone change — findings and next steps (25 November 2026)

Status: **not fixed.** Marathi male, Hindi male/female and the within-sentence problem are fixed
(see README.md in this folder). Marathi female still changes tone at the join between its two long
generations in roughly a quarter to a half of long paragraphs. Pick up from "Plan for option 1" below.

## What is happening
- Marathi female (`Marathi (Female)`) is the only preset in `PARAGRAPH_SPEAKERS`
  (`tts_engine/orchestrator.py`): up to 160 units / 1000 characters per generation, 4096-token budget.
  The long test paragraph (261 units) is therefore two generations of 137 and 124 units, one join.
- For this voice the model draws one of **two pitch registers per generation**: about **242 Hz** or
  **226 Hz** (±3.7 Hz inside each register); the 226 Hz one is also brighter (spectral centre ~1480 Hz vs ~1350 Hz),
  a gap of about 1.2 semitones.
- Speaker-similarity (ECAPA) of two generations: ~0.8 in the same register, ~0.5 in different registers.
  In 16 independent generations of the two halves, the first half landed in the 242 Hz register 5 of 8 times
  and the second half in the 226 Hz register 6 of 8 times, so the join differs about half the time.
- Inside one generation the voice is steady (similarity 0.72–0.77 for the whole first generation).
  The change is at the join, from the start of the second generation.

## What was tried (all measured on 6–10 paragraphs per setup; see README.md for the table)
| Attempt | Result |
| --- | --- |
| Voice check + regenerate the second generation, 2 tries | 2 of 8 still dipped; ~equal to no check |
| Same, 4 tries | 2 of 10 dipped; 42% of sentences regenerated; 23% slower |
| Short generations + check (as for the other voices) | worse: 6 of 8 dipped; 25% regenerated; 23% slower |
| One random seed shared by all phrases of a request | no gain: 3 of 8 dipped |
| Lower temperature | no reliable gain (earlier test, short clips) |
| Reference-audio conditioning (anchor on first phrase) | rejected earlier by the user: wrong pronunciation (2026-10-15/pronunciation-rollback) |

A retry lands in the right register about half the time, so regenerating cannot reliably fix it. The check is
therefore **off** for Marathi female (`not approved_paragraph` in `astream`) because it cost 9–23% more generation
time without a measurable gain. Current behaviour for this voice = the approved long-generation mode.

## Plan for option 1: correct the register of the mismatched generation (not started)
Rough effort 2–3 hours. Constraints from the user: no added latency, voice quality and pronunciation intact.
1. Measure the exact correction (pitch ratio ≈ 242/226 and brightness/tilt) from the saved registers.
   Data: `tools/data/profiles_mrf.json`; recordings in `long-paragraphs*/`. Per-generation features:
   `/tmp`-style scripts are gone, rebuild with pYIN (librosa, in the STT venv) as in `tools/pitch_pyin.py`.
2. Offline test on saved audio with ffmpeg's `rubberband` filter (present on this machine; `pyrubberband` is not
   installed). Pass if the shifted generation scores ~0.8 speaker similarity to the other register and has no
   obvious artefacts. **Checkpoint: send corrected samples to the user before touching the service.**
3. If approved: in `_astream_one`, when the voice check at 3 s finds the second generation in the other register,
   run that generation through the shifter before sending (also in the streaming path, as `prepare_stream` already
   does for speed). First generation and matching generations untouched.
4. Tests, latency (first audio ~1.0 s and no playback gaps must hold), other voices unaffected.
Risks: shifted audio can sound metallic or thin; processing adds latency to the affected generation; it is the only
option that changes the sound of the voice, so it needs the user's explicit approval and listening.

Other open options: reference conditioning for this voice only (was rejected for pronunciation); accept the change.

## Useful facts for whoever continues
- Voice check code: `tts_engine/voice_match.py` (+ `voice_match_weights.npy`, rebuilt by `tools/make_voice_weights.py`),
  wired in `SvaraTTSOrchestrator._astream_one` / `_voice_differs`. Env: `VOICE_MATCH_RETRIES` (2, 0 = off),
  `VOICE_MATCH_THRESHOLD` (1.2).
- Measuring: speaker similarity of 4 s windows to the opening 9 s (below 0.5 = dip) with the speechbrain ECAPA model
  (cached under ~/.cache/huggingface; speechbrain is **not** installed in the project venv — it was installed into a
  scratch folder with `pip install --target`, plus scipy and `ruamel.yaml==0.17.40`). torchaudio pitch tracking gives octave
  errors; use pYIN. The 4 s similarity is noisy for this voice (normal speech sits at 0.5–0.8).
- Testing live: the service listens on 127.0.0.1:8088; the owner key in `.secrets` was revoked, so create a short-lived
  localhost key with `AccessStore.create_key(...)` (see `bootstrap_access.py`) and revoke it afterwards
  (`revoke_key`). Restart the service by sending SIGTERM to the uvicorn process (systemd restarts it, ~45 s).
  The audio decoder runs on the CPU, so heavy analysis while generating slows the measurements.
- Never use `pkill -f` / `pgrep -f` with a pattern that also appears in your own command line (it kills your shell).
- Nothing in this work is committed to git.
