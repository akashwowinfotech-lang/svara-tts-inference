"""Similarity of each 4 s window to (a) the reference clip, (b) the recording's own opening 9 s. CPU only."""
import sys, pathlib, numpy as np, torch, torchaudio, subprocess
from speechbrain.inference.speaker import EncoderClassifier
torch.set_num_threads(4)
m = EncoderClassifier.from_hparams(source='speechbrain/spkrec-ecapa-voxceleb', run_opts={'device': 'cpu'},
        savedir=str(next(pathlib.Path('/tmp/claude-1000').glob('*/*/scratchpad/sbpkgs/ecapa'))))
def load(p):
    raw = pathlib.Path(p).read_bytes(); return np.frombuffer(raw[44:len(raw)//2*2], '<i2').astype(np.float32)/32768
def emb(x16):
    with torch.no_grad(): e = m.encode_batch(torch.from_numpy(x16)[None])[0, 0].numpy()
    return e/np.linalg.norm(e)
def r16(x): return torchaudio.functional.resample(torch.from_numpy(x), 24000, 16000).numpy()
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'data/reference-clip.mp3', '-f', 's16le', '-ac', '1', '-ar', '16000', '-'], capture_output=True).stdout
ref = emb(np.frombuffer(raw, '<i2').astype(np.float32)/32768)
for f in sys.argv[1:]:
    x = r16(load(f)); sr = 16000; own = emb(x[int(.5*sr):int(9*sr)])
    ws = [(s, emb(x[int(s*sr):int((s+4)*sr)])) for s in np.arange(0, len(x)/sr-4, 4.0)]
    r = [float(ref @ e) for _, e in ws]; o = [float(own @ e) for s, e in ws if s >= 9]
    print(f'{f.replace("data/reflong/", ""):38s} {len(x)/sr:5.1f}s  to reference clip: mean {np.mean(r):.2f} min {np.min(r):.2f} | to own opening: min {min(o) if o else float("nan"):.2f}  ' + ' '.join(f'{v:.1f}' for v in r), flush=True)
