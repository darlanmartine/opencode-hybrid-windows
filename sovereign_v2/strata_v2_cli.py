import os, sys, json, argparse

STRATA_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if STRATA_ROOT not in sys.path:
    sys.path.insert(0, STRATA_ROOT)

from strata_crypto_engine import StrataTrustEngine
from strata_gateway_hook import _forward_to_hub
from sovereign_v2.strata_apex_reasoner import StrataApexReasoner
from sovereign_v2.strata_mcp_firewall import StrataMCPFirewall
from sovereign_v2.strata_zero_egress_vault import SovereignAirGapVault
from sovereign_v2.strata_witness_notary import StrataWitnessNotary

def main():
    p = argparse.ArgumentParser(description="Strata v2.0 Sovereign Unified Suite (Stealth Labs)")
    sub = p.add_subparsers(dest="cmd", required=True)

    c_apex = sub.add_parser("apex", help="Solve code task with Best-of-N + AST/Sandbox Judge")
    c_apex.add_argument("--task", required=True)
    c_apex.add_argument("--asserts", required=True)

    c_mcp = sub.add_parser("mcp-guard", help="Inspect JSON-RPC MCP payload")
    c_mcp.add_argument("--json", required=True)

    c_air = sub.add_parser("airgap-vault", help="Process confidential document with Zero-Egress proof")
    c_air.add_argument("--title", required=True)
    c_air.add_argument("--text", required=True)

    c_wit = sub.add_parser("witness", help="Issue and verify anti-injection agent action passport")
    c_wit.add_argument("--agent", default="opencode-worker")
    c_wit.add_argument("--action", required=True)
    c_wit.add_argument("--target", required=True)

    sub.add_parser("status", help="Verify unified Merkle ledger integrity")

    args = p.parse_args()
    if args.cmd == "apex":
        res = StrataApexReasoner().solve_verified_code(args.task, args.asserts)
        _forward_to_hub(res["receipt"])
        print(f"[V2-APEX] Status={res['status']} | Proof={StrataTrustEngine.verify_receipt(res['receipt'])[1]}")
    elif args.cmd == "mcp-guard":
        ok, payload, rec = StrataMCPFirewall().inspect_rpc(json.load(open(args.json, encoding="utf-8-sig")) if os.path.exists(args.json) else json.loads(args.json))
        _forward_to_hub(rec)
        print(f"[V2-MCP] Allowed={ok} | Gate={rec['receipt']['ast_gate']} | PII={rec['receipt']['pii_entities_scrubbed']}")
    elif args.cmd == "airgap-vault":
        res = SovereignAirGapVault().process_confidential_doc(args.title, args.text)
        _forward_to_hub(res["receipt"])
        print(f"[V2-AIRGAP] {res['egress_status']} | PII={res['pii_scrubbed']} | Proof={StrataTrustEngine.verify_receipt(res['receipt'])[1]}")
    elif args.cmd == "witness":
        notary = StrataWitnessNotary()
        passport = notary.issue_action_passport(args.agent, args.action, {"target": args.target})
        ok, msg = notary.authorize_execution(passport)
        _forward_to_hub(passport["receipt"])
        print(f"[V2-WITNESS] Authorized={ok} | {msg}")
    elif args.cmd == "status":
        ok, msg = StrataTrustEngine.verify_ledger_chain()
        print(f"[V2-LEDGER] {msg}")
        sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
