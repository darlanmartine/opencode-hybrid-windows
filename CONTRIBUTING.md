# Contributing to Strata Neuro-Symbolic Hybrid OS

We welcome contributions from AI engineers, security researchers, and open-source developers worldwide!

## Running the Verification Suite
Before submitting a Pull Request, verify that all unit and end-to-end tests pass:
```bash
python -m unittest tests/test_auto_bootstrap.py tests/test_audit_ledger.py tests/test_hybrid_accelerator.py tests/test_guardrails_dashboard.py tests/test_hardware_scaler.py -v
```
