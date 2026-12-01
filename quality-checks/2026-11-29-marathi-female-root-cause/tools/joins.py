"""Paragraph smoothness: median pitch in consecutive 5 s windows; largest step between neighbours and overall range (semitones)."""
import sys, glob, pathlib, numpy as np, librosa
def load(p):
    raw = pathlib.Path(p).read_bytes(); return np.frombuffer(raw[44:len(raw)//2*2], '<i2').astype(np.float32)/32768
def windows(x, win=5.0):
    y = librosa.resample(x, orig_sr=24000, target_sr=16000)
    f0, v, _ = librosa.pyin(y, fmin=70, fmax=400, sr=16000, frame_length=1024, hop_length=320)
    t = np.arange(len(f0))*0.02; ok = v & np.isfinite(f0); med = []
    for a in np.arange(0, t[-1]-win/2, win):
        m = ok & (t >= a) & (t < a+win)
        if m.sum() > 40: med.append(12*np.log2(np.median(f0[m])/200))
    return np.array(med)
res = {}
for cond in ('before', 'after'):
    for voice in ['hi_female', 'hi_male', 'en_female', 'en_male', 'mr_female', 'mr_male']:
        steps, rng = [], []
        for f in sorted(glob.glob(f'listening/{cond}/{voice}/paragraph_take*.wav')):
            m = windows(load(f)); steps.append(np.abs(np.diff(m)).max()); rng.append(m.max()-m.min())
        res[(cond, voice)] = (np.mean(steps), np.max(steps), np.mean(rng))
print(f'{"voice":10s} {"largest 5s step (avg/max of 3)":>34s} {"overall range (avg)":>22s}')
for voice in ['hi_female', 'hi_male', 'en_female', 'en_male', 'mr_female', 'mr_male']:
    b, a = res[('before', voice)], res[('after', voice)]
    print(f'{voice:10s} before {b[0]:.2f}/{b[1]:.2f}  after {a[0]:.2f}/{a[1]:.2f}   range before {b[2]:.2f}  after {a[2]:.2f}')
