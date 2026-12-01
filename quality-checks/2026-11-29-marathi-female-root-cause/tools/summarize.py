"""Spread of per-generation pitch/brightness across repeats of the SAME sentence, per voice."""
import json, re, glob, collections, numpy as np, os
rows = []
for f in sorted(glob.glob(os.environ.get('PAT','data/m-*-default.json'))):
    v = os.path.basename(f)[2:].rsplit('-',1)[0]; d = json.load(open(f)); by = collections.defaultdict(list)
    for k, x in d.items():
        if x['f0']: by[re.search(r's(\d)_r', k)[1]].append((x['f0'], x['centroid']))
    rng, pair, cen, dev = [], [], [], []
    for s, r in by.items():
        f0 = np.array([a for a, _ in r]); c = np.array([b for _, b in r])
        st = 12*np.log2(f0/np.median(f0)); rng.append(st.max()-st.min())
        dev += list(st); cen += list(100*(c/np.median(c)-1))
        pair += [abs(12*np.log2(f0[i]/f0[j])) for i in range(len(f0)) for j in range(i+1, len(f0))]
    print(f'{v:10s} n={sum(len(r) for r in by.values()):3d} sd_pitch={np.std(dev):.2f}st  mean_range_6repeats={np.mean(rng):.2f}st  '
          f'pairs>=1st={100*np.mean(np.array(pair)>=1):.0f}%  pairs>=2st={100*np.mean(np.array(pair)>=2):.0f}%  sd_bright={np.std(cen):.1f}%')
