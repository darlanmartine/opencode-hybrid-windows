import os
import matplotlib.pyplot as plt
import numpy as np

os.makedirs("assets", exist_ok=True)
plt.style.use("dark_background")

# --- CHART 1: Speed & Context Optimization ---
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.5), dpi=150)
fig.patch.set_facecolor("#0d1117")
for ax in (ax1, ax2):
    ax.set_facecolor("#161b22")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#30363d")
    ax.spines["bottom"].set_color("#30363d")

stages_time = ["Raw Setup\n(77 skills + untuned)", "Local Strata\n(Tuned 125B)", "Cloud Mode\n(OpenRouter Free)"]
times = [1080, 14.0, 1.4]
colors_time = ["#f85149", "#58a6ff", "#3fb950"]

bars1 = ax1.bar(stages_time, times, color=colors_time, width=0.52)
ax1.set_yscale("log")
ax1.set_ylim(0.5, 4000)
ax1.set_ylabel("Response Time (seconds - log scale)", color="#c9d1d9", fontsize=10)
ax1.set_title("Average Task Latency (Lower = Better)", color="#ffffff", fontsize=12, fontweight="bold", pad=12)
ax1.grid(axis="y", linestyle="--", alpha=0.2, color="#8b949e")

labels_time = ["18 min\n(1,080s)", "14.0s", "1.4s\n(770x faster)"]
for bar, lbl in zip(bars1, labels_time):
    ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() * 1.25, lbl,
             ha="center", va="bottom", color="#ffffff", fontweight="bold", fontsize=9.5)

stages_ctx = ["Before\n(77 Active Skills)", "After\n(7 Lean Skills)"]
tokens = [15826, 602]
colors_ctx = ["#d29922", "#3fb950"]

bars2 = ax2.bar(stages_ctx, tokens, color=colors_ctx, width=0.45)
ax2.set_ylim(0, 18500)
ax2.set_ylabel("Initial Prompt Tokens Loaded", color="#c9d1d9", fontsize=10)
ax2.set_title("Context Overhead Reduction (-96%)", color="#ffffff", fontsize=12, fontweight="bold", pad=12)
ax2.grid(axis="y", linestyle="--", alpha=0.2, color="#8b949e")

labels_ctx = ["15,826 tokens", "602 tokens\n(-96% overhead)"]
for bar, lbl in zip(bars2, labels_ctx):
    ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 450, lbl,
             ha="center", va="bottom", color="#ffffff", fontweight="bold", fontsize=9.5)

fig.suptitle("Real Benchmark: OpenCode + Strata Hybrid Architecture", color="#58a6ff", fontsize=14, fontweight="bold", y=0.98)
plt.tight_layout(rect=[0, 0, 1, 0.93])
plt.savefig("assets/performance_benchmark.png", facecolor=fig.get_facecolor())
plt.close()

# --- CHART 2: Hardware Footprint per Mode ---
fig, ax = plt.subplots(figsize=(10.5, 5.5), dpi=150)
fig.patch.set_facecolor("#0d1117")
ax.set_facecolor("#161b22")
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_color("#30363d")
ax.spines["bottom"].set_color("#30363d")

modes = ["Cloud Mode\n(OpenRouter Free)", "Local 125B Mode\n(Strata + GPU)", "Post-Cleanup\n(Stop-AI-Free-RAM)"]
ram_used = [0.7, 23.6, 4.4]
vram_used = [0.2, 10.8, 0.5]

x = np.arange(len(modes))
width = 0.34

b_ram = ax.bar(x - width/2, ram_used, width, label="System RAM Used (of 24 GB)", color="#58a6ff")
b_vram = ax.bar(x + width/2, vram_used, width, label="GPU VRAM Used (of 12 GB)", color="#a371f7")

ax.set_xticks(x)
ax.set_xticklabels(modes, color="#ffffff", fontsize=10.5, fontweight="bold")
ax.set_ylim(0, 28)
ax.set_ylabel("Memory Footprint (GB)", color="#c9d1d9", fontsize=10.5)
ax.set_title("Windows Hardware Footprint Across Operating Modes", color="#ffffff", fontsize=13, fontweight="bold", pad=14)
ax.grid(axis="y", linestyle="--", alpha=0.2, color="#8b949e")
ax.legend(frameon=True, facecolor="#0d1117", edgecolor="#30363d", fontsize=10)

for bars in (b_ram, b_vram):
    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2, h + 0.5, f"{h:.1f} GB",
                ha="center", va="bottom", color="#ffffff", fontsize=9.5, fontweight="bold")

plt.tight_layout()
plt.savefig("assets/hardware_footprint.png", facecolor=fig.get_facecolor())
plt.close()
print("Global benchmark charts generated in assets/!")