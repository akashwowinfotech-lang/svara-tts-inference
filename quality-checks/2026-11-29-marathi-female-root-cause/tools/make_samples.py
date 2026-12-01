"""Listening set: every voice, short sentences / long sentence / paragraph, BEFORE (option off) and AFTER (option on),
several takes each. Streaming PCM path (what the playground uses). One request at a time, only while the service is idle."""
import os, sys, time, wave, pathlib, httpx
T = '/home/wowbharat/WOWBHARAT/TTS/upstream-svara/quality-checks/2026-11-25-voice-continuity/tools'
sys.path.insert(0, T); sys.path.insert(0, str(pathlib.Path(__file__).parent))
from paras import PARAS
from texts import TEXTS
from paras_en import EN
KEY = os.environ['SPEECH_API_KEY']; ADMIN = open(os.environ['ADMIN_KEY_FILE']).read().strip()
out = pathlib.Path(sys.argv[1])
c = httpx.Client(base_url='http://127.0.0.1:8088', timeout=600, trust_env=False)
SHORT = {'hi': ['नमस्ते, आज मौसम बहुत सुहावना है।', 'कृपया अपना नाम और पता बताइए।'],
         'mr': ['नमस्कार, आज हवामान खूप छान आहे.', 'कृपया तुमचे नाव आणि पत्ता सांगा.'],
         'en': ['Hello, the weather is very pleasant today.', 'Please tell me your name and address.']}
PARA = {**PARAS, 'en': EN}
AFTER = {'hi_female': 60}
KINDS = [('short1', lambda l: SHORT[l][0], 2), ('short2', lambda l: SHORT[l][1], 2),
         ('long-sentence', lambda l: TEXTS[l], 2), ('paragraph', lambda l: PARA[l], 3)]
def idle():
    while not c.get('/internal/drain', headers={'Authorization': 'Bearer ' + ADMIN}).json()['idle']: time.sleep(2)
def gen(voice, text, lock):
    idle(); pcm = b''
    body = {'model': 'speech', 'voice': voice, 'input': text, 'response_format': 'pcm', 'stream': True, 'voice_lock_frames': lock}
    with c.stream('POST', '/v1/audio/speech', json=body, headers={'Authorization': 'Bearer ' + KEY}) as r:
        r.raise_for_status()
        for b in r.iter_bytes(): pcm += b
    return pcm
def save(path, pcm):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
for kind, text_of, takes in KINDS:
    for voice in ['hi_female', 'hi_male', 'en_female', 'en_male', 'mr_female', 'mr_male']:
        for take in range(1, takes + 1):
            for cond, lock in (('before', 0), ('after', AFTER.get(voice, 36))):
                f = out / cond / voice / f'{kind}_take{take}.wav'
                if f.exists(): continue
                t0 = time.time(); save(f, gen(voice, text_of(voice[:2]), lock))
                print(cond, voice, kind, take, f'{time.time()-t0:.1f}s', flush=True)
print('SAMPLESDONE')
