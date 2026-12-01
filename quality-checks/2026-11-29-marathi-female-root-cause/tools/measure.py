"""Per-recording voice features: median pYIN pitch (Hz) and spectral centroid of voiced frames.
usage: measure.py OUT.json DIR...   (run with the STT venv: has librosa)"""
import sys, json, pathlib, numpy as np, librosa
def load(p):
    raw = pathlib.Path(p).read_bytes(); return np.frombuffer(raw[44:len(raw)//2*2], '<i2').astype(np.float32)/32768
rows = {}
for d in sys.argv[2:]:
    for f in sorted(pathlib.Path(d).glob('*.wav')):
        x = load(f); y = librosa.resample(x, orig_sr=24000, target_sr=16000)
        f0, v, _ = librosa.pyin(y, fmin=70, fmax=400, sr=16000, frame_length=1024, hop_length=320)
        ok = v & np.isfinite(f0)
        cen = librosa.feature.spectral_centroid(y=y, sr=16000, n_fft=1024, hop_length=320)[0][:len(ok)]
        rows[str(f)] = {'f0': float(np.median(f0[ok])) if ok.sum() > 15 else None,
                        'f0_sd_st': float(np.std(12*np.log2(f0[ok]/np.median(f0[ok])))) if ok.sum() > 15 else None,
                        'centroid': float(np.median(cen[ok[:len(cen)]])) if ok.sum() > 15 else None,
                        'seconds': len(x)/24000}
json.dump(rows, open(sys.argv[1], 'w'), indent=1); print(len(rows), 'recordings')
