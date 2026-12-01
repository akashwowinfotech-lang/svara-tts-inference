import sys, glob, re, collections, pathlib, numpy as np
sys.path.insert(0, '.')
exec(open('tools/timing.py').read().split('for pat in sys.argv')[0])
D = {'default': 'sent-%s', 'lock12': 'lock12-%s', 'lock36': 'lock36-%s', 'lock60': 'lock60-%s', 't0': 't0-%s'}
print(f'{"voice":10s}', *[f'{k:>14s}' for k in D])
for v in ['hi_female', 'hi_male', 'en_female', 'en_male', 'mr_female', 'mr_male']:
    row = []
    for k, pat in D.items():
        d = 'data/' + (pat % v if k != 'default' or v != 'mr_female' else 'default')
        if k == 'default' and v == 'mr_female': d = 'data/default'
        fs = sorted(glob.glob(d + '/*.wav'))
        if not fs: row.append('-'); continue
        by = collections.defaultdict(list)
        for f in fs: by[re.search(r's(\d)_', f)[1]].append(stats(load(f)))
        m = np.mean([np.mean(x, 0) for x in by.values()], 0); row.append(f'p={m[3]:.2f}/sp={m[2]:.2f}')
    print(f'{v:10s}', *[f'{r:>14s}' for r in row])
print('p = seconds of pauses >=150 ms inside a sentence; sp = seconds of voiced speech; mean per sentence')
