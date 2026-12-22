import json
from dataclasses import asdict

import httpx
import pytest
from openai import OpenAI

from graph24.provider import (
    INSTRUCTIONS,
    ProviderError,
    Rates,
    ResponsesClient,
    Settings,
    environment,
)


def test_env_precedence_and_secret_free_config(tmp_path, monkeypatch):
    path = tmp_path / "settings.env"
    path.write_text("OPENAI_API_KEY=file-test-value\n")
    monkeypatch.setenv("OPENAI_API_KEY", "shell-test-value")
    env = environment(path)
    assert env["OPENAI_API_KEY"] == "shell-test-value"
    assert "test-value" not in json.dumps(asdict(Settings.from_env(env)))


def test_custom_rate_card_and_unknown_model():
    env = {"OPENAI_MODEL": "custom-model"}
    with pytest.raises(ValueError, match="three"):
        Settings.from_env(env)
    settings = Settings.from_env(
        {
            **env,
            "GRAPH24_INPUT_USD_PER_M": "1",
            "GRAPH24_CACHED_INPUT_USD_PER_M": "0.25",
            "GRAPH24_OUTPUT_USD_PER_M": "4",
        }
    )
    assert settings.rates == Rates(1, 0.25, 4) and settings.temperature is None
    assert settings.rates.cost(1000, 400, 50) == pytest.approx(0.0009)
    with pytest.raises(ValueError):
        Rates(float("inf"), 1, 1)
    with pytest.raises(ProviderError, match="missing"):
        ResponsesClient(Settings(), {})


@pytest.mark.integration
@pytest.mark.parametrize(
    "variant", ["completed", "incomplete", "refusal", "unmetered", "unauthorized"]
)
def test_official_sdk_over_mock_transport(monkeypatch, variant):
    def handler(request):
        assert request.url.path == "/v1/responses"
        body = json.loads(request.content)
        assert body == dict(
            model=Settings().model,
            instructions=INSTRUCTIONS,
            input="Digits: 1 2 3 4",
            max_output_tokens=128,
            store=False,
            temperature=0,
            service_tier="default",
        )
        if variant == "unauthorized":
            return httpx.Response(
                401, json={"error": {"message": "sensitive-test-value", "code": "invalid_api_key"}}
            )
        part = (
            {"type": "refusal", "refusal": "declined"}
            if variant == "refusal"
            else {
                "type": "output_text",
                "text": "1*2*3*4",
                "annotations": [],
            }
        )
        return httpx.Response(
            200,
            json={
                "id": "resp_test",
                "object": "response",
                "created_at": 1,
                "model": Settings().model,
                "status": "incomplete" if variant == "incomplete" else "completed",
                "output": [
                    {
                        "type": "message",
                        "role": "assistant",
                        "id": "msg_test",
                        "status": "completed",
                        "content": [part],
                    }
                ],
                "usage": None
                if variant == "unmetered"
                else {
                    "input_tokens": 40,
                    "input_tokens_details": {"cached_tokens": 5},
                    "output_tokens": 12,
                    "output_tokens_details": {"reasoning_tokens": 0},
                    "total_tokens": 52,
                },
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as transport:
        monkeypatch.setattr(
            "graph24.provider.OpenAI", lambda **kw: OpenAI(http_client=transport, **kw)
        )
        client = ResponsesClient(Settings(), {"OPENAI_API_KEY": "local-fixture"})
        if variant == "unauthorized":
            with pytest.raises(ProviderError) as error:
                client.complete("Digits: 1 2 3 4")
            assert "sensitive-test-value" not in str(error.value)
            assert "401" in str(error.value)
            return
        reply = client.complete("Digits: 1 2 3 4")
        assert reply.status == ("completed" if variant == "unmetered" else variant)
        assert reply.answer == ("" if variant == "refusal" else "1*2*3*4")
        assert reply.input_tokens == (None if variant == "unmetered" else 40)
        assert reply.cached_input_tokens == (None if variant == "unmetered" else 5)
