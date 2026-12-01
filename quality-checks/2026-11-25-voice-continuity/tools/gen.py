"""Generate every preset voice through the live API. usage: gen.py OUTDIR [langs...] [--ws]"""
import os, sys, json, time, wave, asyncio, pathlib, httpx
from texts import TEXTS
ROOT = pathlib.Path('/home/wowbharat/WOWBHARAT/TTS/upstream-svara')
KEY = os.environ['SPEECH_API_KEY']
BASE = 'http://127.0.0.1:8088'
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
args = [a for a in sys.argv[2:] if not a.startswith('--')]
ws = '--ws' in sys.argv
EXTRA = json.loads(next((a[8:] for a in sys.argv if a.startswith('--extra=')), '{}'))
langs = args or list(TEXTS)

def save_wav(path, pcm):
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)

async def one(client, voice, text):
    t0 = time.time()
    if ws:
        from websockets.asyncio.client import connect
        pcm = b''
        async with connect('ws://127.0.0.1:8088/v1/audio/speech/ws', max_size=None, open_timeout=60) as s:
            await s.send(json.dumps({'model':'speech','voice':voice,'input':text,'api_key':KEY}))
            async for m in s:
                if isinstance(m, bytes): pcm += m
                else:
                    e = json.loads(m)
                    if e['type'] == 'error': raise RuntimeError(e['message'])
        save_wav(out/f'{voice}.wav', pcm)
    else:
        r = await client.post('/v1/audio/speech', json={'model':'speech','voice':voice,'input':text,'response_format':'wav', **EXTRA},
                              headers={'Authorization': 'Bearer '+KEY})
        r.raise_for_status()
        (out/f'{voice}.wav').write_bytes(r.content)
    return time.time() - t0

async def main():
    async with httpx.AsyncClient(base_url=BASE, timeout=600, trust_env=False) as c:
        for lang in langs:
            for g in ('female', 'male'):
                v = f'{lang}_{g}'
                try:
                    dt = await one(c, v, TEXTS[lang]); print(v, f'{dt:.1f}s', flush=True)
                except Exception as e:
                    print(v, 'FAILED', repr(e)[:200], flush=True)
asyncio.run(main())
