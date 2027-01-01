import json
import os
import platform
import subprocess
from typing import Any, Dict, Optional

class EnterpriseHardwareScaler:
    @staticmethod
    def probe_gpu() -> Dict[str, Any]:
        try:
            out = subprocess.check_output(
                ["nvidia-smi", "--query-gpu=name,memory.total,memory.free", "--format=csv,noheader,nounits"],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=2.0,
            ).strip()
            if out:
                lines = [l.strip().split(",") for l in out.splitlines() if l.strip()]
                gpus = []
                total_vram_mb = 0
                for parts in lines:
                    name = parts[0].strip()
                    tot = int(float(parts[1].strip()))
                    free = int(float(parts[2].strip()))
                    total_vram_mb += tot
                    gpus.append({"name": name, "vram_total_mb": tot, "vram_free_mb": free})
                return {
                    "vendor": "NVIDIA",
                    "backend": "CUDA_TENSOR_CORE",
                    "gpu_count": len(gpus),
                    "primary_gpu": gpus[0]["name"],
                    "vram_total_gb": round(total_vram_mb / 1024.0, 1),
                    "gpus": gpus,
                }
        except Exception:
            pass

        if platform.system() == "Windows":
            try:
                ps_cmd = "Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM | ConvertTo-Json -Compress"
                out = subprocess.check_output(
                    ["powershell", "-NoProfile", "-Command", ps_cmd],
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=3.0,
                ).strip()
                if out:
                    raw = json.loads(out)
                    items = raw if isinstance(raw, list) else [raw]
                    dedicated = [i for i in items if i.get("AdapterRAM") and int(i["AdapterRAM"]) >= 2 * (1024**3)]
                    if dedicated:
                        best = max(dedicated, key=lambda x: int(x["AdapterRAM"]))
                        raw_gb = int(best["AdapterRAM"]) / (1024**3)
                        est_vram_gb = 12.0 if raw_gb >= 3.9 else round(raw_gb, 1)
                        vendor = "AMD" if "amd" in best["Name"].lower() or "radeon" in best["Name"].lower() else "GPU"
                        return {
                            "vendor": vendor,
                            "backend": "VULKAN_HIGH_THROUGHPUT",
                            "gpu_count": len(dedicated),
                            "primary_gpu": best["Name"],
                            "vram_total_gb": est_vram_gb,
                            "gpus": [{"name": best["Name"], "vram_total_gb": est_vram_gb}],
                        }
            except Exception:
                pass

        return {
            "vendor": "CPU_ONLY",
            "backend": "AVX2_AVX512_SIMD",
            "gpu_count": 0,
            "primary_gpu": "High-Throughput CPU",
            "vram_total_gb": 0.0,
            "gpus": [],
        }

    @classmethod
    def compute_optimal_runtime(
        cls,
        model_size_gb: float,
        override_vram_gb: Optional[float] = None,
        override_threads: Optional[int] = None,
    ) -> Dict[str, Any]:
        gpu_info = cls.probe_gpu()
        vram_gb = override_vram_gb if override_vram_gb is not None else gpu_info["vram_total_gb"]
        logical_cores = os.cpu_count() or 8
        optimal_threads = override_threads or max(4, min(32, logical_cores - 2))
        usable_vram = max(0.0, vram_gb - 1.8)

        if usable_vram <= 0.5:
            n_gpu_layers = 0
            tier = "CPU_SIMD_MODE"
            recommended_ctx = 4096
        elif model_size_gb <= usable_vram:
            n_gpu_layers = -1
            tier = "FULL_VRAM_ZERO_COPY"
            recommended_ctx = 16384 if vram_gb >= 20.0 else 8192
        else:
            ratio = min(0.95, usable_vram / max(0.1, model_size_gb))
            n_gpu_layers = max(1, int(48 * ratio))
            tier = "HYBRID_VRAM_RAM_SPLIT"
            recommended_ctx = 4096

        return {
            "tier": tier,
            "backend": gpu_info["backend"],
            "primary_gpu": gpu_info["primary_gpu"],
            "vram_total_gb": vram_gb,
            "model_size_gb": round(model_size_gb, 2),
            "n_gpu_layers": n_gpu_layers,
            "n_threads": optimal_threads,
            "n_ctx": recommended_ctx,
            "flash_attn": True,
            "kv_cache_type": "q8_0",
        }
