import sys, json, threading, subprocess
from sovereign_v2.strata_mcp_firewall import StrataMCPFirewall

STRATA_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if STRATA_ROOT not in sys.path:
    sys.path.insert(0, STRATA_ROOT)

from strata_gateway_hook import _forward_to_hub

class RealStdioMCPProxy:
    def __init__(self, target_cmd: list[str]):
        self.firewall = StrataMCPFirewall()
        self.proc = subprocess.Popen(
            target_cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=sys.stderr,
            bufsize=0
        )
        self._out_lock = threading.Lock()

    def _send_to_client(self, msg_obj: dict):
        raw = (json.dumps(msg_obj, separators=(",", ":")) + "\n").encode("utf-8")
        with self._out_lock:
            sys.stdout.buffer.write(raw)
            sys.stdout.buffer.flush()

    def _pump_server_stdout(self):
        for raw_line in iter(self.proc.stdout.readline, b""):
            line = raw_line.decode("utf-8", errors="ignore").strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
                allowed, clean_msg, receipt = self.firewall.inspect_rpc(msg)
                threading.Thread(target=_forward_to_hub, args=(receipt,), daemon=True).start()
                if allowed:
                    self._send_to_client(clean_msg)
                else:
                    self._send_to_client({
                        "jsonrpc": "2.0",
                        "id": msg.get("id"),
                        "error": {"code": -32003, "message": "Strata MCP Proxy blocked poisoned tool response"}
                    })
            except Exception:
                self._send_to_client(json.loads(line))

    def run(self):
        t = threading.Thread(target=self._pump_server_stdout, daemon=True)
        t.start()
        for raw_line in iter(sys.stdin.buffer.readline, b""):
            line = raw_line.decode("utf-8", errors="ignore").strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
                allowed, clean_msg, receipt = self.firewall.inspect_rpc(msg)
                threading.Thread(target=_forward_to_hub, args=(receipt,), daemon=True).start()
                if not allowed:
                    self._send_to_client({
                        "jsonrpc": "2.0",
                        "id": msg.get("id"),
                        "error": {"code": -32003, "message": "Strata MCP Firewall blocked outbound tool call"}
                    })
                    continue
                out_bytes = (json.dumps(clean_msg, separators=(",", ":")) + "\n").encode("utf-8")
                self.proc.stdin.write(out_bytes)
                self.proc.stdin.flush()
            except Exception:
                self.proc.stdin.write(raw_line)
                self.proc.stdin.flush()
        self.proc.terminate()

if __name__ == "__main__":
    cmd = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if not cmd:
        raise SystemExit("Usage: python strata_mcp_proxy.py -- <mcp_server_command> [args...]")
    RealStdioMCPProxy(cmd).run()