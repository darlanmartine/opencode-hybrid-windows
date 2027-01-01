"""Strata Hybrid OS ? Global Drop-In Quickstart (OpenAI-Compatible)"""
import json
import urllib.request

GATEWAY_URL = "http://127.0.0.1:4000/v1/chat/completions"

def ask_strata(prompt: str, json_mode: bool = False) -> dict:
    payload = {
        "model": "hybrid-neuro-symbolic-v6",
        "temperature": 0.1,
        "max_tokens": 256,
        "messages": [{"role": "user", "content": prompt}],
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    req = urllib.request.Request(
        GATEWAY_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer sk-strata-local"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))

if __name__ == "__main__":
    print("Testing Strata Zero-Trust Gateway...")
    res = ask_strata("Return a JSON object with status='online' and engine='Strata Hybrid OS'.", json_mode=True)
    print(res["choices"][0]["message"]["content"])
