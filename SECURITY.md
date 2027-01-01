# Security Policy

## Zero-Trust & Deterministic Guardrails
Strata Neuro-Symbolic Hybrid OS enforces deterministic security checks before any neural inference or external network routing:
- **Command Injection Blocking:** Destructive shell/filesystem commands are blocked at the AST/Symbolic layer (`HTTP 403`).
- **PII & Secret Redaction:** Sensitive identifiers (CPF, CNPJ, SSN, emails, API keys) are redacted in `< 1 ms` prior to cloud routing.
- **Tamper-Evident Audit Ledger:** Every transaction is signed with `HMAC-SHA256`.

## Reporting a Vulnerability
Please report security issues privately to `darlanmartine@gmail.com`.
