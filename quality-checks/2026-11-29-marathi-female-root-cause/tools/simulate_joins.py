"""Chain independent sentence generations (measured single-sentence recordings) into virtual paragraphs and measure
the pitch and brightness step at each sentence join. Same sentences/order for every condition; only the random draw differs."""
import json, re, collections, os, numpy as np
rng = np.random.default_rng(1)
def load(v, tag):
    d = collections.defaultdict(list)
    for k, x in json.load(open(f'data/m-{v}-{tag}.json')).items():
        if x['f0']: d[int(re.search(r's(\d)_r', k)[1])].append((12*np.log2(x['f0']/200), x['centroid']))
    return [np.array(d[s]) for s in sorted(d)]
print(f'{"voice":10s} {"setting":8s} {"mean join step":>15s} {">=1.5 st":>9s} {">=2 st":>8s} {"p95 step":>9s} {"brightness step %":>18s}')
for v in ['hi_female', 'hi_male', 'en_female', 'en_male', 'mr_female', 'mr_male']:
    for tag, label in (('default', 'before'), ('lock36' if v != 'hi_female' else 'lock60', 'after')):
        f = f'data/m-{v}-{tag}.json'
        sents = load(v, tag); steps, bright = [], []
        for _ in range(20000):
            pick = [s[rng.integers(len(s))] for s in sents]
            for a, b in zip(pick, pick[1:]):
                steps.append(abs(a[0]-b[0])); bright.append(100*abs(b[1]/a[1]-1))
        s = np.array(steps)
        print(f'{v:10s} {label:8s} {s.mean():15.2f} {100*(s>=1.5).mean():8.1f}% {100*(s>=2).mean():7.1f}% {np.percentile(s,95):9.2f} {np.mean(bright):18.1f}')
