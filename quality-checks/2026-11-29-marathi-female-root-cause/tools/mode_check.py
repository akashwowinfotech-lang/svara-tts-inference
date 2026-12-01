"""Do generations of the SAME sentence fall into distinct voice modes, and does the production voice check see them?
Pairs of repeats (same text), first 3 s. Ground truth: ECAPA speaker similarity. usage: mode_check.py DIR..."""
import sys, glob, re, itertools, pathlib, collections, numpy as np, torch, torchaudio
sys.path.insert(0, '/home/wowbharat/WOWBHARAT/TTS/upstream-svara')
from speechbrain.inference.speaker import EncoderClassifier
from tts_engine.voice_match import VoiceMatcher
torch.set_num_threads(4)
m = EncoderClassifier.from_hparams(source='speechbrain/spkrec-ecapa-voxceleb', run_opts={'device': 'cpu'},
        savedir=str(next(pathlib.Path('/tmp/claude-1000').glob('*/*/scratchpad/sbpkgs/ecapa'))))
def load(p):
    raw = pathlib.Path(p).read_bytes(); return np.frombuffer(raw[44:len(raw)//2*2], '<i2').astype(np.float32)/32768
def emb(x):
    with torch.no_grad(): e = m.encode_batch(torch.from_numpy(x)[None])[0, 0].numpy()
    return e/np.linalg.norm(e)
for d in sys.argv[1:]:
    by = collections.defaultdict(list)
    for f in sorted(glob.glob(d+'/*.wav')):
        x = load(f)[:3*24000]
        by[re.search(r's(\d)_', f)[1]].append((emb(torchaudio.functional.resample(torch.from_numpy(x), 24000, 16000).numpy()),
                                              (np.clip(x, -1, 1)*32767).astype('<i2').tobytes()))
    sims, dists = [], []
    for s, items in by.items():
        for (ea, pa), (eb, pb) in itertools.combinations(items, 2):
            vm = VoiceMatcher(); vm.adopt(pa); dd = vm.distance(pb)
            if dd is None: continue
            sims.append(float(ea @ eb)); dists.append(dd)
    sims, dists = np.array(sims), np.array(dists)
    diff = sims < 0.6
    # AUC: how well does the production distance rank "different voice" pairs above "same voice" pairs
    pos, neg = dists[diff], dists[~diff]
    auc = float(np.mean([(p > n) + .5*(p == n) for p in pos for n in neg])) if len(pos) and len(neg) else float('nan')
    print(f'{d:28s} pairs={len(sims)}  ECAPA sim quartiles={np.percentile(sims,[10,25,50,75,90]).round(2)}  '
          f'different(<0.6)={100*diff.mean():.0f}%  AUC(production check)={auc:.2f}  corr(dist,1-sim)={np.corrcoef(dists,1-sims)[0,1]:.2f}', flush=True)
