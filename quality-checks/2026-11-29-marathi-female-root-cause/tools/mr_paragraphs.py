"""Marathi paragraphs through the live streaming path. usage: mr_paragraphs.py OUTDIR TAKES [lock_frames] -- idle-gated, one at a time."""
import os, sys, time, wave, pathlib, httpx
sys.path.insert(0, str(pathlib.Path(__file__).parent)); from mr_paras import MR_PARAS
KEY = os.environ['SPEECH_API_KEY']; ADMIN = open(os.environ['ADMIN_KEY_FILE']).read().strip()
out = pathlib.Path(sys.argv[1]); takes = int(sys.argv[2]); extra = {'voice_candidates': int(sys.argv[3])} if len(sys.argv) > 3 else {}
c = httpx.Client(base_url='http://127.0.0.1:8088', timeout=600, trust_env=False)
def idle():
    while not c.get('/internal/drain', headers={'Authorization': 'Bearer ' + ADMIN}).json()['idle']: time.sleep(2)
for take in range(1, takes + 1):
    for pname, text in MR_PARAS.items():
        for voice in (os.environ.get('VOICES', 'mr_female mr_male').split()):
            f = out / voice / f'{pname}_take{take}.wav'
            if f.exists(): continue
            idle(); pcm = b''; t0 = time.time(); first = None
            with c.stream('POST', '/v1/audio/speech', json={'model': 'speech', 'voice': voice, 'input': text, 'response_format': 'pcm', 'stream': True, **extra},
                          headers={'Authorization': 'Bearer ' + KEY}) as r:
                r.raise_for_status()
                for b in r.iter_bytes():
                    if b and first is None: first = time.time() - t0
                    pcm += b
            f.parent.mkdir(parents=True, exist_ok=True)
            with wave.open(str(f), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
            print(voice, pname, take, f'total {time.time()-t0:.1f}s first_audio {first:.2f}s audio {len(pcm)/48000:.1f}s', flush=True)
print('PARADONE')
