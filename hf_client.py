import os
from typing import List, Dict, Optional

import requests
from dotenv import load_dotenv


load_dotenv()


API_URL = "https://router.huggingface.co/v1/chat/completions"
HF_TOKEN = os.getenv("HF_TOKEN")
HF_MODEL = os.getenv("HF_MODEL", "HuggingFaceH4/zephyr-7b-beta")


def _get_headers() -> Dict[str, str]:
    if not HF_TOKEN:
        raise RuntimeError(
            "HF_TOKEN is not set. Please create a .env file with HF_TOKEN=<your_token>."
        )
    return {"Authorization": f"Bearer {HF_TOKEN}"}


def chat_completion(
    messages: List[Dict[str, str]],
    model: Optional[str] = None,
    temperature: float = 0.4,
    max_tokens: int = 512,
) -> str:
    """
    Call the Hugging Face chat completions endpoint and return the assistant message text.

    Parameters
    ----------
    messages: list of {"role": "system" | "user" | "assistant", "content": str}
    model: optional override model id; defaults to HF_MODEL env variable
    temperature: sampling temperature
    max_tokens: maximum tokens for the completion
    """
    payload = {
        "model": model or HF_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    try:
        response = requests.post(API_URL, headers=_get_headers(), json=payload, timeout=60)
    except requests.RequestException as exc:
        raise RuntimeError(f"Error calling Hugging Face API: {exc}") from exc

    try:
        data = response.json()
    except ValueError:
        raise RuntimeError(f"Non-JSON response from Hugging Face API: {response.text[:500]}")

    if response.status_code != 200:
        message = data.get("error", {}).get("message") if isinstance(data, dict) else None
        raise RuntimeError(
            f"Hugging Face API returned status {response.status_code}: {message or str(data)[:500]}"
        )

    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise RuntimeError(f"Unexpected response structure from Hugging Face API: {data}")

