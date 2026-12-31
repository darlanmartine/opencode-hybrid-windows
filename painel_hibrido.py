import socket as _sock
def _check_worker_port():
    try:
        with _sock.create_connection(('127.0.0.1', 8080), timeout=0.25): return True
    except OSError: return False
import ctypes
import locale
import os
import subprocess
import tkinter as tk
from tkinter import ttk

USER_DIR = os.path.expanduser("~")
CONS = 0x00000010

CLEANUP_PS = (
    " = @('chrome','msedge','brave','opera','firefox','Discord','Spotify','steam','EpicGamesLauncher','Teams','OneDrive');"
    "foreach ( in ) { Get-Process -Name  -ErrorAction SilentlyContinue | Stop-Process -Force };"
    "ipconfig /flushdns | Out-Null; [System.GC]::Collect()"
)

STOP_PS = (
    "Get-Process | Where-Object { .ProcessName -match 'strata|opencode|bun|node|llama' } | Stop-Process -Force -ErrorAction SilentlyContinue;"
    "ipconfig /flushdns | Out-Null; [System.GC]::Collect(); [System.GC]::WaitForPendingFinalizers()"
)

TRANSLATIONS = {
    "EN": {
        "sub": "Universal Hybrid AI Control Panel (All World Languages)",
        "ram_title": "System Memory (Live)",
        "ram_fmt": "Used: {used:.1f} GB  |  Free: {avail:.1f} GB  ({pct}%)",
        "cloud_t": "⚡ Cloud Mode (Free / High-Speed API)",
        "cloud_s": "1.4s responses • Zero GPU usage • Keeps browser open",
        "local_t": "🧠 Local 125B Mode (Strata Offline)",
        "local_s": "100% Offline • Zero data usage • Unlimited tokens",
        "free_t": "🧹 Free RAM & Stop Local AI",
        "free_s": "Kills background LLM processes & flushes DNS cache",
        "ready": "Ready (Auto-language active)",
        "msg_cloud": "Cloud Mode started (OpenRouter / Groq)",
        "msg_local_run": "Freeing RAM & launching Strata 125B...",
        "msg_local_ok": "Local 125B Mode active (100% Offline)",
        "msg_free_run": "Reclaiming RAM/VRAM...",
        "msg_free_ok": "Memory reclaimed & local processes stopped!",
    },
    "PT": {
        "sub": "Painel de Controle Híbrido Universal (Todos os Idiomas)",
        "ram_title": "Memória RAM em Tempo Real",
        "ram_fmt": "Usada: {used:.1f} GB  |  Livre: {avail:.1f} GB  ({pct}%)",
        "cloud_t": "⚡ Modo Nuvem (API Gratuita / Alta Velocidade)",
        "cloud_s": "Respostas em 1,4s • Zero uso de GPU • Mantém navegador aberto",
        "local_t": "🧠 Modo Local 125B (Strata 100% Offline)",
        "local_s": "Sem gasto de internet • Privacidade total • Tokens ilimitados",
        "free_t": "🧹 Liberar Memória & Encerrar IA Local",
        "free_s": "Encerra processos pesados em segundo plano e limpa cache DNS",
        "ready": "Pronto (Idioma automático ativo)",
        "msg_cloud": "Modo Nuvem iniciado com sucesso!",
        "msg_local_run": "Liberando RAM e iniciando Strata 125B...",
        "msg_local_ok": "Modo Local 125B ativo (100% Offline)",
        "msg_free_run": "Liberando memória RAM e VRAM...",
        "msg_free_ok": "Memória liberada e processos locais encerrados!",
    },
    "ES": {
        "sub": "Panel de Control Híbrido Universal (Todos los Idiomas)",
        "ram_title": "Memoria RAM en Tiempo Real",
        "ram_fmt": "Usada: {used:.1f} GB  |  Libre: {avail:.1f} GB  ({pct}%)",
        "cloud_t": "⚡ Modo Nube (API Gratuita / Alta Velocidad)",
        "cloud_s": "Respuestas en 1.4s • Sin uso de GPU • Mantiene navegador abierto",
        "local_t": "🧠 Modo Local 125B (Strata 100% Offline)",
        "local_s": "Sin consumo de datos • Privacidad total • Tokens ilimitados",
        "free_t": "🧹 Liberar Memoria y Cerrar IA Local",
        "free_s": "Detiene procesos locales ocultos y limpia caché DNS",
        "ready": "Listo (Idioma automático activo)",
        "msg_cloud": "¡Modo Nube iniciado correctamente!",
        "msg_local_run": "Liberando RAM e iniciando Strata 125B...",
        "msg_local_ok": "Modo Local 125B activo (100% Offline)",
        "msg_free_run": "Liberando memoria RAM y VRAM...",
        "msg_free_ok": "¡Memoria liberada y procesos detenidos!",
    },
    "FR": {
        "sub": "Panneau de Contrôle Hybride Universel (Toutes Langues)",
        "ram_title": "Mémoire RAM en Temps Réel",
        "ram_fmt": "Utilisée: {used:.1f} Go  |  Libre: {avail:.1f} Go  ({pct}%)",
        "cloud_t": "⚡ Mode Cloud (API Gratuite / Haute Vitesse)",
        "cloud_s": "Réponses en 1.4s • Zéro GPU • Garde le navigateur ouvert",
        "local_t": "🧠 Mode Local 125B (Strata 100% Hors-Ligne)",
        "local_s": "Zéro data utilisée • Confidentialité totale • Illimité",
        "free_t": "🧹 Libérer la RAM & Arrêter l'IA Locale",
        "free_s": "Arrête les processus LLM locaux et vide le cache DNS",
        "ready": "Prêt (Langue automatique active)",
        "msg_cloud": "Mode Cloud démarré !",
        "msg_local_run": "Libération de la RAM et lancement de Strata...",
        "msg_local_ok": "Mode Local 125B actif (Hors-ligne)",
        "msg_free_run": "Libération de la mémoire...",
        "msg_free_ok": "Mémoire libérée avec succès !",
    },
    "DE": {
        "sub": "Universelles Hybrid-KI-Kontrollfeld (Alle Sprachen)",
        "ram_title": "Systemspeicher (Live)",
        "ram_fmt": "Belegt: {used:.1f} GB  |  Frei: {avail:.1f} GB  ({pct}%)",
        "cloud_t": "⚡ Cloud-Modus (Kostenlose High-Speed-API)",
        "cloud_s": "1,4s Antworten • Keine GPU-Last • Browser bleibt offen",
        "local_t": "🧠 Lokaler 125B-Modus (Strata Offline)",
        "local_s": "100% Offline • Kein Datenverbrauch • Unbegrenzte Tokens",
        "free_t": "🧹 RAM freigeben & Lokale KI beenden",
        "free_s": "Beendet Hintergrundprozesse & leert DNS-Cache",
        "ready": "Bereit (Automatische Spracherkennung aktiv)",
        "msg_cloud": "Cloud-Modus gestartet!",
        "msg_local_run": "RAM wird freigegeben & Strata gestartet...",
        "msg_local_ok": "Lokaler 125B-Modus aktiv (100% Offline)",
        "msg_free_run": "Speicher wird freigegeben...",
        "msg_free_ok": "RAM & VRAM erfolgreich freigegeben!",
    },
    "ZH": {
        "sub": "通用混合 AI 控制面板（支持全球所有语言）",
        "ram_title": "系统内存（实时监控）",
        "ram_fmt": "已用: {used:.1f} GB  |  可用: {avail:.1f} GB  ({pct}%)",
        "cloud_t": "⚡ 云端模式（免费高速 API）",
        "cloud_s": "1.4秒极速响应 • 零显卡占用 • 保持浏览器运行",
        "local_t": "🧠 本地 125B 模式（Strata 完全离线）",
        "local_s": "100% 离线运行 • 零流量消耗 • 无限次对话",
        "free_t": "🧹 释放内存并关闭本地 AI",
        "free_s": "结束后台模型进程并清理 DNS 缓存",
        "ready": "就绪（自动语言匹配已开启）",
        "msg_cloud": "云端模式已启动！",
        "msg_local_run": "正在释放内存并启动 Strata 125B...",
        "msg_local_ok": "本地 125B 模式已激活（完全离线）",
        "msg_free_run": "正在回收内存和显存...",
        "msg_free_ok": "内存已成功释放！",
    },
    "JA": {
        "sub": "ユニバーサルハイブリッドAIパネル（全言語対応）",
        "ram_title": "システムメモリ（リアルタイム）",
        "ram_fmt": "使用中: {used:.1f} GB  |  空き: {avail:.1f} GB  ({pct}%)",
        "cloud_t": "⚡ クラウドモード（無料・高速API）",
        "cloud_s": "1.4秒応答 • GPU負荷ゼロ • ブラウザ維持",
        "local_t": "🧠 ローカル125Bモード（Strata 完全オフライン）",
        "local_s": "100%オフライン • 通信量ゼロ • トークン無制限",
        "free_t": "🧹 メモリ解放＆ローカルAI終了",
        "free_s": "バックグラウンドLLM終了＆DNSキャッシュ消去",
        "ready": "準備完了（自動言語検出アクティブ）",
        "msg_cloud": "クラウドモードを開始しました！",
        "msg_local_run": "RAM解放＆Strata 125B起動中...",
        "msg_local_ok": "ローカル125Bモード稼働中（完全オフライン）",
        "msg_free_run": "メモリを解放しています...",
        "msg_free_ok": "メモリを解放しました！",
    },
    "RU": {
        "sub": "Универсальная гибридная панель ИИ (Все языки мира)",
        "ram_title": "Оперативная память (Онлайн)",
        "ram_fmt": "Занято: {used:.1f} ГБ  |  Свободно: {avail:.1f} ГБ  ({pct}%)",
        "cloud_t": "⚡ Облачный режим (Бесплатный быстрый API)",
        "cloud_s": "Ответ за 1.4с • 0% нагрузки на GPU • Браузер открыт",
        "local_t": "🧠 Локальный режим 125B (Strata Офлайн)",
        "local_s": "100% офлайн • Без расхода трафика • Без лимитов",
        "free_t": "🧹 Очистить ОЗУ и остановить локальный ИИ",
        "free_s": "Завершает фоновые процессы LLM и очищает DNS",
        "ready": "Готово (Автоопределение языка активно)",
        "msg_cloud": "Облачный режим запущен!",
        "msg_local_run": "Очистка ОЗУ и запуск Strata 125B...",
        "msg_local_ok": "Локальный режим 125B активен (Офлайн)",
        "msg_free_run": "Освобождение памяти...",
        "msg_free_ok": "Память успешно освобождена!",
    },
}

