"""Is the voice decided early? Pitch/brightness of the first 1.5 s vs the rest, per repeat of one sentence,
after removing the sentence's own mean. Also cross-sentence consistency. usage: early.py DIRGLOB..."""
import sys, glob, re, collections, pathlib, numpy as np, librosa
def load(p):
    raw = pathlib.Path(p).read_bytes(); return np.frombuffer(raw[44:len(raw)//2*2], '<i2').astype(np.float32)/32768
def feat(x):
    y = librosa.resample(x, orig_sr=24000, target_sr=16000)
    f0, v, _ = librosa.pyin(y, fmin=70, fmax=400, sr=16000, frame_length=1024, hop_length=320)
    t = np.arange(len(f0))*0.02; ok = v & np.isfinite(f0)
    a, b = ok & (t < 3.0), ok & (t >= 3.0)
    if a.sum() < 40 or b.sum() < 40: return None
    return 12*np.log2(np.median(f0[a])/200), 12*np.log2(np.median(f0[b])/200)
for pat in sys.argv[1:]:
    by = collections.defaultdict(list)
    for f in sorted(glob.glob(pat+'/*.wav')):
        r = feat(load(f))
        if r: by[re.search(r's(\d)_', f)[1]].append(r)
    e, l, sm = [], [], []
    for s, r in by.items():
        r = np.array(r); e += list(r[:, 0]-r[:, 0].mean()); l += list(r[:, 1]-r[:, 1].mean()); sm.append(r.mean(0)[1])
    corr = np.corrcoef(e, l)[0, 1]
    print(f'{pat:28s} corr(first3s, rest)={corr:+.2f}  sd_first={np.std(e):.2f}st sd_rest={np.std(l):.2f}st  '
          f'sd_of_sentence_means(across sentences)={np.std(sm):.2f}st', flush=True)
