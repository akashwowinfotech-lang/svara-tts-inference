"""How often does an opening of a later generation match the voice of the first one? (the success rate per candidate)"""
import sys, glob, re, pathlib, itertools, numpy as np, torch, torchaudio
sys.path.insert(0, '/home/wowbharat/WOWBHARAT/TTS/upstream-svara')
from speechbrain.inference.speaker import EncoderClassifier
from tts_engine.voice_match import VoiceMatcher
torch.set_num_threads(4)
m = EncoderClassifier.from_hparams(source='speechbrain/spkrec-ecapa-voxceleb', run_opts={'device': 'cpu'},
        savedir=str(next(pathlib.Path('/tmp/claude-1000').glob('*/*/scratchpad/sbpkgs/ecapa'))))
def load(p):
    raw = pathlib.Path(p).read_bytes(); return np.frombuffer(raw[44:len(raw)//2*2], '<i2').astype(np.float32)/32768
def pcm(x): return (np.clip(x, -1, 1)*32767).astype('<i2').tobytes()
def emb(x):
    with torch.no_grad(): e = m.encode_batch(torch.from_numpy(torchaudio.functional.resample(torch.from_numpy(x), 24000, 16000).numpy())[None])[0, 0].numpy()
    return e/np.linalg.norm(e)
for para in ('p1', 'p2'):
    g1 = {int(re.search(r'_r(\d+)', f)[1]): load(f) for f in glob.glob(f'data/halves/{para}_g1_r*.wav')}
    g2 = {int(re.search(r'_r(\d+)', f)[1]): load(f) for f in glob.glob(f'data/halves/{para}_g2_r*.wav')}
    ref_e = {i: emb(x[int(.5*24000):9*24000]) for i, x in g1.items()}
    ref_m = {}
    for i, x in g1.items():
        vm = VoiceMatcher(); vm.adopt(pcm(x[int(.4*24000):int(9.4*24000)])); ref_m[i] = vm
    open_e = {j: emb(x[:4*24000]) for j, x in g2.items()}
    ok_check, sims = [], []
    for i, j in itertools.product(ref_m, open_e):
        d = ref_m[i].distance(pcm(g2[j][:3*24000]))
        ok_check.append(d is not None and d <= 1.2); sims.append(float(ref_e[i] @ open_e[j]))
    sims = np.array(sims); ok_check = np.array(ok_check)
    per_open = [np.mean([ref_m[i].distance(pcm(g2[j][:3*24000])) <= 1.2 for i in ref_m]) for j in sorted(g2)]
    print(f'{para}: {len(g1)} first-half and {len(g2)} second-half generations')
    print(f'   production check says "same voice": {100*ok_check.mean():.0f}% of {len(ok_check)} pairs; speaker-model similarity >= 0.6: {100*(sims>=0.6).mean():.0f}% (median {np.median(sims):.2f})')
    print('   per second-half opening, share of references it matches:', ' '.join(f'{p:.1f}' for p in per_open))
    pick = lambda k: 1 - (1 - ok_check.mean())**k
    print('   if every try were independent, chance that best of 1/2/4/6 tries matches: ' + ' / '.join(f'{100*pick(k):.0f}%' for k in (1, 2, 4, 6)))
