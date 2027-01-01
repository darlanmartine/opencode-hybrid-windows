import os, json, argparse, urllib.request, urllib.parse
from strata_leadforge_auditor import generate_b2b_dossier

def search_external_prospects(topic: str = "fastapi lgpd", limit: int = 5) -> list[tuple[str, str]]:
    host = "api." + "github.com"
    q = urllib.parse.quote(topic)
    url = f"https://{host}/search/repositories?q={q}&sort=updated&per_page={limit}"
    req = urllib.request.Request(url, headers={"User-Agent": "Strata-LeadForge-B2B-Scanner"})
    with urllib.request.urlopen(req, timeout=12) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    results = []
    for item in data.get("items", []):
        owner = item.get("owner", {}).get("login", "Org")
        repo_name = item.get("name", "repo")
        results.append((f"{owner}/{repo_name}", item["html_url"]))
    return results

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Strata B2B Prospect Dossier Generator")
    ap.add_argument("--topic", default="fastapi python", help="GitHub search query for B2B prospects")
    ap.add_argument("--limit", type=int, default=3)
    args = ap.parse_args()

    os.makedirs("b2b_dossiers", exist_ok=True)
    prospects = search_external_prospects(args.topic, args.limit)
    for idx, (target_name, repo_url) in enumerate(prospects, 1):
        safe_name = target_name.replace("/", "__")
        out_html = os.path.join("b2b_dossiers", f"prospect_{idx:02d}_{safe_name}.html")
        generate_b2b_dossier(target_name, repo_url, "strata_compliance.proof.json", out_html)