"""
MEDLENS — Sarvam API Client (patched to use shared.config)
"""

import requests
from shared.config import SARVAM_API_KEY

SARVAM_URL   = "https://api.sarvam.ai/v1/chat/completions"
SARVAM_MODEL = "sarvam-30b"


def _get_key() -> str:
    if not SARVAM_API_KEY:
        raise ValueError(
            "SARVAM_API_KEY not set. Add it to .env in the project root."
        )
    return SARVAM_API_KEY


def call_sarvam(system_prompt: str, user_message: str, temperature: float = 0.4) -> str:
    headers = {
        "Authorization": f"Bearer {_get_key()}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": SARVAM_MODEL,
        "messages": [
            {"role": "system",  "content": system_prompt},
            {"role": "user",    "content": user_message},
        ],
        "temperature": temperature,
        "max_tokens": 4096,
    }
    resp = requests.post(SARVAM_URL, headers=headers, json=payload, timeout=60)
    if resp.status_code == 401:
        raise RuntimeError("Invalid Sarvam API key — check .env")
    if resp.status_code == 429:
        raise RuntimeError("Rate limit hit — wait and retry")
    if resp.status_code != 200:
        raise RuntimeError(f"Sarvam API error {resp.status_code}: {resp.text[:300]}")
    content = resp.json()["choices"][0]["message"]["content"]
    return (content or "").strip()


def stream_sarvam(messages: list, temperature: float = 0.5):
    import json as _json
    headers = {
        "Authorization": f"Bearer {_get_key()}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": SARVAM_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": 4096,
        "stream": True,
    }
    with requests.post(
        SARVAM_URL, headers=headers, json=payload, stream=True, timeout=90
    ) as resp:
        if resp.status_code != 200:
            raise RuntimeError(f"Sarvam API error {resp.status_code}: {resp.text[:300]}")
        for raw in resp.iter_lines():
            if not raw:
                continue
            line = raw.decode("utf-8")
            if line.startswith("data: "):
                data = line[6:]
                if data.strip() == "[DONE]":
                    break
                try:
                    chunk = _json.loads(data)
                    delta = chunk["choices"][0]["delta"].get("content", "")
                    if delta:
                        yield delta
                except Exception:
                    continue
