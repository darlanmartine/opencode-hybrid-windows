import os, csv
from strata_leadforge_auditor import generate_b2b_dossier

TARGETS = [
    ("FinTech Brasil S.A.", "https://github.com"),
    ("HealthTech Cloud Corp", "https://github.com"),
    ("SaaS Enterprise Global", "https://github.com")
]

os.makedirs("b2b_dossiers", exist_ok=True)
for idx, (company, repo) in enumerate(TARGETS, 1):
    out_file = os.path.join("b2b_dossiers", f"dossier_{idx:02d}.html")
    generate_b2b_dossier(company, repo, "strata_compliance.proof.json", out_file)
