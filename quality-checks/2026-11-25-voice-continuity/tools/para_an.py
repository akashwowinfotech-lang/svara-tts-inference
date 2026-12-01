import sys, glob, pathlib, numpy as np
sys.path.insert(0,'/home/wowbharat/WOWBHARAT/TTS/upstream-svara'); sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pitch_pyin as P  # reuses load/gaps/f0 (its main loop only runs with dir args)
from paras import PARAS
from tts_engine.pacing import phrase_chunks, speech_units
for d in sys.argv[1:]:
    for f in sorted(glob.glob(d+'/*.wav')):
        v = pathlib.Path(f).stem; x = P.load(f); sr = 24000
        parts = phrase_chunks(PARAS[v[:2]], sentence_chars=700, sentence_units=125)
        u = [speech_units(p) for p in parts]; tot = sum(u); gs = P.gaps(x, min_gap=0.2); acc = 0; steps = []
        for k in range(len(parts)-1):
            acc += u[k]; exp = acc/tot*len(x)
            near = [g for g in gs if abs(g-exp) < 2.5*sr]
            if not near: continue
            g = min(near, key=lambda g: abs(g-exp))
            a, b = P.f0(x[max(0, g-4*sr):g]), P.f0(x[g:g+4*sr])
            if a == a and b == b: steps.append(abs(12*np.log2(a/b)))
        print(f'{pathlib.Path(d).name:5s} {v:10s} {len(x)/sr:5.1f}s  {len(x)/sr/tot:.3f} s/unit  joins={len(parts)-1} measured={len(steps)}  pitch step mean={np.mean(steps):.2f}st max={np.max(steps):.2f}st  peak={np.abs(x).max():.2f}')
