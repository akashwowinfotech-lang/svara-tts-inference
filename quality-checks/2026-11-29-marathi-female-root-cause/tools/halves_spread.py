import sys, glob, re, pathlib, itertools, numpy as np, torch, torchaudio
from speechbrain.inference.speaker import EncoderClassifier
torch.set_num_threads(4)
m = EncoderClassifier.from_hparams(source='speechbrain/spkrec-ecapa-voxceleb', run_opts={'device': 'cpu'},
        savedir=str(next(pathlib.Path('/tmp/claude-1000').glob('*/*/scratchpad/sbpkgs/ecapa'))))
def load(p):
    raw = pathlib.Path(p).read_bytes(); return np.frombuffer(raw[44:len(raw)//2*2], '<i2').astype(np.float32)/32768
def emb(x):
    with torch.no_grad(): e = m.encode_batch(torch.from_numpy(torchaudio.functional.resample(torch.from_numpy(x), 24000, 16000).numpy())[None])[0, 0].numpy()
    return e/np.linalg.norm(e)
for unit in ('p1_g1', 'p1_g2', 'p2_g1', 'p2_g2'):
    files = sorted(glob.glob(f'data/halves/{unit}_r*.wav'))
    for label, a, b in (('first 4 s', .5, 4.5), ('seconds 8-12', 8, 12), ('seconds 16-20', 16, 20)):
        es = [emb(load(f)[int(a*24000):int(b*24000)]) for f in files if len(load(f)) > b*24000]
        s = [float(x @ y) for x, y in itertools.combinations(es, 2)]
        if s: print(f'{unit} {label:14s} same text, {len(es)} generations: pairwise similarity median {np.median(s):.2f}, share below 0.6 = {100*np.mean(np.array(s)<0.6):.0f}%', flush=True)
