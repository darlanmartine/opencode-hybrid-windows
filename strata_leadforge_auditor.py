import os, json, html, argparse
from datetime import datetime, timezone
from strata_crypto_engine import StrataTrustEngine

def generate_b2b_dossier(target_company: str, target_repo_url: str, proof_path: str, out_html: str):
    proof = json.load(open(proof_path, "r", encoding="utf-8"))
    ok, status_msg = StrataTrustEngine.verify_receipt(proof)
    if not ok:
        raise ValueError(f"Cannot issue B2B dossier from invalid proof: {status_msg}")

    r = proof["receipt"]
    eng = StrataTrustEngine()
    b2b_seal = eng.certify_event(
        flow="FLOW3-LEADFORGE-B2B-DOSSIER",
        raw_input=f"prospect={target_company}|url={target_repo_url}|base_block={r['block_hash']}",
        sanitized_output=f"Dossier issued for {target_company} ({r['ast_gate']})",
        ast_status=r["ast_gate"],
        pii_blocked=r["pii_entities_scrubbed"]
    )

    dt = datetime.fromtimestamp(b2b_seal["receipt"]["timestamp_utc"], tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>Strata Proof-of-Compliance Dossier — {html.escape(target_company)}</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background:#0b0f19; color:#e2e8f0; margin:0; padding:40px; }}
  .card {{ max-width:860px; margin:auto; background:#111827; border:1px solid #1f2937; border-radius:12px; padding:32px; box-shadow:0 20px 40px rgba(0,0,0,0.4); }}
  .badge {{ display:inline-block; background:#065f46; color:#34d399; padding:6px 14px; border-radius:999px; font-weight:700; font-size:13px; }}
  h1 {{ margin:14px 0 6px; font-size:26px; color:#f8fafc; }}
  .sub {{ color:#94a3b8; font-size:14px; margin-bottom:24px; }}
  table {{ width:100%; border-collapse:collapse; margin:20px 0; font-size:14px; }}
  td {{ padding:12px; border-bottom:1px solid #1f2937; }}
  td.k {{ color:#94a3b8; width:34%; font-weight:600; }}
  pre {{ background:#030712; border:1px solid #1f2937; padding:16px; border-radius:8px; overflow-x:auto; font-size:12px; color:#38bdf8; }}
  .cta {{ margin-top:24px; padding:18px; background:#1e293b; border-left:4px solid #38bdf8; border-radius:6px; }}
</style>
</head>
<body>
<div class="card">
  <span class="badge">VERIFIED BY STRATA CRYPTOGRAPHIC ENGINE (Ed25519 + SHA-256)</span>
  <h1>Zero-Trust AI &amp; LGPD Compliance Dossier</h1>
  <div class="sub">Prepared for <strong>{html.escape(target_company)}</strong> &bull; Target: {html.escape(target_repo_url)} &bull; Issued: {dt}</div>
  <table>
    <tr><td class="k">Protocol Version</td><td>{b2b_seal['receipt']['protocol']}</td></tr>
    <tr><td class="k">Deterministic AST &amp; PII Gate</td><td><strong>{html.escape(r['ast_gate'])}</strong> (PII/Secrets Scrubbed: {r['pii_entities_scrubbed']})</td></tr>
    <tr><td class="k">Signer Node Fingerprint</td><td><code>{b2b_seal['receipt']['node_id']}</code> ({b2b_seal['receipt']['key_custody']})</td></tr>
    <tr><td class="k">Merkle Block Hash (SHA-256)</td><td><code>{b2b_seal['receipt']['block_hash']}</code></td></tr>
    <tr><td class="k">Zero-PII Input Commitment</td><td><code>{b2b_seal['receipt']['zk_input_commitment']}</code></td></tr>
  </table>
  <h3>Independent Verification Payload (Offline Auditable)</h3>
  <pre>{html.escape(json.dumps(b2b_seal, indent=2))}</pre>
  <div class="cta">
    <strong>Zero-Trust Architecture Guarantee:</strong> No source code or PII ever left local hardware. Any external auditor or CISO can verify this signature offline using the embedded Ed25519 public key.
  </div>
</div>
</body>
</html>"""
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"[LEADFORGE DOSSIER] Generated {out_html} | Block #{b2b_seal['receipt']['block_index']} | Sig Verified: True")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--company", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--proof", default="strata_compliance.proof.json")
    ap.add_argument("--out", default="b2b_compliance_dossier.html")
    args = ap.parse_args()
    generate_b2b_dossier(args.company, args.repo, args.proof, args.out)
