"""Model providers: the same diagnosis from Claude or a local Ollama model.

WEEK 2 EXERCISE: implement OllamaProvider.diagnose().
ClaudeProvider is done (it's the code from Day 4, moved here).
"""

import os
from typing import Protocol

from anthropic import Anthropic, AsyncAnthropic
from ollama import Client, AsyncClient
from pydantic import ValidationError

from .models import Diagnosis



class Provider(Protocol):
    """Anything that can turn a system prompt + evidence into a Diagnosis."""

    name: str

    def diagnose(self, system: str, prompt: str) -> Diagnosis: ...

    async def adiagnose(self, system: str, prompt: str) -> Diagnosis: ...


class ClaudeProvider:
    def __init__(self, model: str | None = None):
        self.model = model or os.environ.get("SLOWQUERY_MODEL", "claude-haiku-5-5")
        self.name = f"claude:{self.model}"
        self.client = Anthropic()  # reads ANTHROPIC_API_KEY
        self.async_client = AsyncAnthropic()

    def diagnose(self, system: str, prompt: str) -> Diagnosis:
        try:
            response = self.client.messages.parse(
                model=self.model,
                max_tokens=4096,  # room for reasoning plus the answer
                system=system,
                messages=[{"role": "user", "content": prompt}],
                output_format=Diagnosis,
            )
        except ValidationError as e:
            # parse() validates the JSON before returning. Incomplete JSON
            # almost always means the answer was cut off by max_tokens.
            raise RuntimeError(
                "Claude's answer was incomplete JSON, probably cut off by max_tokens."
            ) from e
        return response.parsed_output



    async def adiagnose(self, system: str, prompt: str) -> Diagnosis:
        """Same as diagnose(), but doesn't block while waiting for Claude.

        The only differences: `async def`, the async client, and `await`.
        """
        try:
            response = await self.async_client.messages.parse(
                model=self.model,
                max_tokens=4096,
                system=system,
                messages=[{"role": "user", "content": prompt}],
                output_format=Diagnosis,
            )
        except ValidationError as e:
            raise RuntimeError(
                "Claude's answer was incomplete JSON, probably cut off by max_tokens."
            ) from e
        return response.parsed_output


class OllamaProvider:
    def __init__(self, model: str | None = None):
        self.model = model or os.environ.get("OLLAMA_MODEL", "qwen3:8b")
        self.name = f"ollama:{self.model}"

    def diagnose(self, system: str, prompt: str) -> Diagnosis:
        client = Client()
        try:
            response = client.chat(
                model=self.model,
                messages=[{"role": "system", "content": system},
                          {"role": "user", "content": prompt},],
                format=Diagnosis.model_json_schema(),
                options={"temperature": 0}
            )
            return Diagnosis.model_validate_json(response.message.content);
        except ValidationError as e:
            raise RuntimeError(
                f"{self.name} returned an answer that doesn't match the Diagnosis format."
            ) from e
        except ConnectionError as e:
            raise RuntimeError("Can't reach Ollama. Is the Ollama app running?") from e

    async def adiagnose(self, system: str, prompt: str) -> Diagnosis:
        """ASYNC EXERCISE: the async version of diagnose() above.

        Hints:
        - from ollama import AsyncClient  (add it next to Client at the top)
        - client = AsyncClient()
        - response = await client.chat(...)   <- same arguments as diagnose()
        - Everything else (validation, error handling) stays the same.
        """
        client = AsyncClient()
        try:
            response = await client.chat(
                model=self.model,
                messages=[{"role": "system", "content": system},
                            {"role": "user", "content": prompt},],
                format=Diagnosis.model_json_schema(),
                options={"temperature": 0}
            )
            return Diagnosis.model_validate_json(response.message.content);
        except ValidationError as e:
            raise RuntimeError(
                f"{self.name} returned an answer that doesn't match the Diagnosis format."
            ) from e
        except ConnectionError as e:
            raise RuntimeError("Can't reach Ollama. Is the Ollama app running?") from e
        



def get_provider(name: str | None = None) -> Provider:
    """Pick a provider by name ("claude" or "ollama"), defaulting to .env."""
    name = (name or os.environ.get("SLOWQUERY_PROVIDER", "claude")).lower()
    if name == "claude":
        return ClaudeProvider()
    if name == "ollama":
        return OllamaProvider()
    raise ValueError(f"Unknown provider {name!r}. Use 'claude' or 'ollama'.")
