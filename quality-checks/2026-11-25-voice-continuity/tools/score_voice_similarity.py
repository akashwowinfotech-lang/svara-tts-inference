import sys, glob, numpy as np, pathlib
sys.path.insert(0,str(pathlib.Path(__file__).parent))
import analyze as A
def score(files):
    mins=[];share=[];lastsim=[]
    for f in files:
        x=A.load(f); sr=24000; ref=A.embed(x[int(.5*sr):int(9*sr)]); s_=[]
        for s in np.arange(9,len(x)/sr-4,2.0):
            seg=x[int(s*sr):int((s+4)*sr)]
            if np.sqrt((seg**2).mean())>0.005: s_.append(float(ref@A.embed(seg)))
        mins.append(min(s_)); share.append(np.mean(np.array(s_)<.5)); lastsim.append(np.mean(s_[-3:]))
    return mins,share,lastsim
if __name__=='__main__':
    for label,pat in [a.split('=',1) for a in sys.argv[1:]]:
        fs=sorted(glob.glob(pat)); m,sh,la=score(fs)
        print(f'{label:46s} n={len(fs):2d} recordings with a dip <0.5: {sum(x<.5 for x in m)}/{len(m)}  <0.4: {sum(x<.4 for x in m)}/{len(m)} | windows <0.5: {100*np.mean(sh):4.1f}% | mean sim of last 6 s: {np.mean(la):.2f} | worst {min(m):.2f}',flush=True)
