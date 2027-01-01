import os, sys, json, shutil
from datetime import datetime, timezone

def _backup_and_write_json(path: str, data: dict) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path):
        ts = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        shutil.copy2(path, f"{path}.{ts}.bak")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    return path

def install_mcp_firewall(client: str = "all", target_cmd: str = "npx", target_args: list[str] | None = None) -> list[dict]:
    if target_args is None:
        target_args = ["-y", "@modelcontextprotocol/server-filesystem", os.path.expanduser("~")]

    py_exe = sys.executable
    proxy_script = os.path.abspath(os.path.join(os.path.dirname(__file__), "strata_mcp_proxy.py"))
    proxy_args = [proxy_script, "--", target_cmd] + target_args

    home = os.path.expanduser("~")
    appdata = os.environ.get("APPDATA", os.path.join(home, "AppData", "Roaming"))

    targets = {
        "claude": os.path.join(appdata, "Claude", "claude_desktop_config.json"),
        "cursor": os.path.join(home, ".cursor", "mcp.json"),
        "opencode": os.path.join(home, ".config", "opencode", "opencode.json"),
    }

    selected = list(targets.keys()) if client == "all" else [client.lower()]
    results = []

    for c in selected:
        if c not in targets:
            results.append({"client": c, "status": "UNSUPPORTED_CLIENT"})
            continue
        cfg_path = targets[c]
        existing = {}
        if os.path.exists(cfg_path):
            try:
                with open(cfg_path, "r", encoding="utf-8-sig") as f:
                    existing = json.load(f)
            except Exception:
                existing = {}

        if c == "opencode":
            mcp_block = existing.setdefault("mcp", {})
            mcp_block["strata-guarded-fs"] = {
                "type": "local",
                "command": [py_exe] + proxy_args,
                "enabled": True
            }
        else:
            servers = existing.setdefault("mcpServers", {})
            servers["strata-guarded-fs"] = {
                "command": py_exe,
                "args": proxy_args
            }

        saved = _backup_and_write_json(cfg_path, existing)
        results.append({"client": c, "status": "INSTALLED_WITH_BACKUP", "config_path": saved})

    return results

if __name__ == "__main__":
    print(json.dumps(install_mcp_firewall("all"), indent=2))
