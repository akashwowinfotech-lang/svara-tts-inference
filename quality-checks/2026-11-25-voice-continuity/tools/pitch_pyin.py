"""Pitch step at the old cut position, using pYIN (robust to octave errors). usage: pitch_pyin.py DIR..."""
import sys, glob, pathlib, numpy as np, librosa
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from texts import TEXTS
import old_pacing
def load(p):
    raw = pathlib.Path(p).read_bytes()
    return np.frombuffer(raw[44:len(raw)//2*2], '<i2').astype(np.float32)/32768
def gaps(x, sr=24000, min_gap=0.12):
    fl = sr//100; n = len(x)//fl
    rms = np.sqrt((x[:n*fl].reshape(n, fl)**2).mean(1)); gate = max(.002, np.percentile(rms, 95)*.06)
    q = rms < gate; out = []; i = 0
    while i < n:
        if q[i]:
            j = i
            while j < n and q[j]: j += 1
            if (j-i)*.01 >= min_gap and i > 0 and j < n: out.append((i+j)//2*fl)
            i = j
        else: i += 1
    return out
def f0(seg, sr=24000):
    y = librosa.resample(seg, orig_sr=sr, target_sr=16000)
    f, v, p = librosa.pyin(y, fmin=70, fmax=400, sr=16000, frame_length=1024, hop_length=320)
    f = f[v & np.isfinite(f)]
    return float(np.median(f)) if len(f) > 15 else float('nan')
rows = {}
for d in sys.argv[1:]:
    name = pathlib.Path(d).name; steps = []
    for fpath in sorted(glob.glob(d+'/*.wav')):
        voice = pathlib.Path(fpath).stem; lang = voice.split('_')[0]
        x = load(fpath); sr = 24000
        parts = old_pacing.phrase_chunks(TEXTS[lang]); 
        if len(parts) < 2: continue
        u = [old_pacing.speech_units(p) for p in parts]; tot = sum(u); gs = gaps(x); acc = 0
        for k in range(len(parts)-1):
            acc += u[k]; exp = acc/tot*len(x)
            near = [g for g in gs if abs(g-exp) < 3*sr]
            if not near: continue
            g = min(near, key=lambda g: abs(g-exp))
            a, b = f0(x[max(0, g-4*sr):g]), f0(x[g:g+4*sr])
            if a == a and b == b:
                steps.append(abs(12*np.log2(a/b))); print(name, voice, round(a), round(b), 'step %.1f st' % steps[-1], flush=True)
    rows[name] = steps
print()
for k, s in rows.items():
    print('SUMMARY %-12s n=%d mean_step=%.2fst median=%.2fst  share>=2st=%.0f%%  share>=3st=%.0f%%' % (k, len(s), np.mean(s), np.median(s), 100*np.mean(np.array(s) >= 2), 100*np.mean(np.array(s) >= 3)))
