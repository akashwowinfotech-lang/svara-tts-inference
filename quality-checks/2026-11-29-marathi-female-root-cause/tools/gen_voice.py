"""Generate Marathi (Female) sentences one request at a time, only while the service is idle.
usage: gen_sentences.py OUTDIR REPEATS TEMPERATURE VOICE   (env SPEECH_API_KEY, ADMIN_KEY_FILE)"""
import os, sys, time, json, pathlib, re, httpx
sys.path.insert(0, '/home/wowbharat/WOWBHARAT/TTS/upstream-svara/quality-checks/2026-11-25-voice-continuity/tools')
from paras import PARAS
sys.path.insert(0, str(pathlib.Path(__file__).parent)); from paras_en import EN
PARAS = {**PARAS, 'en': EN}
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
reps, temp, voice = int(sys.argv[2]), sys.argv[3], sys.argv[4]; lock = sys.argv[5] if len(sys.argv) > 5 else None; lang = voice.split('_')[0]
KEY = os.environ['SPEECH_API_KEY']; ADMIN = pathlib.Path(os.environ['ADMIN_KEY_FILE']).read_text().strip()
sents = [s.strip() for s in re.split(r'(?<=[.?!।])\s+', PARAS[lang]) if s.strip()]
c = httpx.Client(base_url='http://127.0.0.1:8088', timeout=300, trust_env=False)
def wait_idle():
    waited = 0
    while True:
        st = c.get('/internal/drain', headers={'Authorization': 'Bearer ' + ADMIN}).json()
        if st['idle'] and not st['draining']: return waited
        if st['draining']: sys.exit('service is draining - stopping')
        time.sleep(2); waited += 2
for r in range(reps):
    for i, s in enumerate(sents):
        f = out / f's{i}_r{r}.wav'
        if f.exists(): continue
        w = wait_idle(); t0 = time.time()
        body = {'model': 'speech', 'voice': voice, 'input': s, 'response_format': 'wav'}
        if temp != 'default': body['temperature'] = float(temp)
        if lock is not None: body['voice_lock_frames'] = int(lock)
        resp = c.post('/v1/audio/speech', json=body, headers={'Authorization': 'Bearer ' + KEY}); resp.raise_for_status()
        f.write_bytes(resp.content); print(f.name, f'{time.time()-t0:.1f}s waited={w}s', flush=True)
json.dump(sents, open(out / 'sentences.json', 'w'), ensure_ascii=False)
