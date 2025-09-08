import os, httpx

def call_llm(prompt: str) -> str:
    provider = os.getenv("LLM_PROVIDER", "none").lower()
    if provider == "openai" and os.getenv("OPENAI_API_KEY"):
        try:
            r = httpx.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {os.getenv('OPENAI_API_KEY')}"},
                json={
                    "model": "gpt-4o-mini",
                    "messages": [
                        {"role": "system", "content": "Réponds en français, précis et concis."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.2
                },
                timeout=60
            )
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"]
        except Exception as e:
            return f"[LLM error] {e}"
    return f"[stub] {prompt[:200]}"

