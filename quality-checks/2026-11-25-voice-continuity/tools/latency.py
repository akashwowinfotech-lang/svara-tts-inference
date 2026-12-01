"""Time-to-first-audio and total time, HTTP (non-stream), HTTP stream, WebSocket. usage: latency.py OUT.json [reps]"""
import os, sys, json, time, asyncio, pathlib, statistics, httpx
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from texts import TEXTS
from websockets.asyncio.client import connect
KEY = os.environ['SPEECH_API_KEY']
VOICES = ['en_female','hi_male','mr_female','mr_male','hi_female','en_male','ta_female','bn_male']
reps = int(sys.argv[2]) if len(sys.argv) > 2 else 3
async def http(c, v, stream):
    t = time.perf_counter(); first = None; n = 0
    async with c.stream('POST', '/v1/audio/speech', headers={'Authorization':'Bearer '+KEY},
        json={'model':'speech','voice':v,'input':TEXTS[v[:-5] if v.endswith('_male') else v[:-7]],'response_format':'pcm','stream':stream}) as r:
        r.raise_for_status()
        async for b in r.aiter_bytes():
            if b and first is None: first = time.perf_counter()-t
            n += len(b)
    return first, time.perf_counter()-t, n/48000
async def ws(v):
    t = time.perf_counter(); first = None; n = 0
    async with connect('ws://127.0.0.1:8088/v1/audio/speech/ws', max_size=None) as s:
        await s.send(json.dumps({'model':'speech','voice':v,'input':TEXTS[v[:-5] if v.endswith('_male') else v[:-7]],'api_key':KEY}))
        async for m in s:
            if isinstance(m, bytes):
                if first is None: first = time.perf_counter()-t
                n += len(m)
    return first, time.perf_counter()-t, n/48000
async def main():
    res = {}
    async with httpx.AsyncClient(base_url='http://127.0.0.1:8088', timeout=600, trust_env=False) as c:
        await http(c, 'en_female', False)  # warm
        for v in VOICES:
            for mode in ('http', 'http-stream', 'ws'):
                runs = []
                for _ in range(reps):
                    runs.append(await (ws(v) if mode == 'ws' else http(c, v, mode == 'http-stream')))
                res[f'{v}/{mode}'] = dict(first_s=round(statistics.median(r[0] for r in runs), 2),
                    total_s=round(statistics.median(r[1] for r in runs), 2), audio_s=round(statistics.median(r[2] for r in runs), 1))
                print(v, mode, res[f'{v}/{mode}'], flush=True)
    json.dump(res, open(sys.argv[1], 'w'), indent=1)
asyncio.run(main())
