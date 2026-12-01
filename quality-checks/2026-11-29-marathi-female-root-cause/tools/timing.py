"""Leading silence, speech time (frames above gate) and internal pauses per recording; compare conditions."""
import sys, glob, re, collections, pathlib, numpy as np
def load(p):
    raw = pathlib.Path(p).read_bytes(); return np.frombuffer(raw[44:len(raw)//2*2], '<i2').astype(np.float32)/32768
def stats(x, sr=24000):
    fl = sr//100; n = len(x)//fl; rms = np.sqrt((x[:n*fl].reshape(n, fl)**2).mean(1))
    gate = max(.003, np.percentile(rms, 95)*.05); voiced = rms > gate
    idx = np.flatnonzero(voiced); lead = idx[0]*.01; trail = (n-1-idx[-1])*.01
    inner = voiced[idx[0]:idx[-1]+1]; pauses = 0; run = 0
    for v in inner:
        if not v: run += 1
        else:
            if run >= 15: pauses += run*.01
            run = 0
    return lead, trail, voiced.sum()*.01, pauses, n*.01
for pat in sys.argv[1:]:
    by = collections.defaultdict(list)
    for f in sorted(glob.glob(pat+'/*.wav')):
        by[re.search(r's(\d)_', f)[1]].append(stats(load(f)))
    m = np.mean([np.mean(v, 0) for v in by.values()], 0)
    print(f'{pat:26s} lead={m[0]:.2f}s trail={m[1]:.2f}s speech={m[2]:.2f}s long_pauses(>=150ms)={m[3]:.2f}s total={m[4]:.2f}s')
