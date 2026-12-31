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
VERSION = "5.0.0"

LOCAL_PROFILES = {
    "MICRO_IA_RAPIDA": {"label_pt": "Micro-IA Rápida (1B–4B)", "label_en": "Fast Micro-AI (1B–4B)", "label_es": "Micro-IA Rápida (1B–4B)"},
    "125B_COMPRIMIDO": {"label_pt": "125B Comprimido (Esboço 120 tok)", "label_en": "125B Compressed (Draft 120 tok)", "label_es": "125B Comprimido (Esbozo 120 tok)"}
}

def detect_local_gguf():
    home = os.path.expanduser("~")
    for pat in [os.path.join(home, ".strata", "**", "*.gguf"), os.path.join(home, "AppData", "**", "strata", "**", "*.gguf"), os.path.join(home, "Downloads", "*.gguf")]:
        try:
            found = glob.glob(pat, recursive=True)
            if found: return os.path.basename(found[0])
        except Exception:
            continue
    return None

def port_open(port):
    try:
        with socket.create_connection((PROXY_HOST, port), timeout=0.15): return True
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
        "name": f"OpenCode Neuro-Symbolic Hybrid v{VERSION}",
        "options": {"baseURL": f"http://{PROXY_HOST}:{PROXY_PORT}/v1", "apiKey": os.environ.get("OPENROUTER_API_KEY", "strata")},
        "models": {f"hybrid-neuro-symbolic-v5": {"name": f"Neuro-Symbolic PC + Cloud v{VERSION}"}}
    }
    data["model"] = f"hybrid-cockpit/hybrid-neuro-symbolic-v5"
    with open(cfg_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return cfg_file

TRANSLATIONS = {
    "PT": {
        "sub": f"Arquitetura Neuro-Simbólica v{VERSION} • PC Preciso (1B–4B) + Rede Produtiva",
        "status_title": "Pipeline Neuro-Simbólico em Tempo Real",
        "profile_lbl": "Perfil de Inferência Local:",
        "key_btn": "🔑 Chave API Rede",
        "open_btn": "🚀 Abrir OpenCode",
        "m_hybrid": "⚡ Modo Neuro-Simbólico (Cálculo/AST no PC + Rede)",
        "m_cloud": "🌐 Forçar Modo Nuvem (Conecta & Abre OpenCode)",
        "m_local": "🔒 Somente Arquivo Local no PC (100% Offline)",
        "tray_btn": "🔽 Minimizar para Bandeja (Ctrl+Alt+H)",
        "ready": "Pronto • Validação Simbólica AST/Math ativa",
        "pc": "PC Local", "net": "Rede", "valid": "Última Validação Simbólica",
        "lat": "Latência Média", "saved": "Tokens Economizados", "route": "Rota"
    },
    "EN": {
        "sub": f"Neuro-Symbolic Architecture v{VERSION} • Exact PC (1B–4B) + Productive Cloud",
        "status_title": "Live Neuro-Symbolic Pipeline",
        "profile_lbl": "Local Inference Profile:",
        "key_btn": "🔑 Cloud API Key",
        "open_btn": "🚀 Launch OpenCode",
        "m_hybrid": "⚡ Neuro-Symbolic Mode (PC Math/AST + Cloud)",
        "m_cloud": "🌐 Force Cloud Mode (Link & Launch OpenCode)",
        "m_local": "🔒 Local PC File Only (100% Offline)",
        "tray_btn": "🔽 Minimize to Tray (Ctrl+Alt+H)",
        "ready": "Ready • Symbolic AST/Math validation active",
        "pc": "Local PC", "net": "Cloud", "valid": "Last Symbolic Validation",
        "lat": "Avg Latency", "saved": "Tokens Saved", "route": "Route"
    },
    "ES": {
        "sub": f"Arquitectura Neuro-Simbólica v{VERSION} • PC Preciso (1B–4B) + Nube Productiva",
        "status_title": "Pipeline Neuro-Simbólico en Tiempo Real",
        "profile_lbl": "Perfil de Inferencia Local:",
        "key_btn": "🔑 Clave API Nube",
        "open_btn": "🚀 Abrir OpenCode",
        "m_hybrid": "⚡ Modo Neuro-Simbólico (Cálculo/AST en PC + Nube)",
        "m_cloud": "🌐 Forzar Modo Nube (Conecta & Abre OpenCode)",
        "m_local": "🔒 Solo Archivo Local en PC (100% Offline)",
        "tray_btn": "🔽 Minimizar a Bandeja (Ctrl+Alt+H)",
        "ready": "Listo • Validación Simbólica AST/Math activa",
        "pc": "PC Local", "net": "Nube", "valid": "Última Validación Simbólica",
        "lat": "Latencia Media", "saved": "Tokens Ahorrados", "route": "Ruta"
    }
}

current_lang = "PT" if (locale.getdefaultlocale()[0] or "").upper().startswith("PT") else ("ES" if (locale.getdefaultlocale()[0] or "").upper().startswith("ES") else "EN")
detected_gguf = detect_local_gguf()
ensure_proxy()

root = tk.Tk()
root.title(f"OpenCode Hybrid • Neuro-Symbolic Cockpit v{VERSION}")
root.geometry("510x620")
root.configure(bg="#0d1117")
root.resizable(False, False)

hdr = tk.Frame(root, bg="#0d1117")
hdr.pack(fill="x", padx=22, pady=(16, 4))
tk.Label(hdr, text=f"⚡ Neuro-Symbolic Hybrid v{VERSION}", font=("Segoe UI", 14, "bold"), fg="#f0f6fc", bg="#0d1117").pack(side="left")

lang_var = tk.StringVar(value=current_lang)
lang_menu = ttk.Combobox(hdr, textvariable=lang_var, values=["PT", "EN", "ES"], width=4, state="readonly")
lang_menu.pack(side="right")

sub_lbl = tk.Label(root, font=("Segoe UI", 9), fg="#8b949e", bg="#0d1117")
sub_lbl.pack(padx=22, anchor="w")

card = tk.Frame(root, bg="#161b22", highlightbackground="#238636", highlightthickness=1)
card.pack(fill="x", padx=22, pady=(12, 8))
status_title_lbl = tk.Label(card, font=("Segoe UI", 9, "bold"), fg="#3fb950", bg="#161b22")
status_title_lbl.pack(anchor="w", padx=12, pady=(8, 2))
engine_lbl = tk.Label(card, text="PC Local: Verificando...  |  Rede: Verificando...", font=("Segoe UI", 9, "bold"), fg="#f0f6fc", bg="#161b22")
engine_lbl.pack(anchor="w", padx=12)
sym_lbl = tk.Label(card, text="Validação: AST/MATH READY", font=("Segoe UI", 8), fg="#3fb950", bg="#161b22")
sym_lbl.pack(anchor="w", padx=12)
perf_lbl = tk.Label(card, text="Latência: -- ms  |  Tokens: 0  |  Rota: READY", font=("Segoe UI", 8), fg="#8b949e", bg="#161b22")
perf_lbl.pack(anchor="w", padx=12, pady=(2, 8))

# ── Seletor de Perfil Local (v5.0.0) ──
m_frame = tk.Frame(root, bg="#161b22", highlightbackground="#30363d", highlightthickness=1)
m_frame.pack(fill="x", padx=22, pady=6)
profile_lbl = tk.Label(m_frame, font=("Segoe UI", 9, "bold"), fg="#58a6ff", bg="#161b22")
profile_lbl.pack(anchor="w", padx=12, pady=(8, 4))

row_p = tk.Frame(m_frame, bg="#161b22")
row_p.pack(fill="x", padx=12, pady=(0, 8))

profile_keys = list(LOCAL_PROFILES.keys())

def profile_label(key):
    p = LOCAL_PROFILES[key]
    return p.get(f"label_{current_lang.lower()}", p["label_pt"])

profile_var = tk.StringVar(value=LOCAL_PROFILES["MICRO_IA_RAPIDA"]["label_pt"])
profile_box = ttk.Combobox(row_p, textvariable=profile_var, values=[LOCAL_PROFILES[k]["label_pt"] for k in profile_keys], width=30, state="readonly")
profile_box.pack(side="left", fill="x", expand=True)

def on_profile_change(event=None):
    selected_label = profile_var.get()
    for k in profile_keys:
        if LOCAL_PROFILES[k]["label_pt"] == selected_label:
            send_cfg({"local_profile": k})
            status_lbl.config(text=f"⚡ Perfil local alterado: {LOCAL_PROFILES[k]['label_pt']}", fg="#58a6ff")
            break

profile_box.bind("<<ComboboxSelected>>", on_profile_change)

row_m = tk.Frame(m_frame, bg="#161b22")
row_m.pack(fill="x", padx=12, pady=(0, 8))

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

def makeBtn(color, cmd):
    b = tk.Button(root, font=("Segoe UI", 9, "bold"), fg=color, bg="#161b22", activebackground="#21262d", activeforeground=color, relief="flat", bd=0, highlightbackground="#30363d", highlightthickness=1, cursor="hand2", pady=8, command=cmd)
    b.pack(fill="x", padx=22, pady=4)
    return b

btn_hybrid = makeBtn("#3fb950", set_hybrid)
btn_cloud = makeBtn("#58a6ff", set_cloud)
btn_local = makeBtn("#a371f7", set_local)
btn_tray = makeBtn("#8b949e", toggle_win)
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
    threading.Thread(target=pystray.Icon(f"HybridNeuro{VERSION}", img, f"Neuro-Symbolic Hybrid v{VERSION}", menu).run, daemon=True).start()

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
    profile_lbl.config(text=t["profile_lbl"])
    key_btn.config(text=t["key_btn"])
    open_btn.config(text=t["open_btn"])
    btn_hybrid.config(text=t["m_hybrid"])
    btn_cloud.config(text=t["m_cloud"])
    btn_local.config(text=t["m_local"])
    btn_tray.config(text=t["tray_btn"])
    status_lbl.config(text=t["ready"])
    profile_box.config(values=[LOCAL_PROFILES[k][f"label_{current_lang.lower()}"] for k in profile_keys])
    selected_key = None
    for k in profile_keys:
        if LOCAL_PROFILES[k]["label_pt"] == profile_var.get() or LOCAL_PROFILES[k][f"label_{current_lang.lower()}"] == profile_var.get():
            selected_key = k
            break
    if selected_key:
        profile_var.set(LOCAL_PROFILES[selected_key][f"label_{current_lang.lower()}"])

def poll_stats():
    strata_ok = port_open(8080) or port_open(11434)
    t = TRANSLATIONS[current_lang]
    pc_txt = "ONLINE" if strata_ok else "Standby"
    try:
        url = f"http://{PROXY_HOST}:{PROXY_PORT}/stats"
        with urllib.request.urlopen(url, timeout=0.4) as r:
            st = json.loads(r.read().decode("utf-8"))
            net_txt = "KEY OK" if st.get("has_key") else "Sem Key (Clique 🔑)"
            sym_status = st.get("symbolic_status", "READY")
            avg_ms = st.get("avg_ms", 0)
            tokens_saved = st.get("tokens_saved", 0)
            last_route = st.get("last_route", "IDLE")
            local_profile = st.get("local_profile", "MICRO_IA_RAPIDA")
            profile_desc = LOCAL_PROFILES.get(local_profile, {}).get(f"label_{current_lang.lower()}", local_profile)
            engine_lbl.config(text=f"{t['pc']}: {pc_txt}  |  {t['net']}: {net_txt}")
            sym_lbl.config(text=f"{t['valid']}: {sym_status}  •  Arquivo: {detected_gguf or 'Strata (8080)'}")
            perf_lbl.config(text=f"{t['lat']}: {avg_ms} ms  |  {t['saved']}: {tokens_saved:,}  |  {t['route']}: {last_route}  •  Perfil: {profile_desc}")
    except Exception:
        engine_lbl.config(text=f"{t['pc']}: {pc_txt}  |  {t['net']}: --")
    root.after(2000, poll_stats)

lang_menu.bind("<<ComboboxSelected>>", apply_lang)
apply_lang()
poll_stats()
root.mainloop()
