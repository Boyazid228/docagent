import httpx

from app.config import get_settings


def generate(system: str, prompt: str) -> str:
    settings = get_settings()
    url = f"{settings.ollama_url}/api/chat"
    payload = {
        "model": settings.llm_model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "options": {"temperature": 0},
    }
    response = httpx.post(url, json=payload, timeout=120)
    response.raise_for_status()
    return response.json()["message"]["content"]
