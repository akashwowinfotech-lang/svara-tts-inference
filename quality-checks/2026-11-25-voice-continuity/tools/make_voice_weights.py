"""Rebuild tts_engine/voice_match_weights.npy from the saved window profiles.
usage: make_voice_weights.py   (run from the repository root)
Input: tools/data/profiles_*.json — per recording, the 48-band voice profile of 3 s windows,
the profile of the first 9 s (reference) and the speaker-model similarity of each window.
Windows from the first 28 s with similarity >= 0.65 are 'same voice' examples; the weights are the
inverse covariance of their difference from the reference (ridge 10%)."""
import json, pathlib, numpy as np
here = pathlib.Path(__file__).parent / 'data'
files = {}
for name in ('profiles_mrf.json', 'profiles_other.json'):
    files.update(json.load(open(here / name)))
rows = []
for d in files.values():
    ref = np.array(d['ref'])
    for p, s, t in zip(d['profiles'], d['sim'], d['t']):
        if p is not None and t < 28 and s >= 0.65:
            rows.append(np.array(p) - ref)
cov = np.cov(np.vstack(rows).T)
cov += np.eye(len(cov)) * np.trace(cov) / len(cov) * 0.1
np.save('tts_engine/voice_match_weights.npy', np.linalg.inv(cov).astype('float32'))
print('examples', len(rows))
