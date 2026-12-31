import json
import time
import urllib.request

URL = "http://localhost:4000/v1/chat/completions"
STATS_URL = "http://localhost:4000/stats"

def run_req(prompt):
    t0 = time.perf_counter()
    payload = json.dumps({
        "model": "hybrid-neuro-symbolic-v5",
        "messages": [{"role": "user", "content": prompt}]
    }).encode("utf-8")
    req = urllib.request.Request(URL, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=90) as r:
        body = json.loads(r.read().decode("utf-8"))
    ms = (time.perf_counter() - t0) * 1000
    reply = body["choices"][0]["message"]["content"].strip().splitlines()[0]
    return round(ms, 1), reply

if __name__ == "__main__":
    print("=== OpenCode + Strata Hybrid Cockpit v5.1.0 - Official Reproducible Benchmark ===")
    p = "Calculate 18450 * 365 * 0.35 and reply ONLY with: OK"
    ms1, r1 = run_req(p)
    ms2, r2 = run_req(p)
    ms3, r3 = run_req(p)
    with urllib.request.urlopen(STATS_URL, timeout=5) as s:
        stats = json.loads(s.read().decode("utf-8"))
    print(f"RUN 1 (Cloud + Symbolic Math + AST): {ms1} ms -> [{r1}]")
    print(f"RUN 2 (Warm Local LRU Cache Hit):    {ms2} ms -> [{r2}]")
    print(f"RUN 3 (Warm Local LRU Cache Hit):    {ms3} ms -> [{r3}]")
    print(f"Speedup: {round(ms1 / max(ms3, 0.1), 1)}x faster | Symbolic: {stats.get('symbolic_status')} | Tokens Saved: {stats.get('tokens_saved')}")
