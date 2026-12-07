import httpx

from app.config import settings


class AIProviderError(RuntimeError):
    pass


def configured_provider() -> str | None:
    provider = settings.ai_provider.lower().strip()
    if provider == "openai" and settings.openai_api_key:
        return "openai"
    if provider == "gemini" and settings.gemini_api_key:
        return "gemini"
    return None


async def generate_career_response(prompt: str, fallback: str) -> str:
    provider = settings.ai_provider.lower().strip()

    try:
        if provider == "openai" and settings.openai_api_key:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {settings.openai_api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": settings.openai_model,
                        "messages": [
                            {
                                "role": "system",
                                "content": "You are CareerIQ, a factual and supportive career mentor. Use only supplied profile and career context.",
                            },
                            {"role": "user", "content": prompt},
                        ],
                        "temperature": 0.4,
                    },
                )
                response.raise_for_status()
                return response.json()["choices"][0]["message"]["content"].strip()

        if provider == "gemini" and settings.gemini_api_key:
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"{settings.gemini_model}:generateContent"
            )
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    url,
                    params={"key": settings.gemini_api_key},
                    json={
                        "systemInstruction": {
                            "parts": [
                                {
                                    "text": "You are CareerIQ, a factual and supportive career mentor. Use only supplied profile and career context."
                                }
                            ]
                        },
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"temperature": 0.4},
                    },
                )
                response.raise_for_status()
                data = response.json()
                return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (httpx.HTTPError, KeyError, IndexError, TypeError) as exc:
        raise AIProviderError("The configured AI provider could not generate a response") from exc

    return fallback
