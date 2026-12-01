"""Voice identity over time: ECAPA similarity of each 4 s window to the opening 9 s, every 2 s. CPU only.
usage: timeline.py OUT.json FILE..."""
import sys, json, pathlib, numpy as np, torch
from speechbrain.inference.speaker import EncoderClassifier
torch.set_num_threads(4)
SB = pathlib.Path(sys.argv[0]).resolve().parents[0]
m = EncoderClassifier.from_hparams(source='speechbrain/spkrec-ecapa-voxceleb', savedir=str(next(pathlib.Path('/tmp/claude-1000').glob('*/*/scratchpad/sbpkgs/ecapa'))), run_opts={'device': 'cpu'})
def load(p):
    raw = pathlib.Path(p).read_bytes(); return np.frombuffer(raw[44:len(raw)//2*2], '<i2').astype(np.float32)/32768
def emb(x16):
    with torch.no_grad(): e = m.encode_batch(torch.from_numpy(x16)[None])[0, 0].numpy()
    return e/np.linalg.norm(e)
import torchaudio
out = {}
for f in sys.argv[2:]:
    x = torchaudio.functional.resample(torch.from_numpy(load(f)), 24000, 16000).numpy(); sr = 16000
    ref = emb(x[int(.5*sr):int(9*sr)]); rows = []
    for s in np.arange(9, len(x)/sr-4, 2.0):
        rows.append((float(s), float(ref @ emb(x[int(s*sr):int((s+4)*sr)]))))
    out[f] = rows
    mn = min(rows, key=lambda r: r[1]); print(f, 'dur %.0fs' % (len(x)/sr), 'min sim %.2f at %.0fs' % (mn[1], mn[0]),
          '| ', ' '.join('%.1f' % r[1] for r in rows), flush=True)
json.dump(out, open(sys.argv[1], 'w'))
