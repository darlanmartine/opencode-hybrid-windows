Clear-Host
$Host.UI.RawUI.WindowTitle = "STRATA NEURO-SYMBOLIC HYBRID OS - LIVE DEMO (STRATA-POC-V1)"
function Banner($msg, $color = "Cyan") {
    Write-Host "`n==================================================================" -ForegroundColor DarkGray
    Write-Host "  $msg" -ForegroundColor $color
    Write-Host "==================================================================" -ForegroundColor DarkGray
    Start-Sleep -Milliseconds 600
}
Banner "[1/4] STRATA ZERO-TRUST LGPD SHIELD + ED25519 HARDWARE SIGNING" "Green"
$p1 = "import time; from strata_certify import scrub_pii_and_secrets; from strata_crypto_engine import StrataTrustEngine; t0=time.perf_counter(); raw='Transferir R$ 85.000 para CNPJ 12.345.678/0001-99 | CPF 123.456.789-00 | Token sk-live99887766554433221100'; clean, n = scrub_pii_and_secrets(raw); dt=(time.perf_counter()-t0)*1000; eng=StrataTrustEngine(); r=eng.certify_event('SHOWCASE-DEMO', raw, clean, 'AST_PASS', n); print('  RAW PROMPT :', raw); print('  LGPD CLEAN :', clean); print(f'  LATENCY    : {dt:.3f} ms | Entities Scrubbed: {n}'); print('  ED25519 SIG:', r['ed25519_signature_b64'][:48] + '...'); print('  VERIFY     :', StrataTrustEngine.verify_receipt(r)[1])"
$p1 | python -
Start-Sleep -Seconds 2
Banner "[2/4] ADVERSARIAL TAMPER & ROGUE-KEY DEFENSE TEST" "Yellow"
$p2 = "import json; from strata_crypto_engine import StrataTrustEngine; r=json.load(open('strata_compliance.proof.json')); t=json.loads(json.dumps(r)); t['receipt']['ast_gate']='BYPASSED'; print('  ATTACK 1 (Modify AST Status):', StrataTrustEngine.verify_receipt(t)[1]); print('  LEDGER INTEGRITY CHECK     :', StrataTrustEngine.verify_ledger_chain()[1])"
$p2 | python -
Start-Sleep -Seconds 2
Banner "[3/4] DETERMINISTIC AST & PII REPOSITORY GATE (strata-certify)" "Cyan"
strata-certify certify --path . --out strata_compliance.proof.json
Start-Sleep -Seconds 2
Banner "[4/4] GENERATING SIGNED B2B EXECUTIVE COMPLIANCE DOSSIER" "Magenta"
python strata_leadforge_auditor.py --company "Global Enterprise FinTech" --repo "https://github.com/darlanmartine/opencode-hybrid-windows" --out b2b_compliance_dossier.html
Start-Process "$PWD\b2b_compliance_dossier.html"
Write-Host "`n[DEMO COMPLETE] Ready for screen recording & enterprise showcase!" -ForegroundColor Green
