import sys, json, numpy as np, pathlib
sys.path.insert(0,str(pathlib.Path(__file__).parent)); sys.path.insert(0,'/home/wowbharat/WOWBHARAT/TTS/upstream-svara')
import analyze as A
from tts_engine.voice_match import VoiceMatcher
def p16(x): return (np.clip(x,-1,1)*32767).astype('<i2').tobytes()
out={}
for f in sys.argv[2:]:
    x=A.load(f); sr=24000; ref=A.embed(x[int(.5*sr):int(9*sr)]); m=VoiceMatcher(); m.adopt(p16(x[int(.4*sr):int(9.4*sr)]))
    rows=[]
    for s in np.arange(9,len(x)/sr-4,2.0):
        seg=x[int(s*sr):int((s+4)*sr)]; d=m.distance(p16(seg[:3*sr]))
        rows.append(dict(t=float(s),sim=float(ref@A.embed(seg)),dist=d))
    out[f]=rows
json.dump(out,open(sys.argv[1],'w'))
