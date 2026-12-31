import json
import os
import re
import socket
import sys
import time
import urllib.request
import urllib.error

STRATA_URL = "http://127.0.0.1:8080/v1/chat/completions"
MODEL_ID = "qwen3.8-flash-next-coder-iq1_m"
SENSITIVE_PATTERN = re.compile(r"(senha|password|secret|token|cpf|cnpj|contrato|confidencial|\.env|balanco)", re.IGNORECASE)

def is_strata_ready():
    try:
        with socket.create_connection(("127.0.0.1", 8080), timeout=0.4):
            return True
    except OSError:
        return False

def ask_local_125b(prompt_text, file_path=None):
    t0 = time.time()
    is_sensitive = bool(SENSITIVE_PATTERN.search(prompt_text)) or (file_path and bool(SENSITIVE_PATTERN.search(os.path.basename(file_path))))
    file_size = 0

    if file_path:
        if not os.path.exists(file_path):
            return f"[ROUTE: ERROR] File not found: {file_path}"
        file_size = os.path.getsize(file_path)
        if file_size > 15360:
            is_sensitive = True
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        prompt_text = f"{prompt_text}\n\n--- LOCAL FILE ({os.path.basename(file_path)} | {round(file_size/1024, 1)} KB) ---\n{content}"

    if not is_strata_ready():
        elapsed = round(time.time() - t0, 2)
        if is_sensitive:
            return (
                f"[ROUTE: PRIVACY SHIELD BLOCKED | {elapsed}s] Sensitive/Large file detected (>15KB or confidential keyword), "
                "and Local 125B (Port 8080) is offline. Start Strata Local Mode in the Cockpit to process privately."
            )
        return (
            f"[ROUTE: CLOUD FALLBACK ({elapsed}s check) | GEMINI/OPENROUTER] "
            "Local 125B Port 8080 is standby — executing directly via Fast Cloud Architect."
        )

    payload = {
        "model": MODEL_ID,
        "messages": [
            {"role": "system", "content": "You are the Local 125B Heavy Worker executing an offline subtask. Be concise, accurate, and output clean code or structured analysis."},
            {"role": "user", "content": prompt_text}
        ],
        "temperature": 0.2,
        "max_tokens": 4096
    }
    req = urllib.request.Request(
        STRATA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer strata"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            answer = data["choices"][0]["message"]["content"]
            elapsed = round(time.time() - t0, 1)
            tag = "PRIVACY-LOCKED LOCAL 125B" if is_sensitive else "LOCAL 125B WORKER"
            return f"[ROUTE: {tag} • $0.00 • 100% OFFLINE • {elapsed}s]\n\n{answer}"
    except Exception as e:
        elapsed = round(time.time() - t0, 2)
        return f"[ROUTE: WORKER TIMEOUT/ERROR ({elapsed}s)] {e}"

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python delegar_local.py \"<subtask prompt>\" [optional_file_path]")
        sys.exit(1)
    p_text = sys.argv[1]
    f_path = sys.argv[2] if len(sys.argv) >= 3 else None
    print(ask_local_125b(p_text, f_path))