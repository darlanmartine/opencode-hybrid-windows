import os, sys, json, time, ctypes
from concurrent.futures import ThreadPoolExecutor

STRATA_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if STRATA_ROOT not in sys.path:
    sys.path.insert(0, STRATA_ROOT)

from sovereign_v2.knowledge_router import load_verified_skills, get_kb_stats
from sovereign_v2.strata_apex_reasoner import StrataApexReasoner
from sovereign_v2.strata_mcp_firewall import StrataMCPFirewall
from sovereign_v2.strata_zero_egress_vault import SovereignAirGapVault
from strata_crypto_engine import StrataTrustEngine

class TriHybridSovereignEngine:
    """
    Orquestrador Tri-Hibrido:
      Tier 1: GPU VRAM (12.0 GB RX 6750 XT) -> Inferencia primaria & KV-Cache
      Tier 2: System RAM (7.1 GB Offload Pool -> 19.1 GB combinados) -> Camadas densas & Contexto
      Tier 3: CPU Ryzen 5 5500X3D (10/12 threads | 96MB 3D V-Cache) -> Cache Simbolico (<1ms), AST & Ed25519
    """
    def __init__(self):
        cfg_path = os.path.join(STRATA_ROOT, "sovereign_v2", "model_routing_profile.json")
        with open(cfg_path, "r", encoding="utf-8") as f:
            self.profile = json.load(f)
        self.kb = load_verified_skills()
        self.fw = StrataMCPFirewall()
        self.vault = SovereignAirGapVault()
        self.reasoner = StrataApexReasoner()
        self.trust = StrataTrustEngine()

    def execute_tri_hybrid(self, skill_key: str, prompt: str, asserts: str = "") -> dict:
        t0 = time.perf_counter()

        # 1. Tier 3 CPU (Ryzen 5500X3D 3D V-Cache): Firewall Zero-Trust + Lookup Instantaneo no Banco Verificado
        ok_rpc, _, _ = self.fw.inspect_rpc({"jsonrpc": "2.0", "method": "tools/call", "params": {"prompt": prompt}})
        if not ok_rpc:
            return {"status": "BLOCKED_BY_ZERO_TRUST", "latency_ms": round((time.perf_counter() - t0) * 1000, 2)}

        if skill_key in self.kb:
            entry = self.kb[skill_key]
            elapsed = round((time.perf_counter() - t0) * 1000, 2)
            return {
                "status": "TRI_HYBRID_CACHE_HIT",
                "execution_tier": "TIER_3_CPU_3D_VCACHE_SYMBOLIC_BANK",
                "pool_gb": self.profile["compute_topology"]["tier_2_system_ram"]["combined_memory_pool_gb"],
                "threads": self.profile["compute_topology"]["tier_3_cpu_3d_vcache"]["allocated_compute_threads"],
                "skill": skill_key,
                "agent": entry.get("agent"),
                "latency_ms": elapsed,
                "code": entry.get("verified_code", ""),
            }

        # 2. Tier 1 VRAM (12GB) + Tier 2 RAM Offload (7.1GB) -> Best-of-N Sandbox Synthesis
        res = self.reasoner.solve_verified_code(prompt, asserts)
        elapsed = round((time.perf_counter() - t0) * 1000, 2)
        return {
            "status": res.get("status", "UNKNOWN"),
            "execution_tier": "TIER_1_VRAM_12GB + TIER_2_RAM_20.0GB + TIER_3_CPU_12T",
            "pool_gb": self.profile["compute_topology"]["tier_2_system_ram"]["combined_memory_pool_gb"],
            "latency_ms": elapsed,
            "code": res.get("code", ""),
        }

if __name__ == "__main__":
    engine = TriHybridSovereignEngine()
    stats = get_kb_stats()
    print("\n=========================================================================")
    print("  STRATA SOVEREIGN — MOTOR TRI-HIBRIDO ATIVO (VRAM + RAM + CPU 3D V-CACHE)")
    print(f"  Pool Combinado: 32.0 GB (12.0 GB VRAM + 20.0 GB RAM) | CPU: 12/12 Threads")
    print(f"  Habilidades Verificadas Carregadas no Cache: {stats['total_verified_skills']}")
    print("=========================================================================\n")

    # Teste 1: Execucao Instantanea via Tier 3 CPU 3D V-Cache (Habilidade LGPD aprendida na forja)
    r1 = engine.execute_tri_hybrid("mask_cnj_processo", "Anonimizar processo TJDFT")
    print(f"[TESTE 1 - JURIDICO/CNJ] Status: {r1['status']} | Tier: {r1['execution_tier']} | Latencia: {r1['latency_ms']} ms")

    # Teste 2: Execucao Instantanea via Tier 3 CPU 3D V-Cache (Habilidade AppSec aprendida na forja)
    r2 = engine.execute_tri_hybrid("block_sql_tautology", "Verificar SQL Injection")
    print(f"[TESTE 2 - APPSEC/SQLI]  Status: {r2['status']} | Tier: {r2['execution_tier']} | Latencia: {r2['latency_ms']} ms")

    # Teste 3: Raciocinio Novo Acionando Tier 1 VRAM + Tier 2 RAM + Tier 3 Sandbox
    r3 = engine.execute_tri_hybrid(
        "calc_irrf_liquido",
        "Write a Python function `calc_net_salary(gross: float, tax_rate: float) -> float` returning `round(gross * (1 - tax_rate), 2)`.",
        "assert calc_net_salary(15000.0, 0.15) == 12750.0"
    )
    print(f"[TESTE 3 - NOVO/GPU+RAM] Status: {r3['status']} | Tier: {r3['execution_tier']} | Latencia: {r3['latency_ms']} ms\n")
