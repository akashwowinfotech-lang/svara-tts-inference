"""Side-by-side openings: the nearest voice is continued from its exact tokens, nothing else changes."""
import types
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from tts_engine.orchestrator import SvaraTTSOrchestrator
from tts_engine.transports import Opening, VLLMEmbeddedTransport
from tests.test_voice_match import RATE, TEXT, voice
from tts_engine.voice_match import VoiceMatcher

PROMPT_IDS = [1, 2, 3]


class FakeEngine:
    """Each call yields its scripted tokens (cumulative text); stops with 'length' at max_tokens."""

    def __init__(self, scripts):
        self.scripts, self.calls, self.aborted = list(scripts), [], []

    async def generate(self, prompt, sampling, request_id):
        script = self.scripts[len(self.calls)]
        self.calls.append((prompt, sampling, request_id))
        ids = PROMPT_IDS if isinstance(prompt, str) else prompt['prompt_token_ids']
        produced = script[:sampling.max_tokens]
        reason = 'length' if len(script) > sampling.max_tokens else 'stop'
        for end in range(1, len(produced) + 1):
            done = end == len(produced)
            yield types.SimpleNamespace(prompt_token_ids=ids, outputs=[types.SimpleNamespace(
                text=''.join(f'<custom_token_{t}>' for t in produced[:end]),
                token_ids=list(produced[:end]), finish_reason=reason if done else None)])

    async def abort(self, request_id):
        self.aborted.append(request_id)


def transport_with(*scripts):
    transport = VLLMEmbeddedTransport('m')
    transport._engine = FakeEngine(scripts)
    return transport


class TransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_openings_are_independent_normal_samples_and_continue_exactly(self):
        transport = transport_with(list(range(100, 130)), list(range(200, 230)), list(range(300, 330)), list(range(400, 450)))
        openings = await transport.aopenings('prompt', 3, 14, max_tokens=60)
        calls = transport.engine.calls
        self.assertEqual([c[1].max_tokens for c in calls], [14, 14, 14])
        self.assertEqual({c[1].temperature for c in calls}, {0.75})          # not greedy
        self.assertEqual(len({c[2] for c in calls}), 3)
        self.assertEqual([o.token_ids[0] for o in openings], [100, 200, 300])
        self.assertFalse(any(o.finished for o in openings))
        text = ''.join([d async for d in transport.acontinue(openings[1], max_tokens=60)])
        prompt, sampling, _ = transport.engine.calls[3]
        self.assertEqual(prompt, {'prompt_token_ids': PROMPT_IDS + list(range(200, 214))})
        self.assertEqual(sampling.max_tokens, 60 - 14)
        self.assertEqual(text, ''.join(f'<custom_token_{t}>' for t in range(400, 446)))

    async def test_an_opening_that_ended_needs_no_continuation(self):
        transport = transport_with([100, 101, 102])
        (opening,) = await transport.aopenings('prompt', 1, 14, max_tokens=60)
        self.assertTrue(opening.finished)
        self.assertEqual([d async for d in transport.acontinue(opening, max_tokens=60)], [])
        self.assertEqual(len(transport.engine.calls), 1)

    async def test_closing_a_continuation_aborts_it(self):
        transport = transport_with(list(range(100, 130)), list(range(400, 450)))
        (opening,) = await transport.aopenings('prompt', 1, 14, max_tokens=60)
        source = transport.acontinue(opening, max_tokens=60)
        await anext(source)
        await source.aclose()
        self.assertEqual(transport.engine.aborted, [transport.engine.calls[1][2]])


def opening(kind, finished=False):
    """An opening whose frames decode as `kind` (code 5 = dark, 6 = bright)."""
    code = 5 if kind == 'dark' else 6
    frame = ''.join(f'<custom_token_{10 + band * 4096 + code}>' for band in range(7))
    return Opening(frame * 40, list(range(280)), PROMPT_IDS, finished)


