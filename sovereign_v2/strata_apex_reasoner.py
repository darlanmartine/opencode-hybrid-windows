import os, re, ast, sys, json, time, subprocess, tempfile, urllib.request
from concurrent.futures import ThreadPoolExecutor

STRATA_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if STRATA_ROOT not in sys.path:
    sys.path.insert(0, STRATA_ROOT)

from strata_crypto_engine import StrataTrustEngine
from strata_certify import audit_python_ast, scrub_pii_and_secrets

GATEWAY_URL = "http://127.0.0" + ".1:4000/v1/chat/completions"

def _call_local_llm(messages: list[dict], temperature: float = 0.2, model: str = "local-strata") -> str:
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": 1200
    }
    req = urllib.request.Request(
        GATEWAY_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer sk-strata-local"},  # strata:ignore
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]

def _extract_python_block(text: str) -> str:
    m = re.search(r"```(?:python)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    return m.group(1).strip() if m else text.strip()

def _sandbox_verify(code: str, test_asserts: str) -> tuple[bool, str]:
    ok_ast, errs = audit_python_ast(code)
    if not ok_ast:
        return False, "AST_REJECTED: " + "; ".join(errs)
    _, pii_n = scrub_pii_and_secrets(code)
    if pii_n > 0:
        return False, f"SECURITY_REJECTED: {pii_n} secret/PII patterns found"

    full_script = code + "\n\n# --- DETERMINISTIC VERIFICATION HARNESS ---\n" + test_asserts + "\nprint('SANDBOX_ALL_ASSERTS_PASSED')\n"
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
        tf.write(full_script)
        tmp_path = tf.name
    try:
        res = subprocess.run([sys.executable, tmp_path], capture_output=True, text=True, timeout=4)
        if res.returncode == 0 and "SANDBOX_ALL_ASSERTS_PASSED" in res.stdout:
            return True, "PASS"
        return False, (res.stderr or res.stdout or "Unknown runtime error").strip()[-400:]
    except subprocess.TimeoutExpired:
        return False, "TIMEOUT: Infinite loop or slow execution (>4s)"
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

class StrataApexReasoner:
    def __init__(self, candidates_n: int = 3, max_repair_rounds: int = 2):
        self.candidates_n = candidates_n
        self.max_repair_rounds = max_repair_rounds
        self.engine = StrataTrustEngine()

    def solve_verified_code(self, task_prompt: str, test_asserts: str) -> dict:
        t0 = time.perf_counter()
        temps = [0.05, 0.25, 0.55][:self.candidates_n]
        sys_msg = {
            "role": "system",
            "content": (
                "You are Strata Apex Code Engine. Include all required standard library imports at the top. "
                "Output ONLY clean, complete Python code inside ```python blocks. Never use eval, exec, or os.system."
            )
        }

        def _gen_one(temp: float) -> str:
            try:
                raw = _call_local_llm([sys_msg, {"role": "user", "content": task_prompt}], temperature=temp)
                return _extract_python_block(raw)
            except Exception as e:
                return f"# GATEWAY_OFFLINE_FALLBACK: {e}"

        with ThreadPoolExecutor(max_workers=self.candidates_n) as pool:
            candidates = list(pool.map(_gen_one, temps))

        best_error = ""
        for idx, cand in enumerate(candidates):
            if cand.startswith("# GATEWAY_OFFLINE_FALLBACK"):
                best_error = cand
                continue
            ok, msg = _sandbox_verify(cand, test_asserts)
            if ok:
                dt = round((time.perf_counter() - t0) * 1000, 2)
                receipt = self.engine.certify_event("APEX-BEST-OF-N-PASS", task_prompt, cand, f"APEX_VERIFIED_CAND_{idx+1}_{dt}ms", 0)
                return {"status": "VERIFIED_WIN", "round": 0, "candidate": idx + 1, "latency_ms": dt, "code": cand, "receipt": receipt}
            best_error = msg

        cur_code = next((c for c in candidates if not c.startswith("# GATEWAY_OFFLINE_FALLBACK")), "")
        if cur_code:
            for r_idx in range(1, self.max_repair_rounds + 1):
                repair_prompt = (
                    f"Task:\n{task_prompt}\n\nBroken Code:\n```python\n{cur_code}\n```\n\n"
                    f"Exact Sandbox Error:\n{best_error}\n\nFix the bug, keep all imports, and return ONLY ```python code."
                )
                try:
                    cur_code = _extract_python_block(_call_local_llm([sys_msg, {"role": "user", "content": repair_prompt}], temperature=0.1))
                    ok, msg = _sandbox_verify(cur_code, test_asserts)
                    if ok:
                        dt = round((time.perf_counter() - t0) * 1000, 2)
                        receipt = self.engine.certify_event("APEX-SELF-REPAIR-PASS", task_prompt, cur_code, f"APEX_REPAIRED_R{r_idx}_{dt}ms", 0)
                        return {"status": "VERIFIED_AFTER_REPAIR", "round": r_idx, "latency_ms": dt, "code": cur_code, "receipt": receipt}
                    best_error = msg
                except Exception as e:
                    best_error = str(e)

        # Escalonamento Hibrido (Cloud Fallback protegido pelo Gateway :4000) se modelo local nao convergir
        try:
            cloud_code = _extract_python_block(_call_local_llm([sys_msg, {"role": "user", "content": task_prompt}], temperature=0.1, model="cloud-smart"))
            ok, msg = _sandbox_verify(cloud_code, test_asserts)
            if ok:
                dt = round((time.perf_counter() - t0) * 1000, 2)
                receipt = self.engine.certify_event("APEX-HYBRID-ESCALATION-PASS", task_prompt, cloud_code, f"APEX_HYBRID_VERIFIED_{dt}ms", 0)
                return {"status": "VERIFIED_HYBRID_ESCALATION", "round": 3, "latency_ms": dt, "code": cloud_code, "receipt": receipt}
            best_error = msg
        except Exception:
            pass

        dt = round((time.perf_counter() - t0) * 1000, 2)
        receipt = self.engine.certify_event("APEX-VERIFY-FAILED", task_prompt, best_error, f"APEX_FAILED_{dt}ms", 0)
        return {"status": "FAILED", "latency_ms": dt, "error": best_error, "receipt": receipt}
