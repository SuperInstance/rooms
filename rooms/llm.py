"""One HTTP client for an OpenAI-compatible chat endpoint.

Uses urllib.request only. A mock mode returns deterministic text and is
labeled as infrastructure, not as a model measurement.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass


@dataclass
class Completion:
    text: str
    tokens_in: int
    tokens_out: int
    mock: bool
    seed: int


class LLMError(RuntimeError):
    pass


class LLMClient:
    def __init__(
        self,
        base_url: str,
        model: str,
        timeout_s: float = 60,
        mock: bool = False,
        temperature: float = 0.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_s = timeout_s
        self.mock = mock
        self.temperature = temperature

    def chat(self, messages: list[dict], seed: int, max_tokens: int = 512) -> Completion:
        if self.mock:
            return self._mock(messages, seed, max_tokens)
        return self._http(messages, seed, max_tokens)

    def _mock(self, messages: list[dict], seed: int, max_tokens: int) -> Completion:
        blob = "\n".join(m.get("content", "") for m in messages)
        addresses = re.findall(r"^ADDRESS (\S+)$", blob, flags=re.MULTILINE)
        if addresses:
            chosen = addresses[seed % len(addresses)]
            text = json.dumps(
                {
                    "chosen": chosen,
                    "reason": "mock pick from seed, infrastructure only",
                }
            )
        elif "Write 8 to 16 lines" in blob:
            text = f"mock writing seed={seed}\nline two\nline three"
        else:
            text = f"mock-response seed={seed}"
        tokens_in = min(max_tokens, max(1, len(blob) // 4))
        tokens_out = min(max_tokens, max(1, len(text) // 4))
        return Completion(text=text, tokens_in=tokens_in, tokens_out=tokens_out, mock=True, seed=seed)

    def _http(self, messages: list[dict], seed: int, max_tokens: int) -> Completion:
        url = self.base_url + "/chat/completions"
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "seed": int(seed),
            "max_tokens": int(max_tokens),
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        last_err: Exception | None = None
        for _attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                text = body["choices"][0]["message"]["content"]
                usage = body.get("usage") or {}
                return Completion(
                    text=text,
                    tokens_in=int(usage.get("prompt_tokens") or 0),
                    tokens_out=int(usage.get("completion_tokens") or 0),
                    mock=False,
                    seed=seed,
                )
            except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError) as exc:
                last_err = exc
        raise LLMError(f"chat completion failed: {last_err}")