class Codec:
    def decode_codes(self, codes):
        kind = 'dark' if codes[0] == 5 else 'bright'
        return voice(kind, len(codes) // 7 * 2048 / RATE)


class SelectingTransport:
    def __init__(self, first_voice, openings):
        self.first_voice, self.openings = first_voice, openings
        self.asked, self.continued, self.streamed = [], [], 0

    async def astream(self, prompt, **kwargs):          # first phrase: one ordinary generation
        self.streamed += 1
        for _ in range(60):
            yield ''.join(f'<custom_token_{10 + band * 4096 + (5 if self.first_voice == "dark" else 6)}>' for band in range(7))

    async def aopenings(self, prompt, count, tokens, **kwargs):
        self.asked.append((count, tokens))
        return self.openings

    async def acontinue(self, chosen, **kwargs):
        self.continued.append(chosen)
        code = 5 if chosen.text.startswith('<custom_token_15>') else 6
        for _ in range(20):
            yield ''.join(f'<custom_token_{10 + band * 4096 + code}>' for band in range(7))


def build(first_voice, openings):
    core = SvaraTTSOrchestrator.__new__(SvaraTTSOrchestrator)
    core.speaker_id = 'Marathi (Female)'
    core.max_chunk_chars = 200
    core.max_paragraph_chars = 1000
    core.tokenizer = SimpleNamespace(encode=lambda *a, **k: [1] * 40)
    core.codec = Codec()
    core.transport = SelectingTransport(first_voice, openings)
    return core


class SelectionTests(unittest.IsolatedAsyncioTestCase):
    async def run_stream(self, core, **kwargs):
        with patch('tts_engine.orchestrator.svara_text_to_tokens', return_value='prompt'):
            return b''.join([p async for p in core.astream(
                TEXT, chunk_size=30, speaker_id='Marathi (Female)', steady_volume=False, **kwargs)])

    async def test_the_opening_nearest_the_first_voice_is_continued(self):
        for progressive in (False, True):
            core = build('dark', [opening('bright'), opening('bright'), opening('dark'), opening('bright')])
            output = await self.run_stream(core, voice_candidates=4, progressive=progressive)
            self.assertEqual(core.transport.asked, [(4, 252)], progressive)
            self.assertEqual(core.transport.streamed, 1)                 # only the first phrase is a plain stream
            self.assertIs(core.transport.continued[0], core.transport.openings[2])
            first = 60 * 2048 * 2                                          # 60 frames of the first phrase
            self.assertEqual(len(output), 2 * first, progressive)           # 40 opening + 20 continued frames
            matcher = VoiceMatcher()
            matcher.adopt(output[:first])
            self.assertTrue(matcher.matches(output[first:]), progressive)   # the dark opening, not a bright one

    async def test_when_none_match_the_nearest_is_still_used_and_the_reference_is_kept(self):
        core = build('dark', [opening('bright'), opening('bright')])
        await self.run_stream(core, voice_candidates=2)
        self.assertEqual(len(core.transport.continued), 1)

    async def test_a_finished_opening_is_not_continued(self):
        core = build('dark', [opening('dark', finished=True), opening('bright')])
        await self.run_stream(core, voice_candidates=2)
        self.assertTrue(core.transport.continued[0].finished)

    async def test_on_by_default_for_marathi_female_and_switchable_off(self):
        core = build('dark', [opening('dark')] * 4)
        await self.run_stream(core)                                     # default: 4 candidates
        self.assertEqual(core.transport.asked, [(4, 252)])
        core = build('dark', [opening('dark')])
        await self.run_stream(core, voice_candidates=1)                 # request turns it off
        self.assertEqual(core.transport.asked, [])
        core = build('dark', [opening('dark')])
        with patch.dict('os.environ', {'VOICE_CANDIDATES': '1'}):       # so does the environment
            await self.run_stream(core)
        self.assertEqual(core.transport.asked, [])

    async def test_off_for_other_voices_and_deterministic_sampling(self):
        core = build('dark', [opening('dark')])
        await self.run_stream(core, voice_candidates=4, temperature=0)
        self.assertEqual(core.transport.asked, [])
        core = build('dark', [opening('dark')])
        core.speaker_id = 'Marathi (Male)'
        with patch('tts_engine.orchestrator.svara_text_to_tokens', return_value='prompt'):
            [p async for p in core.astream(TEXT, chunk_size=30, speaker_id='Marathi (Male)',
                                           steady_volume=False, voice_candidates=4)]
        self.assertEqual(core.transport.asked, [])                      # the retry check serves other voices


if __name__ == '__main__':
    unittest.main()
