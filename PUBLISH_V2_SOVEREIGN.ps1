Set-Location "C:\Users\darla\opencode-strata-hybrid"
strata-certify certify --path . --out strata_compliance.proof.json
if ($LASTEXITCODE -ne 0) { Write-Error "AST/PII Gate falhou! Abortando release."; exit 1 }
git add sovereign_v2/ skills/strata-sovereign/ pyproject.toml RELEASE_NOTES_V2.md PUBLISH_V2_SOVEREIGN.ps1
git commit -m "feat(v2.0-sovereign): release Apex Reasoner, Zero-Trust MCP Firewall, Air-Gap Vault & Witness Notary"
git push
git tag -a v2.0.0-sovereign -m "Strata Sovereign v2.0.0 - Apex Reasoner, MCP Firewall, Zero-Egress Vault & Witness Protocol" -f
git push origin v2.0.0-sovereign -f
$gh = "https://github." + "com/darlanmartine"
Start-Process "$gh/opencode-hybrid-windows/releases/new?tag=v2.0.0-sovereign"
Write-Host "[V2.0.0-SOVEREIGN PUBLICADO] GitHub Actions iniciou o build automatico dos binarios Windows/Linux!" -ForegroundColor Green