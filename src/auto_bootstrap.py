import os
import sys
from pathlib import Path
from typing import Dict, Any
from src.hardware_scaler import EnterpriseHardwareScaler

MODELS_BY_TIER = {
    "HIGH_VRAM": {
        "repo_id": "Qwen/Qwen2.5-Coder-7B-Instruct-GGUF",
        "filename": "qwen2.5-coder-7b-instruct-q4_k_m.gguf",
        "label": "Qwen2.5-Coder-7B (Workstation/Server Full-VRAM ~2.7s)",
    },
    "MID_SPEC": {
        "repo_id": "Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF",
        "filename": "qwen2.5-coder-1.5b-instruct-q4_k_m.gguf",
        "label": "Qwen2.5-Coder-1.5B (Mid-Range PC Ultra-Fast)",
    },
}

def select_recommended_model(vram_gb: float) -> Dict[str, str]:
    if vram_gb >= 9.5:
        return MODELS_BY_TIER["HIGH_VRAM"]
    return MODELS_BY_TIER["MID_SPEC"]

def ensure_model_ready(models_dir: str = "models") -> Dict[str, Any]:
    target_dir = Path(models_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    existing = [
        p for p in target_dir.glob("*.gguf")
        if "mmproj" not in p.name.lower() and "mtp-" not in p.name.lower()
    ]
    hw = EnterpriseHardwareScaler.probe_gpu()
    vram_gb = float(hw.get("vram_total_gb", 0.0))

    if existing:
        best = sorted(existing, key=lambda p: (0 if "7b" in p.name.lower() else 1, p.stat().st_size))[0]
        return {"status": "READY", "model_path": str(best), "model_name": best.name, "vram_gb": vram_gb}

    rec = select_recommended_model(vram_gb)
    from huggingface_hub import hf_hub_download
    downloaded = hf_hub_download(
        repo_id=rec["repo_id"],
        filename=rec["filename"],
        local_dir=str(target_dir),
    )
    return {"status": "DOWNLOADED", "model_path": str(downloaded), "model_name": rec["filename"], "vram_gb": vram_gb}

if __name__ == "__main__":
    info = ensure_model_ready()
    print(f"[STRATA BOOTSTRAP] Status={info['status']} | Modelo={info['model_name']} | VRAM={info['vram_gb']}GB")
