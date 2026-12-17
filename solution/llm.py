"""Minimal OpenAI-compatible chat client (Groq, OpenAI, Gemini, Ollama)."""
import json, time, urllib.request, urllib.error
from . import config

def ask(system, user):
    """Returns (json_dict, input_tokens, output_tokens). Retries on rate limits."""
    body = {"model": config.MODEL, "temperature": 0, "max_tokens": 1200,
            "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    if "gpt-oss" in config.MODEL:
        body["reasoning_effort"] = "low"
    req = urllib.request.Request(
        config.BASE_URL.rstrip("/") + "/chat/completions", json.dumps(body).encode(),
        {"Content-Type": "application/json", "Authorization": f"Bearer {config.API_KEY}",
         "User-Agent": "ticket-assistant/1.0"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=config.TIMEOUT) as r:
                data = json.load(r)
            u = data.get("usage", {})
            return (json.loads(data["choices"][0]["message"]["content"]),
                    u.get("prompt_tokens", 0), u.get("completion_tokens", 0))
        except Exception as e:
            if attempt == 4:
                raise
            wait = 1
            if isinstance(e, urllib.error.HTTPError) and e.code == 429:
                wait = float(e.headers.get("retry-after") or 15)
            time.sleep(min(wait, 60))