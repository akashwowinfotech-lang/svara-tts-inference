"""Each generation unit of the Marathi female paragraphs, alone, repeated. usage: gen_halves.py OUTDIR REPEATS"""
import os, sys, time, wave, pathlib, httpx
sys.path.insert(0, '/home/wowbharat/WOWBHARAT/TTS/upstream-svara'); sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mr_paras import MR_PARAS
from tts_engine.pacing import phrase_chunks
KEY = os.environ['SPEECH_API_KEY']; ADMIN = open(os.environ['ADMIN_KEY_FILE']).read().strip()
out = pathlib.Path(sys.argv[1]); reps = int(sys.argv[2])
c = httpx.Client(base_url='http://127.0.0.1:8088', timeout=600, trust_env=False)
def idle():
    while not c.get('/internal/drain', headers={'Authorization': 'Bearer ' + ADMIN}).json()['idle']: time.sleep(2)
units = {}
for name, t in MR_PARAS.items():
    for i, ph in enumerate(phrase_chunks(t, max_chars=1000, max_units=160, sentence_chars=700, sentence_units=125)):
        units[f'{name}_g{i+1}'] = ph
for r in range(reps):
    for uname, text in units.items():
        f = out / f'{uname}_r{r}.wav'
        if f.exists(): continue
        idle(); t0 = time.time(); pcm = b''
        with c.stream('POST', '/v1/audio/speech', json={'model': 'speech', 'voice': 'mr_female', 'input': text, 'response_format': 'pcm', 'stream': True},
                      headers={'Authorization': 'Bearer ' + KEY}) as resp:
            resp.raise_for_status()
            for b in resp.iter_bytes(): pcm += b
        f.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(f), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
        print(f.name, f'{time.time()-t0:.1f}s {len(pcm)/48000:.1f}s audio', flush=True)
print('HALVESDONE')
