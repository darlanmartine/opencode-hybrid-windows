import os, json, urllib.request
from strata_leadforge_auditor import generate_b2b_dossier

def fetch_github_targets(username: str = "darlanmartine") -> list[tuple[str, str]]:
    host = "api." + "github.com"
    url = f"https://{host}/users/{username}/repos?per_page=10&sort=updated"
    req = urllib.request.Request(url, headers={"User-Agent": "Strata-LeadForge-Auditor"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        repos = json.loads(resp.read().decode("utf-8"))
    return [(r["name"], r["html_url"]) for r in repos if not r.get("fork")]

if __name__ == "__main__":
    os.makedirs("b2b_dossiers", exist_ok=True)
    targets = fetch_github_targets("darlanmartine")
    for idx, (name, repo_url) in enumerate(targets, 1):
        out_html = os.path.join("b2b_dossiers", f"{idx:02d}_{name}.html")
        generate_b2b_dossier(f"Org::{name}", repo_url, "strata_compliance.proof.json", out_html)