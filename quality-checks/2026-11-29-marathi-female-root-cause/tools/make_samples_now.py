"""Final listening set for the current behaviour. Marathi female uses voice_candidates=4 (the new default); all others their normal defaults.
Streaming PCM path, one request at a time, only while the service is idle."""
import os, sys, time, wave, pathlib, httpx
T = '/home/wowbharat/WOWBHARAT/TTS/upstream-svara/quality-checks/2026-11-25-voice-continuity/tools'
sys.path.insert(0, T); sys.path.insert(0, str(pathlib.Path(__file__).parent))
from paras import PARAS
from texts import TEXTS
from paras_en import EN
from mr_paras import MR_PARAS
from mr_long import MR_LONG
KEY = os.environ['SPEECH_API_KEY']; ADMIN = open(os.environ['ADMIN_KEY_FILE']).read().strip()
out = pathlib.Path(sys.argv[1])
c = httpx.Client(base_url='http://127.0.0.1:8088', timeout=900, trust_env=False)
SHORT = {'hi': ['नमस्ते, आज मौसम बहुत सुहावना है।', 'कृपया अपना नाम और पता बताइए।'],
         'mr': ['नमस्कार, आज हवामान खूप छान आहे.', 'कृपया तुमचे नाव आणि पत्ता सांगा.'],
         'en': ['Hello, the weather is very pleasant today.', 'Please tell me your name and address.']}
def paragraphs(voice):
    lang = voice[:2]
    if lang == 'mr': return [('paragraph1', MR_PARAS['p1'], 4), ('paragraph2', MR_PARAS['p2'], 3), ('paragraph3-long', MR_LONG, 2)]
    return [('paragraph', {'hi': PARAS['hi'], 'en': EN}[lang], 3)]
def jobs(voice):
    lang = voice[:2]
    yield 'short1', SHORT[lang][0], 2
    yield 'short2', SHORT[lang][1], 2
    yield 'long-sentence', TEXTS[lang], 2
    yield from paragraphs(voice)
def idle():
    while not c.get('/internal/drain', headers={'Authorization': 'Bearer ' + ADMIN}).json()['idle']: time.sleep(2)
def gen(voice, text):
    idle(); pcm = b''
    body = {'model': 'speech', 'voice': voice, 'input': text, 'response_format': 'pcm', 'stream': True}
    if voice == 'mr_female': body['voice_candidates'] = 4
    with c.stream('POST', '/v1/audio/speech', json=body, headers={'Authorization': 'Bearer ' + KEY}) as r:
        r.raise_for_status()
        for b in r.iter_bytes(): pcm += b
    return pcm
order = ['mr_female', 'mr_male', 'hi_female', 'hi_male', 'en_female', 'en_male']
for voice in order:
    for kind, text, takes in jobs(voice):
        for take in range(1, takes + 1):
            f = out / voice / f'{kind}_take{take}.wav'
            if f.exists(): continue
            t0 = time.time(); pcm = gen(voice, text); f.parent.mkdir(parents=True, exist_ok=True)
            with wave.open(str(f), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
            print(voice, kind, take, f'{time.time()-t0:.1f}s {len(pcm)/48000:.1f}s audio', flush=True)
print('NOWDONE')
