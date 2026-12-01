import sys, json, numpy as np, pathlib
sys.path.insert(0,str(pathlib.Path(__file__).parent)); sys.path.insert(0,'/home/wowbharat/WOWBHARAT/TTS/upstream-svara')
import analyze as A
from tts_engine.voice_match import voice_profile
def p16(x): return (np.clip(x,-1,1)*32767).astype('<i2').tobytes()
E=json.load(open(sys.argv[1])); out={}
for f,rows in E.items():
    x=A.load(f); sr=24000; ref=voice_profile(p16(x[int(.4*sr):int(9.4*sr)]))
    P=[]
    for r in rows:
        p=voice_profile(p16(x[int(r['t']*sr):int((r['t']+3)*sr)]))
        P.append(None if p is None else p.tolist())
    out[f]=dict(ref=ref.tolist(),profiles=P,t=[r['t'] for r in rows],sim=[r['sim'] for r in rows])
json.dump(out,open(sys.argv[2],'w'))
