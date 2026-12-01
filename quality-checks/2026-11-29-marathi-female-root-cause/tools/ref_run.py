"""Long Marathi paragraph: normal voice vs reference-clip voice. usage: ref_run.py OUTDIR TAKES"""
import os, sys, time, wave, base64, pathlib, httpx
sys.path.insert(0, str(pathlib.Path(__file__).parent)); from mr_long import MR_LONG
KEY = os.environ['SPEECH_API_KEY']; ADMIN = open(os.environ['ADMIN_KEY_FILE']).read().strip()
out = pathlib.Path(sys.argv[1]); takes = int(sys.argv[2])
ref = base64.b64encode(pathlib.Path('data/reference-clip.mp3').read_bytes()).decode()
c = httpx.Client(base_url='http://127.0.0.1:8088', timeout=900, trust_env=False)
def idle():
    while not c.get('/internal/drain', headers={'Authorization': 'Bearer ' + ADMIN}).json()['idle']: time.sleep(2)
print('chars', len(MR_LONG), flush=True)
for take in range(1, takes + 1):
    for mode in ('normal', 'reference'):
        f = out / mode / f'long_take{take}.wav'
        if f.exists(): continue
        body = {'model': 'speech', 'voice': 'mr_female', 'input': MR_LONG, 'response_format': 'pcm', 'stream': True}
        if mode == 'reference':
            body['reference_audio'] = ref; body['reference_transcript'] = pathlib.Path('data/reference-transcript.txt').read_text()
        idle(); t0 = time.time(); first = None; pcm = b''
        with c.stream('POST', '/v1/audio/speech', json=body, headers={'Authorization': 'Bearer ' + KEY}) as r:
            if r.status_code != 200: print(mode, take, 'HTTP', r.status_code, r.read()[:300], flush=True); continue
            for b in r.iter_bytes():
                if b and first is None: first = time.time() - t0
                pcm += b
        f.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(f), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
        print(mode, take, f'total {time.time()-t0:.1f}s first_audio {first:.2f}s audio {len(pcm)/48000:.1f}s', flush=True)
print('REFDONE')