def detect_lang():
    try:
        sys_loc = (locale.getdefaultlocale()[0] or "EN").upper()
        for code in TRANSLATIONS:
            if sys_loc.startswith(code):
                return code
    except Exception:
        pass
    return "EN"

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
    total_gb = stat.ullTotalPhys / (1024 ** 3)
    avail_gb = stat.ullAvailPhys / (1024 ** 3)
    return total_gb - avail_gb, avail_gb, total_gb, stat.dwMemoryLoad

current_lang = detect_lang()

root = tk.Tk()
root.title("OpenCode + Strata Universal Hybrid Cockpit")
root.geometry("560x450")
root.configure(bg="#0d1117")
root.resizable(False, False)

top_bar = tk.Frame(root, bg="#0d1117")
top_bar.pack(fill="x", padx=24, pady=(12, 0))

lang_var = tk.StringVar(value=current_lang)
lang_menu = ttk.Combobox(top_bar, textvariable=lang_var, values=list(TRANSLATIONS.keys()), width=5, state="readonly")
lang_menu.pack(side="right")
tk.Label(top_bar, text="🌐 Language:", font=("Segoe UI", 8, "bold"), fg="#8b949e", bg="#0d1117").pack(side="right", padx=(0, 6))

tk.Label(root, text="OpenCode + Strata Hybrid", font=("Segoe UI", 16, "bold"), fg="#f0f6fc", bg="#0d1117").pack(pady=(2, 2))
sub_lbl = tk.Label(root, text="", font=("Segoe UI", 9), fg="#8b949e", bg="#0d1117")
sub_lbl.pack(pady=(0, 12))

