import json
import socket
import sys
import urllib.request
import urllib.error

STRATA_URL = "http://127.0.0.1:8080/v1/chat/completions"
MODEL_ID = "qwen3.8-flash-next-coder-iq1_m"

def is_strata_ready():
    try:
        with socket.create_connection(("127.0.0.1", 8080), timeout=0.4):
            return True
    except OSError:
        return False

def ask_local_125b(prompt_text, system_role="You are a senior software engineer executing a heavy subtask offline. Be concise, accurate, and output clean code."):
    if not is_strata_ready():
        return "ERROR_STRATA_OFFLINE: Port 8080 closed — switching immediately to cloud fallback."
    payload = {
        "model": MODEL_ID,
        "messages": [
            {"role": "system", "content": system_role},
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
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]
    except Exception as e:
        return f"ERROR_LOCAL_WORKER: {e}"

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python delegar_local.py \"<subtask prompt>\" [optional_file_path]")
        sys.exit(1)
    task = sys.argv[1]
    if len(sys.argv) >= 3:
        with open(sys.argv[2], "r", encoding="utf-8", errors="ignore") as f:
            task = f"{task}\n\n--- FILE CONTENT ---\n{f.read()}"
    print(ask_local_125b(task))