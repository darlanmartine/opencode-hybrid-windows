import argparse
import subprocess
import sys

from src.cognitive_trainer import CognitiveBrainTrainer

def main() -> None:
    parser = argparse.ArgumentParser(
        prog="strata",
        description="Strata Neuro-Symbolic Hybrid OS ? Unified Global CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("serve", help="Start the Zero-Trust OpenAI-compatible AI Gateway (port 4000)")
    sub.add_parser("cockpit", help="Launch the Desktop Neuro-Symbolic Cockpit UI")

    p_sent = sub.add_parser("sentinel", help="Run AppSec & AST Auto-Patch scan on a folder")
    p_sent.add_argument("path", nargs="?", default="src", help="Target folder to audit")

    p_swarm = sub.add_parser("swarm", help="Run 3-agent parallel knowledge harvester on a topic")
    p_swarm.add_argument("topic", nargs="+", help="Topic to research and store locally")

    sub.add_parser("daemon", help="Run continuous autonomous study-build-verify daemon")
    sub.add_parser("status", help="Show local episodic brain memory stats and system health")

    args = parser.parse_args()

    if args.command == "serve":
        subprocess.run([sys.executable, "proxy_hibrido.py"])
    elif args.command == "cockpit":
        subprocess.run([sys.executable, "painel_hibrido.py"])
    elif args.command == "sentinel":
        subprocess.run([sys.executable, "-m", "projects.strata_sentinel.sentinel_engine", "--path", args.path])
    elif args.command == "swarm":
        subprocess.run([sys.executable, "-m", "src.knowledge_swarm", " ".join(args.topic)])
    elif args.command == "daemon":
        subprocess.run([sys.executable, "-m", "src.autonomous_daemon"])
    elif args.command == "status":
        stats = CognitiveBrainTrainer().get_memory_stats()
        print("=======================================================")
        print("  STRATA NEURO-SYMBOLIC HYBRID OS ? SYSTEM STATUS")
        print("=======================================================")
        print(f"  Episodic Memory Patterns : {stats['learned_patterns']}")
        print(f"  Local Brain Database     : {stats.get('db_path', 'strata_brain_memory.db')}")
        print("  Gateway Endpoint         : http://127.0.0.1:4000/v1")
        print("=======================================================")

if __name__ == "__main__":
    main()