card = tk.Frame(root, bg="#161b22", highlightbackground="#30363d", highlightthickness=1, padx=14, pady=10)
card.pack(fill="x", padx=24, pady=(0, 14))

ram_title_lbl = tk.Label(card, text="", font=("Segoe UI", 9, "bold"), fg="#c9d1d9", bg="#161b22")
ram_title_lbl.pack(anchor="w")
ram_lbl = tk.Label(card, text="...", font=("Consolas", 11, "bold"), fg="#3fb950", bg="#161b22")
ram_lbl.pack(anchor="w", pady=(4, 0))

status_lbl = tk.Label(root, text="", font=("Consolas", 9), fg="#8b949e", bg="#0d1117")

def apply_language(*_):
    global current_lang
    current_lang = lang_var.get()
    t = TRANSLATIONS[current_lang]
    sub_lbl.config(text=t["sub"])
    ram_title_lbl.config(text=t["ram_title"])
    btn_cloud.config(text=f"{t['cloud_t']}\n{t['cloud_s']}")
    btn_local.config(text=f"{t['local_t']}\n{t['local_s']}")
    btn_free.config(text=f"{t['free_t']}\n{t['free_s']}")
    status_lbl.config(text=t["ready"], fg="#8b949e")

def update_ram():
    used, avail, _, pct = get_ram_info()
    color = "#3fb950" if pct < 70 else ("#d29922" if pct < 88 else "#f85149")
    ram_lbl.config(text=TRANSLATIONS[current_lang]["ram_fmt"].format(used=used, avail=avail, pct=pct), fg=color)
    root.after(2000, update_ram)

