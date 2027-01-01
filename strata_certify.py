import os, re, ast, sys, json, argparse
from strata_crypto_engine import StrataTrustEngine

SECRET_PATTERNS = [
    (r"AKIA[0-9A-Z]{16}", "AWS_ACCESS_KEY"),
    (r"sk-[a-zA-Z0-9]{20,}", "API_SECRET_KEY"),
    (r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b", "BR_CPF_PII"),
    (r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b", "BR_CNPJ_PII"),
    (r"(?i)(password|passwd|secret|api_key)\s*=\s*['\"][^'\"]+['\"]", "HARDCODED_CREDENTIAL")
]

DANGEROUS_CALLS = {"eval", "exec", "compile", "__import__"}

def audit_python_ast(source_code: str) -> tuple[bool, list[str]]:
    findings = []
    lines = source_code.splitlines()
    try:
        tree = ast.parse(source_code)
    except SyntaxError as e:
        return False, [f"AST_SYNTAX_ERROR: {e}"]
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            line_txt = lines[node.lineno - 1] if 0 < node.lineno <= len(lines) else ""
            if "strata:ignore" in line_txt:
                continue
            if isinstance(node.func, ast.Name) and node.func.id in DANGEROUS_CALLS:
                findings.append(f"AST_UNSAFE_CALL: {node.func.id}() at line {node.lineno}")
            elif isinstance(node.func, ast.Attribute) and node.func.attr in {"system", "popen"} and isinstance(node.func.value, ast.Name) and node.func.value.id == "os":
                findings.append(f"AST_SHELL_EXEC: .{node.func.attr}() at line {node.lineno}")
    return len(findings) == 0, findings

def scrub_pii_and_secrets(text: str) -> tuple[str, int]:
    clean_lines = []
    count = 0
    for line in text.splitlines():
        if "strata:ignore" in line:
            clean_lines.append(line)
            continue
        cur = line
        for pattern, label in SECRET_PATTERNS:
            cur, n = re.subn(pattern, f"[REDACTED_{label}]", cur)
            count += n
        clean_lines.append(cur)
    return "\n".join(clean_lines), count

def scan_directory(target_dir: str, out_proof: str, ci_mode: bool = False, include_tests: bool = False) -> int:
    eng = StrataTrustEngine(ephemeral=ci_mode)
    all_findings = []
    total_pii = 0
    files_scanned = 0
    combined_sanitized = []
    skip_dirs = {".git", ".strata_vault", "__pycache__", "venv", ".venv"}
    if not include_tests:
        skip_dirs.add("tests")

    for root, dirs, files in os.walk(target_dir):
        dirs[:] = [d for d in dirs if d not in skip_dirs]
        for fname in files:
            if fname.endswith(".py") and fname not in {"strata_crypto_engine.py", "strata_certify.py", "strata_leadforge_auditor.py"}:
                fpath = os.path.join(root, fname)
                files_scanned += 1
                raw = open(fpath, "r", encoding="utf-8", errors="ignore").read()
                clean, pii_n = scrub_pii_and_secrets(raw)
                total_pii += pii_n
                if pii_n > 0:
                    all_findings.append(f"{fpath}: {pii_n} PII/Secret pattern(s) detected")
                ok_ast, ast_errs = audit_python_ast(raw)
                if not ok_ast:
                    all_findings.extend([f"{fpath}: {err}" for err in ast_errs])
                combined_sanitized.append(f"{fpath}:{len(clean)}")

    status = "AST_AND_PII_PASS" if not all_findings else "SECURITY_GATE_FAILED"
    receipt = eng.certify_event(
        flow="FLOW2-CI-AST-GATE" if ci_mode else "FLOW1-LOCAL-CERTIFY",
        raw_input=f"dir={target_dir}|files={files_scanned}|findings={len(all_findings)}",
        sanitized_output="\n".join(combined_sanitized),
        ast_status=status,
        pii_blocked=total_pii,
        persist=(not ci_mode)
    )
    with open(out_proof, "w", encoding="utf-8") as f:
        json.dump(receipt, f, indent=2)

    print(f"[STRATA CERTIFY] Files: {files_scanned} | Status: {status} | Findings: {len(all_findings)}")
    for item in all_findings:
        print(f"  - {item}")
    print(f"[PROOF SEALED] {out_proof} -> {StrataTrustEngine.verify_receipt(receipt)[1]}")
    return 0 if not all_findings else 1

def main():
    p = argparse.ArgumentParser(description="Strata Zero-Trust AST & Proof-of-Compliance CLI")
        sub = p.add_subparsers(dest="cmd", required=True)
    
        c_scan = sub.add_parser("certify")
        c_scan.add_argument("--path", default=".")
        c_scan.add_argument("--out", default="strata_compliance.proof.json")
        c_scan.add_argument("--ci", action="store_true")
        c_scan.add_argument("--include-tests", action="store_true")
    
        c_ver = sub.add_parser("verify")
        c_ver.add_argument("proof_file")
    
        sub.add_parser("audit-ledger")
    
        args = p.parse_args()
        if args.cmd == "certify":
            sys.exit(scan_directory(args.path, args.out, args.ci, args.include_tests))
        elif args.cmd == "verify":
            ok, msg = StrataTrustEngine.verify_receipt(json.load(open(args.proof_file, "r", encoding="utf-8")))
            print(msg)
            sys.exit(0 if ok else 1)
        elif args.cmd == "audit-ledger":
            ok, msg = StrataTrustEngine.verify_ledger_chain()
            print(msg)
            sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
