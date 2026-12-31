import ctypes
import json
import os
import socket
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk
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

CLEANUP_PS = (
    "$apps = @('chrome','msedge','brave','opera','firefox','Discord','Spotify','steam','EpicGamesLauncher','Teams','OneDrive');"
    "foreach ($a in $apps) { Get-Process -Name $a -ErrorAction SilentlyContinue | Stop-Process -Force };"
    "ipconfig /flushdns | Out-Null; [System.GC]::Collect()"
)

STOP_PS = (
    "Get-Process | Where-Object { $_.ProcessName -match 'strata|opencode|bun|node|llama' } | Stop-Process -Force -ErrorAction SilentlyContinue;"
    "ipconfig /flushdns | Out-Null; [System.GC]::Collect(); [System.GC]::WaitForPendingFinalizers()"
)

class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]

def get_ram_info():
    stat = MEMORYSTATUSEX()
    stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
    total = stat.ullTotalPhys / (1024 ** 3)
    avail = stat.ullAvailPhys / (1024 ** 3)
    used = total - avail
    return used, avail, total, stat.dwMemoryLoad

def port_open(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.25):
            return True
    except OSError:
        return False

def ensure_proxy_running():
    if not port_open(4000):
        proxy_script = os.path.join(BASE_DIR, "proxy_hibrido.py")
        if os.path.exists(proxy_script):
            subprocess.Popen([sys.executable, proxy_script], creationflags=0x08000000)

