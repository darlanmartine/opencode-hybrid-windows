import os, sys, json, time
STRATA_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if STRATA_ROOT not in sys.path:
    sys.path.insert(0, STRATA_ROOT)

from sovereign_v2.strata_apex_reasoner import StrataApexReasoner, _call_local_llm, _extract_python_block, _sandbox_verify

BENCHMARKS = [
    {
        "name": "1. Brazilian CPF Check-Digit Validator",
        "task": "Write a Python function `def valid_cpf_digits(cpf: str) -> bool:` that strips non-digits, rejects len!=11 or all equal digits like '11111111111', and validates Brazilian CPF check digits using modulo 11 weights.",
        "asserts": "assert valid_cpf_digits('52998224725') is True and valid_cpf_digits('111.111.111-11') is False and valid_cpf_digits('123.456.789-00') is False"  # strata:ignore
    },
    {
        "name": "2. Brazilian CNPJ Check-Digit Validator",
        "task": (
            "Write a Python function `def valid_cnpj_digits(cnpj: str) -> bool:` that strips non-digits, rejects len!=14 or all equal digits, "
            "and validates Brazilian CNPJ check digits using standard modulo 11 weights [5,4,3,2,9,8,7,6,5,4,3,2] for the 13th digit "
            "and [6,5,4,3,2,9,8,7,6,5,4,3,2] for the 14th digit (remainder < 2 -> 0 else 11 - remainder)."
        ),
        "asserts": "assert valid_cnpj_digits('11.222.333/0001-81') is True and valid_cnpj_digits('00.000.000/0000-00') is False and valid_cnpj_digits('12.345.678/0001-99') is False"  # strata:ignore
    },
    {
        "name": "3. Tamper-Evident Ledger Link Validator",
        "task": (
            "Write a Python function `def verify_chain(blocks: list[dict]) -> bool:` using `import hashlib`. "
            "Each dict in `blocks` has keys 'index', 'prev_hash', 'data', and 'hash'. "
            "Verify that for every block `b`, `b['hash'] == hashlib.sha256(f\"{b['index']}|{b['prev_hash']}|{b['data']}\".encode()).hexdigest()` "
            "and for `i > 0`, `blocks[i]['prev_hash'] == blocks[i-1]['hash']`. Return True if all blocks are valid, else False."
        ),
        "asserts": (
            "import hashlib\n"
            "h0 = hashlib.sha256(b'0|GENESIS|a').hexdigest()\n"
            "h1 = hashlib.sha256(f'1|{h0}|b'.encode()).hexdigest()\n"
            "assert verify_chain([{'index':0,'prev_hash':'GENESIS','data':'a','hash':h0},{'index':1,'prev_hash':h0,'data':'b','hash':h1}]) is True\n"
            "assert verify_chain([{'index':0,'prev_hash':'GENESIS','data':'TAMPERED','hash':h0}]) is False\n"
            "assert verify_chain([{'index':0,'prev_hash':'GENESIS','data':'a','hash':h0},{'index':1,'prev_hash':'WRONG','data':'b','hash':h1}]) is False"
        )
    }
]

def render_benchmark_chart(summary: dict, out_png: str) -> None:
    import matplotlib.pyplot as plt
    plt.style.use("dark_background")
    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=160)
    fig.patch.set_facecolor("#0b0f19")
    ax.set_facecolor("#111827")

    labels = ["Raw Local LLM\n(Pass@1 Baseline)", "Strata Apex Reasoner\n(Best-of-N + Sandbox + Reflexion)"]
    total = summary["total_tasks"]
    raw_pct = round((summary["raw_wins"] / total) * 100, 1)
    apex_pct = round((summary["apex_wins"] / total) * 100, 1)
    values = [raw_pct, apex_pct]
    colors = ["#ef4444", "#10b981"]

    bars = ax.bar(labels, values, color=colors, width=0.45, edgecolor="#1f2937", linewidth=1.5)
    ax.set_ylim(0, 118)
    ax.set_ylabel("Deterministic Verification Pass Rate (%)", fontsize=11, color="#e2e8f0", fontweight="bold")
    ax.set_title("Strata Sovereign v2.0 — Neuro-Symbolic Code Verification Benchmark (RX 6750 XT)", fontsize=12.5, color="#f8fafc", fontweight="bold", pad=16)
    ax.grid(axis="y", linestyle="--", alpha=0.2, color="#94a3b8")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    counts = [f"{summary['raw_wins']}/{total} ({raw_pct}%)", f"{summary['apex_wins']}/{total} ({apex_pct}%)"]
    for bar, txt in zip(bars, counts):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 3.5, txt, ha="center", va="bottom", fontsize=11, fontweight="bold", color="#f8fafc")

    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    plt.tight_layout()
    plt.savefig(out_png, facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"[CHART GENERATED] {out_png}")

def run_comparative_benchmark():
    reasoner = StrataApexReasoner(candidates_n=4, max_repair_rounds=2)
    results = []
    raw_wins = 0
    apex_wins = 0

    print("\n=====================================================================")
    print("  STRATA APEX REASONER BENCHMARK: RAW LOCAL PASS@1 vs APEX VERIFIED")
    print("=====================================================================")

    for item in BENCHMARKS:
        t0 = time.perf_counter()
        try:
            raw_reply = _call_local_llm([{"role": "user", "content": f"Return ONLY ```python code:\n{item['task']}"}], temperature=0.2)
            raw_code = _extract_python_block(raw_reply)
            ok_raw, _ = _sandbox_verify(raw_code, item["asserts"])
        except Exception:
            ok_raw = False
        dt_raw = round((time.perf_counter() - t0) * 1000, 1)
        if ok_raw:
            raw_wins += 1

        apex_out = reasoner.solve_verified_code(item["task"], item["asserts"])
        ok_apex = apex_out["status"] in {"VERIFIED_WIN", "VERIFIED_AFTER_REPAIR", "VERIFIED_HYBRID_ESCALATION"}
        if ok_apex:
            apex_wins += 1

        results.append({
            "benchmark": item["name"],
            "raw_pass": ok_raw,
            "raw_ms": dt_raw,
            "apex_status": apex_out["status"],
            "apex_ms": apex_out.get("latency_ms", 0),
            "proof_hash": apex_out["receipt"]["receipt"]["block_hash"][:16]
        })
        print(f"  {item['name']}")
        print(f"    -> Raw Local Pass@1 : {'PASS' if ok_raw else 'FAIL'} ({dt_raw} ms)")
        print(f"    -> Strata Apex Loop : {apex_out['status']} ({apex_out.get('latency_ms', 0)} ms) | Hash: {apex_out['receipt']['receipt']['block_hash'][:16]}")

    summary = {
        "total_tasks": len(BENCHMARKS),
        "raw_wins": raw_wins,
        "apex_wins": apex_wins,
        "raw_pass_rate": f"{raw_wins}/{len(BENCHMARKS)}",
        "apex_pass_rate": f"{apex_wins}/{len(BENCHMARKS)}",
        "results": results
    }
    out_json = os.path.join(STRATA_ROOT, "sovereign_v2", "apex_benchmark_results.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    out_png = os.path.join(STRATA_ROOT, "assets", "apex_v2_benchmark.png")
    render_benchmark_chart(summary, out_png)

    print("---------------------------------------------------------------------")
    print(f"  FINAL SCORE -> Raw Local: {raw_wins}/{len(BENCHMARKS)} | Strata Apex: {apex_wins}/{len(BENCHMARKS)}")
    print("=====================================================================\n")

if __name__ == "__main__":
    run_comparative_benchmark()
