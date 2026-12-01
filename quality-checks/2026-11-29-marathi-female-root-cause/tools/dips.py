"""Summarise voice timelines: a 'change' = two or more consecutive windows below 0.5 similarity to the opening (about 4+ s)."""
import sys, json, re, collections
d = json.load(open(sys.argv[1])); by = collections.defaultdict(list)
for f, rows in d.items():
    v = re.search(r'(mr_male|mr_female)', f)[1]; sims = [s for _, s in rows]; ts = [t for t, _ in rows]
    run = 0; first = None; worst = min(sims)
    for t, s in rows:
        run = run + 1 if s < 0.5 else 0
        if run >= 2 and first is None: first = t - 2
    by[v].append((f.split('/')[-1], worst, first))
for v, items in by.items():
    bad = [i for i in items if i[2] is not None]
    print(f'{v}: {len(bad)} of {len(items)} paragraphs change voice (lowest similarity per paragraph: ' + ' '.join(f'{w:.2f}' for _, w, _ in items) + ')')
    for n, w, t in bad: print(f'    {n}: first drop about {t:.0f} s, lowest {w:.2f}')