def action_cloud():
    subprocess.Popen(["powershell", "-NoProfile", "-NoExit", "-Command", "opencode"], cwd=USER_DIR, creationflags=CONS)
    status_lbl.config(text=TRANSLATIONS[current_lang]["msg_cloud"], fg="#58a6ff")

def action_local():
    t = TRANSLATIONS[current_lang]
    status_lbl.config(text=t["msg_local_run"], fg="#a371f7")
    root.update()
    subprocess.run(["powershell", "-NoProfile", "-Command", CLEANUP_PS], creationflags=0x08000000)
    subprocess.Popen(["powershell", "-NoProfile", "-NoExit", "-Command", "strata launch"], cwd=USER_DIR, creationflags=CONS)
    subprocess.Popen(["powershell", "-NoProfile", "-NoExit", "-Command", "Start-Sleep -Seconds 5; opencode"], cwd=USER_DIR, creationflags=CONS)
    status_lbl.config(text=t["msg_local_ok"], fg="#a371f7")

def action_free():
    t = TRANSLATIONS[current_lang]
    status_lbl.config(text=t["msg_free_run"], fg="#f85149")
    root.update()
    subprocess.run(["powershell", "-NoProfile", "-Command", STOP_PS], creationflags=0x08000000)
    status_lbl.config(text=t["msg_free_ok"], fg="#3fb950")

def make_btn(color, cmd):
    btn = tk.Button(
        root, font=("Segoe UI", 9, "bold"), fg=color, bg="#161b22",
        activebackground="#21262d", activeforeground=color, relief="flat", bd=0,
        highlightbackground="#30363d", highlightthickness=1, cursor="hand2", pady=8, command=cmd
    )
    btn.pack(fill="x", padx=24, pady=5)
    return btn

btn_cloud = make_btn("#58a6ff", action_cloud)
btn_local = make_btn("#a371f7", action_local)
btn_free = make_btn("#f85149", action_free)

status_lbl.pack(pady=(10, 0))
lang_menu.bind("<<ComboboxSelected>>", apply_language)
apply_language()
update_ram()
root.mainloop()

