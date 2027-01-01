import sys, json, argparse
from sovereign_v2.strata_mcp_firewall import StrataMCPFirewall
from sovereign_v2.strata_zero_egress_vault import SovereignAirGapVault
from sovereign_v2.strata_witness_notary import StrataWitnessNotary
from sovereign_v2.strata_apex_reasoner import StrataApexReasoner
from sovereign_v2.strata_mcp_installer import install_mcp_firewall

def main():
    parser = argparse.ArgumentParser(prog="strata-v2", description="Strata Sovereign v2.1 — Zero-Trust AI & Neuro-Symbolic CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_inst = sub.add_parser("install-mcp", help="1-click auto-injection of Strata Zero-Trust MCP Firewall into Claude, Cursor, or OpenCode")
    p_inst.add_argument("--client", choices=["claude", "cursor", "opencode", "all"], default="all")

    p_mcp = sub.add_parser("mcp-guard", help="Inspect MCP JSON-RPC payload for tool poisoning & LGPD/PII leaks")
    p_mcp.add_argument("--payload", required=True, help="JSON-RPC string")

    p_vault = sub.add_parser("airgap-vault", help="Process confidential document under enforced Zero-Egress socket lock")
    p_vault.add_argument("--doc", required=True, help="Document identifier")
    p_vault.add_argument("--text", required=True, help="Confidential text content")

    p_wit = sub.add_parser("witness", help="Issue or verify dual-signed temporal action passport")
    p_wit.add_argument("--agent", default="opencode-agent")
    p_wit.add_argument("--action", required=True)
    p_wit.add_argument("--params", default="{}")

    p_apex = sub.add_parser("apex", help="Best-of-N parallel GPU reasoning + AST/Sandbox verification")
    p_apex.add_argument("--task", required=True)
    p_apex.add_argument("--asserts", required=True)

    args = parser.parse_args()

    if args.cmd == "install-mcp":
        res = install_mcp_firewall(args.client)
        print(json.dumps(res, indent=2, ensure_ascii=False))
    elif args.cmd == "mcp-guard":
        fw = StrataMCPFirewall()
        ok, clean, rec = fw.inspect_rpc(json.loads(args.payload))
        print(json.dumps({"allowed": ok, "sanitized": clean, "receipt": rec}, indent=2, ensure_ascii=False))
        sys.exit(0 if ok else 2)
    elif args.cmd == "airgap-vault":
        vault = SovereignAirGapVault()
        print(json.dumps(vault.process_confidential_doc(args.doc, args.text), indent=2, ensure_ascii=False))
    elif args.cmd == "witness":
        notary = StrataWitnessNotary()
        p = notary.issue_action_passport(args.agent, args.action, json.loads(args.params))
        ok, msg = notary.authorize_execution(p)
        print(json.dumps({"authorized": ok, "message": msg, "passport": p}, indent=2, ensure_ascii=False))
    elif args.cmd == "apex":
        reasoner = StrataApexReasoner()
        print(json.dumps(reasoner.solve_verified_code(args.task, args.asserts), indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
