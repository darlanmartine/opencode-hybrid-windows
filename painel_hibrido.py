import glob
import json
import locale
import os
import socket
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import simpledialog, ttk
import urllib.request

try:
    import pystray
    from PIL import Image, ImageDraw
    HAS_TRAY = True
except Exception:
    HAS_TRAY = False

try:
    import keyboard
    HAS_HOTKEY = True
except Exception:
    HAS_HOTKEY = False

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROXY_HOST = "127.0.0.1"
PROXY_PORT = 4000

def detect_local_gguf():
    home = os.path.expanduser("~")
    for pat in [os.path.join(home, ".strata", "**", "*.gguf"), os.path.join(home, "AppData", "**", "strata", "**", "*.gguf"), os.path.join(home, "Downloads", "*.gguf")]:
        found = glob.glob(pat, recursive=True)
        if found: return os.path.basename(found[0])
    return None

def port_open(port):
    try:
        with socket.create_connection((PROXY_HOST, port), timeout=0.25): return True
    except OSError:
        return False

def ensure_proxy():
    if not port_open(PROXY_PORT):
        p = os.path.join(BASE_DIR, "proxy_hibrido.py")
        if os.path.exists(p):
            subprocess.Popen([sys.executable, p], creationflags=0x08000000)

def send_cfg(data):
    def _w():
        try:
            url = f"http://{PROXY_HOST}:{PROXY_PORT}/config"
            req = urllib.request.Request(url, data=json.dumps(data).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
            urllib.request.urlopen(req, timeout=1.0)
        except Exception:
            pass
    threading.Thread(target=_w, daemon=True).start()

def connect_opencode_auto():
    cfg_dir = os.path.join(os.path.expanduser("~"), ".config", "opencode")
    os.makedirs(cfg_dir, exist_ok=True)
    cfg_file = os.path.join(cfg_dir, "opencode.json")
    data = {}
    if os.path.exists(cfg_file):
        try:
            with open(cfg_file, "r", encoding="utf-8") as f: data = json.load(f)
        except Exception:
            data = {}
    data.setdefault("provider", {})
    data["provider"]["hybrid-cockpit"] = {
        "npm": "@ai-sdk/openai-compatible",
        "name": "OpenCode Neuro-Symbolic Hybrid v4.2",
        "options": {"baseURL": f"http://{PROXY_HOST}:{PROXY_PORT}/v1", "apiKey": "strata"},
        "models": {"hybrid-neuro-symbolic-v4": {"name": "Neuro-Symbolic PC + Cloud v4.2"}}
    }
    data["model"] = "hybrid-cockpit/hybrid-neuro-symbolic-v4"
    with open(cfg_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return cfg_file

TRANSLATIONS = {
    "PT": {
        "sub": "Arquitetura Neuro-Simbólica v4.2 • PC Preciso (1B–4B) + Rede Produtiva",
        "status_title": "Pipeline Neuro-Simbólico em Tempo Real",
        "model_lbl": "Micro-IA Local (Strata / Ollama):",
        "key_btn": "🔑 Chave API Rede",
        "open_btn": "🚀 Abrir OpenCode",
        "m_hybrid": "⚡ Modo Neuro-Simbólico (Cálculo/AST no PC + Rede)",
        "m_cloud": "🌐 Forçar Modo Nuvem (Conecta & Abre OpenCode)",
        "m_local": "🔒 Somente Arquivo Local no PC (100% Offline)",
        "tray_btn": "🔽 Minimizar para Bandeja (Ctrl+Alt+H)",
        "ready": "Pronto • Validação Simbólica AST/Math ativa"
    },
    "EN": {
        "sub": "Neuro-Symbolic Architecture v4.2 • Exact PC (1B–4B) + Productive Cloud",
        "status_title": "Live Neuro-Symbolic Pipeline",
        "model_lbl": "Local Micro-AI (Strata / Ollama):",
        "key_btn": "🔑 Cloud API Key",
        "open_btn": "🚀 Launch OpenCode",
        "m_hybrid": "⚡ Neuro-Symbolic Mode (PC Math/AST + Cloud)",
        "m_cloud": "🌐 Force Cloud Mode (Link & Launch OpenCode)",
        "m_local": "🔒 Local PC File Only (100% Offline)",
        "tray_btn": "🔽 Minimize to Tray (Ctrl+Alt+H)",
        "ready": "Ready • Symbolic AST/Math validation active"
    }
}

current_lang = "PT" if (locale.getdefaultlocale()[0] or "").upper().startswith("PT") else "EN"
detected_gguf = detect_local_gguf()
ensure_proxy()

root = tk.Tk()
root.title("OpenCode Hybrid • Neuro-Symbolic Cockpit v4.2")
root.geometry("510x580")
root.configure(bg="#0d1117")
root.resizable(False, False)

hdr = tk.Frame(root, bg="#0d1117")
hdr.pack(fill="x", padx=22, pady=(16, 4))
tk.Label(hdr, text="⚡ Neuro-Symbolic Hybrid v4.2", font=("Segoe UI", 14, "bold"), fg="#f0f6fc", bg="#0d1117").pack(side="left")

lang_var = tk.StringVar(value=current_lang)
lang_menu = ttk.Combobox(hdr, textvariable=lang_var, values=["PT", "EN"], width=4, state="readonly")
lang_menu.pack(side="right")

sub_lbl = tk.Label(root, font=("Segoe UI", 9), fg="#8b949e", bg="#0d1117")
sub_lbl.pack(padx=22, anchor="w")

card = tk.Frame(root, bg="#161b22", highlightbackground="#238636", highlightthickness=1)
card.pack(fill="x", padx=22, pady=(12, 8))
status_title_lbl = tk.Label(card, font=("Segoe UI", 9, "bold"), fg="#3fb950", bg="#161b22")
status_title_lbl.pack(anchor="w", padx=12, pady=(8, 2))
engine_lbl = tk.Label(card, text="PC Local: Verificando...  |  Rede: Verificando...", font=("Segoe UI", 9, "bold"), fg="#f0f6fc", bg="#161b22")
engine_lbl.pack(anchor="w", padx=12)
sym_lbl = tk.Label(card, text=f"Validação Simbólica: AST/MATH READY  •  Arquivo: {detected_gguf or 'Strata (8080)'}", font=("Segoe UI", 8), fg="#3fb950", bg="#161b22")
sym_lbl.pack(anchor="w", padx=12)
perf_lbl = tk.Label(card, text="Velocidade: -- ms  |  Tokens Poupados: 0  |  Rota: READY", font=("Segoe UI", 8), fg="#8b949e", bg="#161b22")
perf_lbl.pack(anchor="w", padx=12, pady=(2, 8))

m_frame = tk.Frame(root, bg="#161b22", highlightbackground="#30363d", highlightthickness=1)
m_frame.pack(fill="x", padx=22, pady=6)
model_lbl = tk.Label(m_frame, font=("Segoe UI", 9, "bold"), fg="#58a6ff", bg="#161b22")
model_lbl.pack(anchor="w", padx=12, pady=(8, 4))

row_m = tk.Frame(m_frame, bg="#161b22")
row_m.pack(fill="x", padx=12, pady=(0, 8))

models_list = ["mistral-5-nemochonk-nano", "inkling-2-mini", "qwen3.8-flash-next", "qwen4-35b-a3b", "qwen2.5-coder:1.5b"]
model_var = tk.StringVar(value=models_list[0])
model_box = ttk.Combobox(row_m, textvariable=model_var, values=models_list, width=21, state="readonly")
model_box.pack(side="left", padx=(0, 4))
model_box.bind("<<ComboboxSelected>>", lambda e: send_cfg({"local_model": model_var.get()}))

status_lbl = tk.Label(root, font=("Segoe UI", 9), fg="#3fb950", bg="#0d1117")

def ask_api_key():
    key = simpledialog.askstring("OpenRouter API Key", "Cole sua chave gratuita do OpenRouter (sk-or-v1-...):", show="*")
    if key and key.strip():
        k = key.strip()
        send_cfg({"api_key": k})
        subprocess.run(["powershell", "-NoProfile", "-Command", f'[Environment]::SetEnvironmentVariable("OPENROUTER_API_KEY", "{k}", "User")'], creationflags=0x08000000)
        status_lbl.config(text="🔑 Chave OpenRouter salva! Modo Nuvem pronto para uso.", fg="#3fb950")

def launch_opencode():
    connect_opencode_auto()
    subprocess.Popen(["cmd.exe", "/c", "start", "OpenCode Hybrid", "/D", BASE_DIR, "cmd.exe", "/k", "opencode"])
    status_lbl.config(text="🚀 OpenCode conectado ao Proxy Híbrido e aberto!", fg="#58a6ff")

key_btn = tk.Button(row_m, font=("Segoe UI", 8, "bold"), fg="#f0f6fc", bg="#21262d", relief="flat", cursor="hand2", padx=6, pady=4, command=ask_api_key)
key_btn.pack(side="left", expand=True, fill="x", padx=2)

open_btn = tk.Button(row_m, font=("Segoe UI", 8, "bold"), fg="#0d1117", bg="#3fb950", relief="flat", cursor="hand2", padx=6, pady=4, command=launch_opencode)
open_btn.pack(side="right", expand=True, fill="x", padx=2)

def set_hybrid():
    ensure_proxy()
    send_cfg({"mode": "HYBRID_NEURO_SYMBOLIC"})
    launch_opencode()
    launch_opencode()
    status_lbl.config(text="⚡ Modo Neuro-Simbólico ativo e OpenCode aberto!", fg="#3fb950")

def set_cloud():
    ensure_proxy()
    send_cfg({"mode": "CLOUD_ONLY"})
    launch_opencode()

def set_local():
    ensure_proxy()
    send_cfg({"mode": "LOCAL_ONLY"})
    status_lbl.config(text="🔒 Somente Arquivo Local no PC: 100% offline e exato!", fg="#a371f7")

def toggle_win():
    if root.state() == "withdrawn":
        root.deiconify()
        root.lift()
    else:
        root.withdraw()

def make_btn(color, cmd):
    b = tk.Button(root, font=("Segoe UI", 9, "bold"), fg=color, bg="#161b22", activebackground="#21262d", activeforeground=color, relief="flat", bd=0, highlightbackground="#30363d", highlightthickness=1, cursor="hand2", pady=8, command=cmd)
    b.pack(fill="x", padx=22, pady=4)
    return b

btn_hybrid = make_btn("#3fb950", set_hybrid)
btn_cloud = make_btn("#58a6ff", set_cloud)
btn_local = make_btn("#a371f7", set_local)
btn_tray = make_btn("#8b949e", toggle_win)
status_lbl.pack(pady=(8, 0))

if HAS_TRAY:
    img = Image.new("RGB", (64, 64), "#0d1117")
    d = ImageDraw.Draw(img)
    d.ellipse((10, 10, 54, 54), fill="#3fb950")
    menu = pystray.Menu(
        pystray.MenuItem("Abrir / Ocultar (Ctrl+Alt+H)", lambda i, it: root.after(0, toggle_win)),
        pystray.MenuItem("Abrir OpenCode", lambda i, it: root.after(0, launch_opencode)),
        pystray.MenuItem("Sair", lambda i, it: (i.stop(), root.after(0, root.destroy)))
    )
    threading.Thread(target=pystray.Icon("HybridNeuro", img, "Neuro-Symbolic Hybrid v4.2", menu).run, daemon=True).start()

if HAS_HOTKEY:
    try:
        keyboard.add_hotkey("ctrl+alt+h", lambda: root.after(0, toggle_win))
    except Exception:
        pass

def apply_lang(event=None):
    global current_lang
    current_lang = lang_var.get()
    t = TRANSLATIONS[current_lang]
    sub_lbl.config(text=t["sub"])
    status_title_lbl.config(text=t["status_title"])
    model_lbl.config(text=t["model_lbl"])
    key_btn.config(text=t["key_btn"])
    open_btn.config(text=t["open_btn"])
    btn_hybrid.config(text=t["m_hybrid"])
    btn_cloud.config(text=t["m_cloud"])
    btn_local.config(text=t["m_local"])
    btn_tray.config(text=t["tray_btn"])
    status_lbl.config(text=t["ready"])

def poll_stats():
    strata_ok = port_open(8080) or port_open(11434)
    pc_txt = "ONLINE" if strata_ok else "Standby"
    try:
        url = f"http://{PROXY_HOST}:{PROXY_PORT}/stats"
        with urllib.request.urlopen(url, timeout=0.4) as r:
            st = json.loads(r.read().decode("utf-8"))
            cloud_txt = "KEY OK" if st.get("has_key") else "Sem Key (Clique 🔑)"
            engine_lbl.config(text=f"PC Local: {pc_txt}  |  Rede: {cloud_txt}")
            sym_lbl.config(text=f"Validação: {st.get('symbolic_status')}  •  Arquivo: {detected_gguf or 'Strata (8080)'}")
            perf_lbl.config(text=f"Velocidade: {st.get('avg_ms',0)} ms  |  Tokens Poupados: {st.get('tokens_saved',0):,}  |  {st.get('last_action')}")
    except Exception:
        pass
    root.after(2000, poll_stats)

lang_menu.bind("<<ComboboxSelected>>", apply_lang)
apply_lang()
poll_stats()
root.mainloop()