from __future__ import annotations
import os
import asyncio
import uuid
import threading
import logging
from dataclasses import dataclass
from typing import Iterator, AsyncIterator, Optional, Dict, Any

from .constants import END_OF_SPEECH

logger = logging.getLogger(__name__)


@dataclass
class Opening:
    """The first tokens of one generation, kept so it can be continued exactly."""
    text: str
    token_ids: list
    prompt_token_ids: list
    finished: bool  # the model ended inside the opening, so there is nothing to continue


class VLLMEmbeddedTransport:
    """
    In-process vLLM transport using AsyncLLMEngine.

    The engine is a singleton -- GPU resources must not be double-allocated.
    Call `initialize_engine()` once during app startup (e.g. in FastAPI lifespan).
    """

    _engine = None  # class-level singleton

    @classmethod
    def initialize_engine(
        cls,
        model: str,
        gpu_memory_utilization: float = 0.9,
        max_model_len: int = 4096,
        tensor_parallel_size: int = 1,
        trust_remote_code: bool = True,
        dtype: str = "auto",
        quantization: Optional[str] = None,
        enforce_eager: bool = False,
        attention_backend: Optional[str] = None,
        kv_cache_dtype: str = "auto",
    ):
        """Initialize the shared AsyncLLMEngine. Must be called once at startup."""
        if cls._engine is not None:
            logger.warning("Engine already initialized, skipping re-initialization")
            return

        from vllm.engine.arg_utils import AsyncEngineArgs
        from vllm.engine.async_llm_engine import AsyncLLMEngine

        engine_args = AsyncEngineArgs(
            model=model,
            gpu_memory_utilization=gpu_memory_utilization,
            max_model_len=max_model_len,
            tensor_parallel_size=tensor_parallel_size,
            trust_remote_code=trust_remote_code,
            dtype=dtype,
            quantization=quantization,
            enforce_eager=enforce_eager,
            attention_backend=attention_backend,
            kv_cache_dtype=kv_cache_dtype,
        )

        cls._engine = AsyncLLMEngine.from_engine_args(engine_args)
        logger.info(f"vLLM engine initialized: dtype={dtype}, "
                     f"quantization={quantization}, max_model_len={max_model_len}")

    def __init__(self, model: str):
        self.model = model

    @property
    def engine(self):
        if self._engine is None:
            raise RuntimeError(
                "VLLMEmbeddedTransport.initialize_engine() must be called before use"
            )
        return self._engine

    @staticmethod
    def _sampling(gen_kwargs: dict, max_tokens: int):
        from vllm.sampling_params import SamplingParams
        return SamplingParams(
            max_tokens=max_tokens,
            temperature=gen_kwargs.get("temperature", 0.75),
            top_p=gen_kwargs.get("top_p", 0.9),
            top_k=gen_kwargs.get("top_k", 40),
            repetition_penalty=gen_kwargs.get("repetition_penalty", 1.1),
            stop_token_ids=[END_OF_SPEECH],
        )

    async def _generate(self, prompt, sampling, request_id: str, last: list) -> AsyncIterator[str]:
        """Text deltas of one engine request; `last[0]` keeps its newest output."""
        prev_text = ""
        async for request_output in self.engine.generate(prompt, sampling, request_id):
            last[0] = request_output
            current_text = request_output.outputs[0].text
            delta = current_text[len(prev_text):]
            prev_text = current_text
            if delta:
                yield delta

    async def astream(self, prompt: str, **gen_kwargs) -> AsyncIterator[str]:
        """Stream text deltas from the embedded vLLM engine."""
        sampling_params = self._sampling(gen_kwargs, gen_kwargs.get("max_tokens", 2048))
        request_id = str(uuid.uuid4())
        completed = False
        try:
            async for delta in self._generate(prompt, sampling_params, request_id, [None]):
                yield delta
            completed = True
        finally:
            # Also handles closing a progressive audio consumer between
            # chunks, when the generator receives GeneratorExit.
            if not completed:
                await self.engine.abort(request_id)

    async def aopenings(self, prompt: str, count: int, tokens: int, **gen_kwargs) -> list[Opening]:
        """Sample `count` independent openings of one prompt side by side.

        They are ordinary samples (normal temperature), decoded in the same
        engine batch, so the wait is about that of one opening. The caller
        picks one and continues it with `acontinue`.
        """
        sampling_params = self._sampling(gen_kwargs, min(tokens, gen_kwargs.get("max_tokens", tokens)))
        ids = [str(uuid.uuid4()) for _ in range(count)]

        async def one(request_id: str) -> Opening:
            last = [None]
            text = "".join([delta async for delta in self._generate(prompt, sampling_params, request_id, last)])
            output = last[0].outputs[0]
            return Opening(text, list(output.token_ids), list(last[0].prompt_token_ids),
                           output.finish_reason != "length")

        tasks = [asyncio.create_task(one(request_id)) for request_id in ids]
        try:
            return list(await asyncio.gather(*tasks))
        except BaseException:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            for request_id in ids:
                await self.engine.abort(request_id)
            raise

    async def acontinue(self, opening: Opening, **gen_kwargs) -> AsyncIterator[str]:
        """Continue a chosen opening from its exact tokens with normal sampling."""
        remaining = gen_kwargs.get("max_tokens", 2048) - len(opening.token_ids)
        if opening.finished or remaining < 1:
            return
        sampling_params = self._sampling(gen_kwargs, remaining)
        request_id = str(uuid.uuid4())
        completed = False
        try:
            continuation = {"prompt_token_ids": opening.prompt_token_ids + opening.token_ids}
            async for delta in self._generate(continuation, sampling_params, request_id, [None]):
                yield delta
            completed = True
        finally:
            if not completed:
                await self.engine.abort(request_id)

    def stream(self, prompt: str, **gen_kwargs) -> Iterator[str]:
        """Sync wrapper around astream() for the sync orchestrator path."""

        async def _collect():
            results = []
            async for delta in self.astream(prompt, **gen_kwargs):
                results.append(delta)
            return results

        # Run in a new event loop on a separate thread to avoid
        # blocking or conflicting with the main async loop
        results = []
        exception = None

        def _run():
            nonlocal results, exception
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    results = loop.run_until_complete(_collect())
                finally:
                    loop.close()
            except Exception as e:
                exception = e

        thread = threading.Thread(target=_run)
        thread.start()
        thread.join()

        if exception is not None:
            raise exception

        yield from results