def send_proxy_config(data):
    def _worker():
        try:
            req = urllib.request.Request(
                "http://127.0.0.1:4000/stats",
                data=json.dumps(data).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            urllib.request.urlopen(req, timeout=1.0)
        except Exception:
            pass
    threading.Thread(target=_worker, daemon=True).start()

TRANSLATIONS = {
    "PT": {
        "sub": "Cockpit Híbrido v3.0 • Roteamento Semântico & Telemetria (Ctrl+Alt+H)",
        "ram_title": "Memória do Sistema (Ao Vivo)",
        "ram_fmt": "Em uso: {used:.1f} GB  |  Livre: {avail:.1f} GB  ({pct}%)",
        "eco_title": "Economia Híbrida em Tempo Real",
        "preset_lbl": "Preset de Hardware:",
        "auto_t": "🤖 Modo Auto-Semântico (Recomendado)",
        "cloud_t": "⚡ Forçar Modo Nuvem (API Rápida 1.4s)",
        "local_t": "🧠 Forçar Modo Local 125B (100% Offline)",
        "free_t": "🧹 Limpar 19.5GB RAM & Encerrar IA",
        "tray_t": "🔽 Minimizar para Bandeja (Tray)",
        "ready": "Pronto • Proxy v3.0 ativo em http://127.0.0.1:4000"
    },
    "EN": {
        "sub": "Hybrid Cockpit v3.0 • Semantic Routing & Telemetry (Ctrl+Alt+H)",
        "ram_title": "System Memory (Live)",
        "ram_fmt": "Used: {used:.1f} GB  |  Free: {avail:.1f} GB  ({pct}%)",
        "eco_title": "Real-Time Hybrid Savings",
        "preset_lbl": "Hardware Preset:",
        "auto_t": "🤖 Auto-Semantic Mode (Recommended)",
        "cloud_t": "⚡ Force Cloud Mode (1.4s Fast API)",
        "local_t": "🧠 Force Local 125B Mode (100% Offline)",
        "free_t": "🧹 Reclaim 19.5GB RAM & Stop AI",
        "tray_t": "🔽 Minimize to System Tray",
        "ready": "Ready • Proxy v3.0 active at http://127.0.0.1:4000"
    }
}

current_lang = "PT"
ensure_proxy_running()

root = tk.Tk()
root.title("OpenCode + Strata Hybrid Cockpit v3.0")
root.geometry("490x630")
root.configure(bg="#0d1117")
root.resizable(False, False)

hdr = tk.Frame(root, bg="#0d1117")
hdr.pack(fill="x", padx=22, pady=(16, 6))
tk.Label(hdr, text="⚡ OpenCode + Strata Cockpit", font=("Segoe UI", 14, "bold"), fg="#f0f6fc", bg="#0d1117").pack(side="left")

lang_var = tk.StringVar(value=current_lang)
lang_menu = ttk.Combobox(hdr, textvariable=lang_var, values=["PT", "EN"], width=4, state="readonly")
lang_menu.pack(side="right")

sub_lbl = tk.Label(root, font=("Segoe UI", 9), fg="#8b949e", bg="#0d1117")
sub_lbl.pack(padx=22, anchor="w")

ram_card = tk.Frame(root, bg="#161b22", highlightbackground="#30363d", highlightthickness=1)
ram_card.pack(fill="x", padx=22, pady=(12, 6))
ram_title_lbl = tk.Label(ram_card, font=("Segoe UI", 9, "bold"), fg="#58a6ff", bg="#161b22")
ram_title_lbl.pack(anchor="w", padx=12, pady=(8, 2))
ram_val_lbl = tk.Label(ram_card, font=("Segoe UI", 10), fg="#c9d1d9", bg="#161b22")
ram_val_lbl.pack(anchor="w", padx=12, pady=(0, 8))

eco_card = tk.Frame(root, bg="#161b22", highlightbackground="#238636", highlightthickness=1)
eco_card.pack(fill="x", padx=22, pady=6)
eco_title_lbl = tk.Label(eco_card, font=("Segoe UI", 9, "bold"), fg="#3fb950", bg="#161b22")
eco_title_lbl.pack(anchor="w", padx=12, pady=(8, 2))
eco_val_lbl = tk.Label(eco_card, text="Tokens Poupados: 0  |  Economia: $0.0000  |  Cache: 0", font=("Segoe UI", 9, "bold"), fg="#f0f6fc", bg="#161b22")
eco_val_lbl.pack(anchor="w", padx=12)
route_lbl = tk.Label(eco_card, text="Última Rota: IDLE", font=("Segoe UI", 8), fg="#8b949e", bg="#161b22")
route_lbl.pack(anchor="w", padx=12, pady=(2, 8))

preset_frame = tk.Frame(root, bg="#0d1117")
preset_frame.pack(fill="x", padx=22, pady=8)
preset_lbl = tk.Label(preset_frame, font=("Segoe UI", 9, "bold"), fg="#c9d1d9", bg="#0d1117")
preset_lbl.pack(anchor="w", pady=(0, 4))

p_btns = tk.Frame(preset_frame, bg="#0d1117")
p_btns.pack(fill="x")

status_lbl = tk.Label(root, font=("Segoe UI", 9), fg="#3fb950", bg="#0d1117")

def apply_preset(name, max_bytes, run_clean=False):
    send_proxy_config({"max_cloud_bytes": max_bytes})
    if run_clean:
        subprocess.run(["powershell", "-NoProfile", "-Command", CLEANUP_PS], creationflags=0x08000000)
    status_lbl.config(text=f"Preset ativado: {name} (Limite Nuvem: {max_bytes//1024}KB)", fg="#58a6ff")

for label, b_limit, clean in [
    ("16GB RAM (Eco)", 8192, True),
    ("32GB+ (Ultra 125B)", 24576, False),
    ("Gaming / Silencioso", 4096, True)
]:
    tk.Button(
        p_btns, text=label, font=("Segoe UI", 8, "bold"), fg="#c9d1d9", bg="#21262d",
        activebackground="#30363d", activeforeground="#ffffff", relief="flat", padx=8, pady=5, cursor="hand2",
        command=lambda l=label, m=b_limit, c=clean: apply_preset(l, m, c)
    ).pack(side="left", expand=True, fill="x", padx=2)

def action_auto():
    ensure_proxy_running()
    send_proxy_config({"route_mode": "AUTO"})
    status_lbl.config(text="🤖 Roteamento Semântico Automático ativado!", fg="#3fb950")

def action_cloud():
    ensure_proxy_running()
    send_proxy_config({"route_mode": "FORCE_CLOUD"})
    status_lbl.config(text="⚡ Modo Nuvem (1.4s) forçado no Proxy!", fg="#58a6ff")

def action_local():
    ensure_proxy_running()
    send_proxy_config({"route_mode": "FORCE_LOCAL"})
    subprocess.run(["powershell", "-NoProfile", "-Command", CLEANUP_PS], creationflags=0x08000000)
    status_lbl.config(text="🧠 Modo Local 125B forçado + RAM otimizada!", fg="#a371f7")

def action_free():
    subprocess.run(["powershell", "-NoProfile", "-Command", STOP_PS], creationflags=0x08000000)
    status_lbl.config(text="🧹 Processos pesados encerrados e RAM liberada!", fg="#f85149")

def make_btn(color, cmd):
    btn = tk.Button(
        root, font=("Segoe UI", 9, "bold"), fg=color, bg="#161b22",
        activebackground="#21262d", activeforeground=color, relief="flat", bd=0,
        highlightbackground="#30363d", highlightthickness=1, cursor="hand2", pady=8, command=cmd
    )
    btn.pack(fill="x", padx=22, pady=4)
    return btn

btn_auto = make_btn("#3fb950", action_auto)
btn_cloud = make_btn("#58a6ff", action_cloud)
btn_local = make_btn("#a371f7", action_local)
btn_free = make_btn("#f85149", action_free)

def toggle_window():
    if root.state() == "withdrawn":
        root.deiconify()
        root.lift()
    else:
        root.withdraw()

def setup_tray():
    if not HAS_TRAY:
        return
    img = Image.new("RGB", (64, 64), "#0d1117")
    d = ImageDraw.Draw(img)
    d.ellipse((10, 10, 54, 54), fill="#58a6ff")
    d.rectangle((26, 20, 38, 44), fill="#0d1117")

    menu = pystray.Menu(
        pystray.MenuItem("Abrir / Ocultar Cockpit (Ctrl+Alt+H)", lambda icon, item: root.after(0, toggle_window)),
        pystray.MenuItem("Modo Auto-Semântico", lambda icon, item: root.after(0, action_auto)),
        pystray.MenuItem("Limpar RAM Agora", lambda icon, item: root.after(0, action_free)),
        pystray.MenuItem("Sair", lambda icon, item: (icon.stop(), root.after(0, root.destroy)))
    )
    icon = pystray.Icon("OpenCodeCockpit", img, "OpenCode + Strata Cockpit v3.0", menu)
    threading.Thread(target=icon.run, daemon=True).start()

btn_tray = make_btn("#8b949e", toggle_window)
status_lbl.pack(pady=(8, 0))

if HAS_HOTKEY:
    try:
        keyboard.add_hotkey("ctrl+alt+h", lambda: root.after(0, toggle_window))
    except Exception:
        pass

setup_tray()

def apply_language(event=None):
    global current_lang
    current_lang = lang_var.get()
    t = TRANSLATIONS[current_lang]
    sub_lbl.config(text=t["sub"])
    ram_title_lbl.config(text=t["ram_title"])
    eco_title_lbl.config(text=t["eco_title"])
    preset_lbl.config(text=t["preset_lbl"])
    btn_auto.config(text=t["auto_t"])
    btn_cloud.config(text=t["cloud_t"])
    btn_local.config(text=t["local_t"])
    btn_free.config(text=t["free_t"])
    btn_tray.config(text=t["tray_t"])
    status_lbl.config(text=t["ready"])

def update_telemetry():
    used, avail, total, pct = get_ram_info()
    t = TRANSLATIONS[current_lang]
    ram_val_lbl.config(text=t["ram_fmt"].format(used=used, avail=avail, pct=pct))
    try:
        with urllib.request.urlopen("http://127.0.0.1:4000/stats", timeout=0.4) as r:
            st = json.loads(r.read().decode("utf-8"))
            mb_saved = st.get("bytes_filtered", 0) / (1024 * 1024)
            eco_val_lbl.config(
                text=f"Tokens: {st.get('tokens_saved',0):,}  |  Poupado: ${st.get('usd_saved',0.0):.4f}  |  Cache: {st.get('cache_hits',0)} ({mb_saved:.1f} MB)"
            )
            route_lbl.config(text=f"Modo: {st.get('route_mode')}  •  Última Rota: {st.get('last_route')}")
    except Exception:
        pass
    root.after(2000, update_telemetry)

lang_menu.bind("<<ComboboxSelected>>", apply_language)
apply_language()
update_telemetry()
root.mainloop()