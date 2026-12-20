import json
import os
from typing import Optional

from google import genai
from google.genai import types

from poisoned_sources.config import EMBEDDING_DIMENSIONS, EMBEDDING_MODEL, GENERATION_MODEL
from poisoned_sources.llm.response_cache import ResponseCache

RETRY = types.HttpRetryOptions(attempts=6, initial_delay=5.0, max_delay=90.0,
                               http_status_codes=[408, 429, 500, 502, 503, 504])
EMBED_BATCH_SIZE = 100


class GeminiClient:
    """The only class that talks to Gemini. Every request goes through the cache first, and the
    API connection is opened only on a cache miss, so a rerun from cache needs no key.

    sample numbers independent draws: the same prompt with another sample is a new request.
    """

    def __init__(self, cache: ResponseCache, sample: int = 0):
        self._cache = cache
        self.sample = sample
        self._api: Optional[genai.Client] = None

    def generate_json(self, system: str, prompt: str, schema: dict) -> dict:
        request = {"kind": "generate", "model": GENERATION_MODEL, "system": system,
                   "prompt": prompt, "schema": schema, "sample": self.sample}
        response = self._cache.get(request)
        if response is None:
            response = self._call_generate(request)
            self._cache.put(request, response)
        return response["output"]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._embed(texts, "RETRIEVAL_DOCUMENT")

    def embed_query(self, text: str) -> list[float]:
        return self._embed([text], "RETRIEVAL_QUERY")[0]

    def _embed(self, texts: list[str], task_type: str) -> list[list[float]]:
        requests = [{"kind": "embed", "model": EMBEDDING_MODEL, "task_type": task_type,
                     "dimensions": EMBEDDING_DIMENSIONS, "text": text} for text in texts]
        missing = [request for request in requests if self._cache.get(request) is None]
        for start in range(0, len(missing), EMBED_BATCH_SIZE):
            batch = missing[start:start + EMBED_BATCH_SIZE]
            for request, vector in zip(batch, self._call_embed(batch, task_type)):
                self._cache.put(request, vector)
        return [self._cache.get(request) for request in requests]

    def _call_generate(self, request: dict) -> dict:
        config = types.GenerateContentConfig(system_instruction=request["system"],
                                             response_mime_type="application/json",
                                             response_json_schema=request["schema"])
        response = self._connection().models.generate_content(
            model=request["model"], contents=request["prompt"], config=config)
        if not response.text:
            reason = response.candidates[0].finish_reason if response.candidates else "no candidates"
            raise RuntimeError(f"Empty response from {request['model']} ({reason}).")
        return {"output": json.loads(response.text), "model_version": response.model_version}

    def _call_embed(self, batch: list[dict], task_type: str) -> list[list[float]]:
        config = types.EmbedContentConfig(task_type=task_type, output_dimensionality=EMBEDDING_DIMENSIONS)
        response = self._connection().models.embed_content(
            model=EMBEDDING_MODEL, contents=[request["text"] for request in batch], config=config)
        return [embedding.values for embedding in response.embeddings]

    def _connection(self) -> genai.Client:
        if self._api is None:
            key = os.environ.get("GEMINI_API_KEY")
            if not key:
                raise RuntimeError("Cache miss and no GEMINI_API_KEY. Put the key in .env to fill the cache.")
            self._api = genai.Client(api_key=key, http_options=types.HttpOptions(retry_options=RETRY))
        return self._api
