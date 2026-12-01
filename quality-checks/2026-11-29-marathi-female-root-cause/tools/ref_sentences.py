import os, sys, time, wave, base64, pathlib, httpx
sys.path.insert(0, str(pathlib.Path(__file__).parent)); sys.path.insert(0, '/home/wowbharat/WOWBHARAT/TTS/upstream-svara')
from mr_long import MR_LONG
from tts_engine.pacing import phrase_chunks
KEY = os.environ['SPEECH_API_KEY']; ADMIN = open(os.environ['ADMIN_KEY_FILE']).read().strip()
ref = base64.b64encode(pathlib.Path('data/reference-clip.mp3').read_bytes()).decode(); tr = pathlib.Path('data/reference-transcript.txt').read_text()
c = httpx.Client(base_url='http://127.0.0.1:8088', timeout=300, trust_env=False)
def idle():
    while not c.get('/internal/drain', headers={'Authorization': 'Bearer ' + ADMIN}).json()['idle']: time.sleep(2)
phr = phrase_chunks(MR_LONG, max_chars=200, max_units=60)
print(len(phr), 'phrases in reference mode:', [len(p) for p in phr], flush=True)
out = pathlib.Path('data/refsent'); 
for i in (0, 1, 2):
    for mode in ('normal', 'ref', 'ref+transcript'):
        body = {'model': 'speech', 'voice': 'mr_female', 'input': phr[i], 'response_format': 'pcm', 'stream': False}
        if mode != 'normal': body['reference_audio'] = ref
        if mode == 'ref+transcript': body['reference_transcript'] = tr
        idle(); r = c.post('/v1/audio/speech', json=body, headers={'Authorization': 'Bearer ' + KEY})
        n = len(r.content) / 48000 if r.status_code == 200 else -1
        (out / mode).mkdir(parents=True, exist_ok=True)
        with wave.open(str(out / mode / f'p{i}.wav'), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(r.content)
        print(f'phrase {i} ({len(phr[i])} chars) {mode:15s} -> {n:.1f}s', flush=True)
