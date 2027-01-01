DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Strata Hybrid Cockpit — Telemetria</title>
<style>
  body { background:#0d1117; color:#f0f6fc; font-family:Segoe UI,sans-serif; margin:0; padding:24px; }
  .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:16px; margin-top:20px; }
  .card { background:#161b22; border:1px solid #30363d; border-radius:12px; padding:18px; }
  .lbl { color:#8b949e; font-size:13px; text-transform:uppercase; }
  .val { font-size:28px; font-weight:700; margin-top:8px; color:#58a6ff; }
  .green { color:#3fb950; } .warn { color:#d29922; }
  .bar-bg { background:#21262d; height:12px; border-radius:6px; margin-top:12px; overflow:hidden; }
  .bar-fill { background:#3fb950; height:100%; width:10%; transition:width 0.4s; }
</style>
</head>
<body>
  <h2>⚡ Strata Neuro-Symbolic Cockpit — Observabilidade em Tempo Real</h2>
  <div id="status" style="color:#8b949e;">Conectando a /v1/engine/telemetry...</div>
  <div class="grid">
    <div class="card"><div class="lbl">Rota Ativa</div><div id="route" class="val green">—</div></div>
    <div class="card"><div class="lbl">Latência Média</div><div id="lat" class="val">0 ms</div></div>
    <div class="card"><div class="lbl">Tokens Economizados</div><div id="tok" class="val green">0</div></div>
    <div class="card"><div class="lbl">Economia Estimada (USD)</div><div id="usd" class="val">$0.000</div></div>
    <div class="card"><div class="lbl">Cache Hits (LRU/Prefix)</div><div id="hits" class="val">0</div></div>
    <div class="card"><div class="lbl">Guardrail Simbólico</div><div id="sym" class="val warn">OK</div></div>
  </div>
  <div class="card" style="margin-top:16px;">
    <div class="lbl">Eficiência de Cache & Roteamento Local</div>
    <div class="bar-bg"><div id="bar" class="bar-fill"></div></div>
  </div>
<script>
async function refresh() {
  try {
    const [sRes, tRes] = await Promise.all([
      fetch('/stats').then(r => r.json()),
      fetch('/v1/engine/telemetry').then(r => r.json()).catch(() => ({}))
    ]);
    document.getElementById('status').textContent = 'ONLINE • Atualizado agora • Profile: ' + (tRes.profile || '125B_COMPRIMIDO');
    document.getElementById('route').textContent = sRes.last_route || 'READY';
    document.getElementById('lat').textContent = (sRes.avg_ms || 0) + ' ms';
    const saved = sRes.tokens_saved || 0;
    document.getElementById('tok').textContent = saved.toLocaleString();
    document.getElementById('usd').textContent = '$' + ((saved / 1000000) * 1.50).toFixed(4);
    document.getElementById('hits').textContent = sRes.cache_hits || 0;
    document.getElementById('sym').textContent = sRes.symbolic_status || 'VALIDATED_AST_OK';
    const ratio = sRes.requests_total ? Math.min(100, Math.round((sRes.cache_hits / sRes.requests_total) * 100)) : 10;
    document.getElementById('bar').style.width = Math.max(8, ratio) + '%';
  } catch (e) {
    document.getElementById('status').textContent = 'Aguardando resposta do proxy...';
  }
}
setInterval(refresh, 1500);
refresh();
</script>
</body>
</html>"""
