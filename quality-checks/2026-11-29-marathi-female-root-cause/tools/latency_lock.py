"""Time to first audio and total time, streaming PCM, option off vs on, alternating, idle-gated."""
import os, sys, time, json, statistics, httpx
sys.path.insert(0, '/home/wowbharat/WOWBHARAT/TTS/upstream-svara/quality-checks/2026-11-25-voice-continuity/tools')
from paras import PARAS
KEY = os.environ['SPEECH_API_KEY']; ADMIN = open(os.environ['ADMIN_KEY_FILE']).read().strip()
c = httpx.Client(base_url='http://127.0.0.1:8088', timeout=300, trust_env=False)
TEXT = {'hi': PARAS['hi'].split('।')[0] + '।', 'mr': PARAS['mr'].split('.')[0] + '.',
        'en': 'Every year during the monsoon, a big fair is held in our village, and people come from far and wide.'}
LOCK = {'hi_female': 60}
def idle():
    while not c.get('/internal/drain', headers={'Authorization': 'Bearer ' + ADMIN}).json()['idle']: time.sleep(2)
def one(voice, lock):
    idle(); body = {'model': 'speech', 'voice': voice, 'input': TEXT[voice[:2]], 'response_format': 'pcm', 'stream': True, 'voice_lock_frames': lock}
    t0 = time.perf_counter(); first = None; n = 0
    with c.stream('POST', '/v1/audio/speech', json=body, headers={'Authorization': 'Bearer ' + KEY}) as r:
        r.raise_for_status()
        for b in r.iter_bytes():
            if b and first is None: first = time.perf_counter() - t0
            n += len(b)
    return first, time.perf_counter() - t0, n / 48000
res = {}
for voice in ['hi_female', 'mr_female', 'en_male']:
    on = LOCK.get(voice, 36); a = {'off': [], 'on': []}
    for i in range(8):
        for name, lock in (('off', 0), ('on', on)): a[name].append(one(voice, lock))
    res[voice] = {k: {'first_med': round(statistics.median(x[0] for x in v), 3), 'total_med': round(statistics.median(x[1] for x in v), 2),
                      'audio_s_med': round(statistics.median(x[2] for x in v), 1)} for k, v in a.items()}
    print(voice, res[voice], flush=True)
json.dump(res, open('latency-lock.json', 'w'), indent=1); print('LATDONE')
