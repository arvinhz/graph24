"""OpenAI configuration, metering, and the one external service boundary."""

from __future__ import annotations

import math
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter

from dotenv import dotenv_values
from openai import APIError, OpenAI

DEFAULT_MODEL = "gpt-4.1-mini-2025-04-14"
PRICE_SOURCE = "https://developers.openai.com/api/docs/models/gpt-4.1-mini"
INSTRUCTIONS = (
    "Solve the Game of 24. Use each of the four supplied digits exactly once. "
    "Only binary +, -, *, / and parentheses are allowed. Intermediate values may be "
    "negative or fractional. Return only one expression that equals 24, or the exact "
    "word IMPOSSIBLE if no solution exists. Do not include prose, code fences or '=24'."
)


@dataclass(frozen=True)
class Rates:
    input: float
    cached_input: float
    output: float

    def __post_init__(self):
        if any(not math.isfinite(n) or n < 0 for n in (self.input, self.cached_input, self.output)):
            raise ValueError("Token prices must be finite, nonnegative numbers.")

    def cost(self, input_tokens: int, cached_tokens: int, output_tokens: int) -> float:
        return (
            (input_tokens - cached_tokens) * self.input
            + cached_tokens * self.cached_input
            + output_tokens * self.output
        ) / 1_000_000


@dataclass(frozen=True)
class Settings:
    model: str = DEFAULT_MODEL
    rates: Rates = Rates(0.40, 0.10, 1.60)
    temperature: float | None = 0.0
    max_output_tokens: int = 128
    price_source: str = PRICE_SOURCE

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> Settings:
        model = env.get("OPENAI_MODEL") or DEFAULT_MODEL
        if model.startswith("sk-") or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,139}", model):
            raise ValueError("OPENAI_MODEL must contain a model ID.")
        known = model in (DEFAULT_MODEL, "gpt-4.1-mini")
        names = (
            "GRAPH24_INPUT_USD_PER_M",
            "GRAPH24_CACHED_INPUT_USD_PER_M",
            "GRAPH24_OUTPUT_USD_PER_M",
        )
        custom_rates = [env.get(name) for name in names]
        if any(custom_rates) or not known:
            if not all(custom_rates):
                raise ValueError(
                    "Set all three GRAPH24 token prices for a custom rate card or model."
                )
            rates = Rates(*(float(price) for price in custom_rates))
            source = "user-supplied standard text prices"
        else:
            rates = cls.rates
            source = PRICE_SOURCE
        setting = env.get("GRAPH24_TEMPERATURE", "0" if known else "default")
        temperature = None if setting == "default" else float(setting)
        if temperature is not None and not 0 <= temperature <= 2:
            raise ValueError("Temperature must be between 0 and 2, or 'default'.")
        cap = int(env.get("GRAPH24_MAX_OUTPUT_TOKENS", 128))
        if cap < 16:
            raise ValueError("GRAPH24_MAX_OUTPUT_TOKENS must be at least 16.")
        return cls(model, rates, temperature, cap, source)


def environment(path: Path) -> dict[str, str]:
    file_values = {k: v for k, v in dotenv_values(path).items() if v is not None}
    return {**file_values, **os.environ}


@dataclass(frozen=True)
class Reply:
    answer: str
    status: str
    model: str
    input_tokens: int | None
    cached_input_tokens: int | None
    output_tokens: int | None
    latency_s: float


class ProviderError(RuntimeError):
    """Safe to display. SDK error bodies and secret-bearing settings stay private."""


def provider_error(exc: APIError) -> ProviderError:
    status = getattr(exc, "status_code", None)
    code = getattr(exc, "code", None)
    hints = {
        "invalid_api_key": "the credential was rejected",
        "insufficient_quota": "the project has insufficient quota",
        "model_not_found": "the model is unavailable to this project",
        "rate_limit_exceeded": "the project rate limit was reached",
    }
    detail = hints.get(code, "the OpenAI request did not complete")
    return ProviderError(f"{type(exc).__name__} (HTTP {status or 'unavailable'}): {detail}.")


class ResponsesClient:
    def __init__(self, settings: Settings, env: Mapping[str, str]):
        key = env.get("OPENAI_API_KEY", "").strip()
        if not key:
            raise ProviderError(
                "OPENAI_API_KEY is missing from the environment and selected .env file."
            )
        self.settings = settings
        self.sdk = OpenAI(
            api_key=key,
            project=env.get("OPENAI_PROJECT_ID"),
            organization=env.get("OPENAI_ORG_ID"),
            base_url="https://api.openai.com/v1",
            timeout=60,
            max_retries=0,
        )

    def check_access(self) -> None:
        try:
            self.sdk.models.retrieve(self.settings.model)
        except APIError as exc:
            raise provider_error(exc) from None

    def complete(self, prompt: str) -> Reply:
        settings = self.settings
        decoding = {} if settings.temperature is None else {"temperature": settings.temperature}
        start = perf_counter()
        try:
            response = self.sdk.responses.create(
                model=settings.model,
                instructions=INSTRUCTIONS,
                input=prompt,
                max_output_tokens=settings.max_output_tokens,
                store=False,
                service_tier="default",
                **decoding,
            )
        except APIError as exc:
            raise provider_error(exc) from None
        elapsed = perf_counter() - start
        if response.status not in ("completed", "incomplete"):
            raise ProviderError(
                "The Responses API did not return a completed or token-limited response."
            )
        refused = any(
            part.type == "refusal"
            for item in response.output
            if item.type == "message"
            for part in item.content
        )
        status = "refusal" if refused else response.status
        usage = response.usage
        return Reply(
            response.output_text.strip(),
            status,
            response.model,
            usage.input_tokens if usage else None,
            (usage.input_tokens_details.cached_tokens or 0)
            if usage and usage.input_tokens_details
            else (0 if usage else None),
            usage.output_tokens if usage else None,
            elapsed,
        )
