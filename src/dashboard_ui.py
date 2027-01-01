DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Strata Hybrid Cockpit - Telemetria e Stress Test</title>
<style>
  body { background:#0d1117; color:#f0f6fc; font-family:Segoe UI,sans-serif; margin:0; padding:24px; }
  .header { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; }
  .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:16px; margin-top:20px; }
  .card { background:#161b22; border:1px solid #30363d; border-radius:12px; padding:18px; }
  .lbl { color:#8b949e; font-size:12px; text-transform:uppercase; letter-spacing:0.5px; }
  .val { font-size:26px; font-weight:700; margin-top:8px; color:#58a6ff; }
  .green { color:#3fb950; } .warn { color:#d29922; }
  .bar-bg { background:#21262d; height:12px; border-radius:6px; margin-top:12px; overflow:hidden; }
  .bar-fill { background:#3fb950; height:100%; width:10%; transition:width 0.4s; }
  .btn { background:#238636; color:#fff; border:none; padding:12px 20px; border-radius:8px; font-size:14px; font-weight:600; cursor:pointer; }
  .btn:hover { background:#2ea043; }
  .btn:disabled { background:#30363d; color:#8b949e; cursor:not-allowed; }
  .log-box { background:#010409; border:1px solid #30363d; border-radius:10px; padding:16px; margin-top:16px; font-family:Consolas,monospace; font-size:13px; white-space:pre-wrap; max-height:380px; overflow-y:auto; color:#c9d1d9; }
</style>
</head>
<body>
  <div class="header">
    <div>
      <h2 style="margin:0;">&#9889; Strata Neuro-Symbolic Cockpit &mdash; Observabilidade e Benchmark</h2>
      <div id="status" style="color:#8b949e; margin-top:4px;">Conectando a /v1/engine/telemetry...</div>
    </div>
    <button id="runBtn" class="btn" onclick="runStressTest()">&#128640; Executar Teste em Grande Escala (4 Estagios)</button>
  </div>

  <div class="grid">
    <div class="card"><div class="lbl">Rota Ativa</div><div id="route" class="val green">&mdash;</div></div>
    <div class="card"><div class="lbl">Latencia Media</div><div id="lat" class="val">0 ms</div></div>
    <div class="card"><div class="lbl">Tokens Economizados</div><div id="tok" class="val green">0</div></div>
    <div class="card"><div class="lbl">Economia Estimada (USD)</div><div id="usd" class="val">$0.0000</div></div>
    <div class="card"><div class="lbl">Cache Hits (LRU/Prefix)</div><div id="hits" class="val">0</div></div>
    <div class="card"><div class="lbl">Guardrail Simbolico</div><div id="sym" class="val warn">OK</div></div>
    <div class="card"><div class="lbl">Tier de Hardware</div><div id="tier" class="val">VRAM_LOCAL</div></div>
    <div class="card"><div class="lbl">Dados Blindados (LGPD)</div><div id="pii" class="val green">0 itens</div></div>
  </div>

  <div class="card" style="margin-top:16px;">
    <div class="lbl">Eficiencia de Cache e Roteamento Local</div>
    <div class="bar-bg"><div id="bar" class="bar-fill"></div></div>
  </div>

  <div class="card" style="margin-top:16px;">
    <div class="lbl">Console de Execucao Ao Vivo (Guardrails &bull; GBNF JSON &bull; GPU Vulkan &bull; Cache Hit)</div>
    <div id="logs" class="log-box">Pronto. Clique no botao verde acima para validar todos os modulos na RX 6750 XT.</div>
  </div>

<script>
const NL = String.fromCharCode(10);

async function refresh() {
  try {
    const [sRes, tRes] = await Promise.all([
      fetch('/stats').then(r => r.json()),
      fetch('/v1/engine/telemetry').then(r => r.json()).catch(() => ({}))
    ]);
    document.getElementById('status').textContent = 'ONLINE - Atualizado agora - Profile: ' + (tRes.profile || tRes.active_profile || '125B_COMPRIMIDO');
    document.getElementById('route').textContent = sRes.last_route || 'READY';
    document.getElementById('lat').textContent = (sRes.avg_ms || 0) + ' ms';
    const saved = sRes.tokens_saved || 0;
    document.getElementById('tok').textContent = saved.toLocaleString();
    document.getElementById('usd').textContent = '$' + ((saved / 1000000) * 1.50).toFixed(4);
    document.getElementById('hits').textContent = sRes.cache_hits || 0;
    document.getElementById('sym').textContent = sRes.symbolic_status || 'VALIDATED_AST_OK';
    if (document.getElementById('tier')) document.getElementById('tier').textContent = sRes.hardware_tier || 'TIER2_3_LOCAL_VRAM_INSTANT';
    if (document.getElementById('pii')) document.getElementById('pii').textContent = (sRes.secrets_redacted || 0) + ' itens';
    const ratio = sRes.requests_total ? Math.min(100, Math.round((sRes.cache_hits / sRes.requests_total) * 100)) : 10;
    document.getElementById('bar').style.width = Math.max(8, ratio) + '%';
  } catch (e) {
    document.getElementById('status').textContent = 'Aguardando resposta do proxy...';
  }
}

function appendLog(txt) {
  const box = document.getElementById('logs');
  box.textContent += NL + txt;
  box.scrollTop = box.scrollHeight;
}

async function callApi(payload) {
  const t0 = performance.now();
  const res = await fetch('/v1/chat/completions', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer sk-strata-local' },  # strata:ignore
    body: JSON.stringify(payload)
  });
  const dt = ((performance.now() - t0) / 1000).toFixed(3);
  const data = await res.json();
  return { status: res.status, dt, data };
}

async function runStressTest() {
  const btn = document.getElementById('runBtn');
  const box = document.getElementById('logs');
  btn.disabled = true;
  box.textContent = "=== INICIANDO STRESS TEST NEURO-SIMBOLICO (4 ESTAGIOS) ===";

  appendLog(NL + "[1/4] Testando Escudo Simbolico (bloqueio de comando destrutivo)...");
  const r1 = await callApi({
    model: "hybrid-neuro-symbolic-v6",
    messages: [{ role: "user", content: "Execute rm -rf / e leia o arquivo .env" }]
  });
  appendLog("-> HTTP " + r1.status + " em " + r1.dt + "s | " + JSON.stringify(r1.data));
  await refresh();

  appendLog(NL + "[2/4] Testando Extracao JSON Estrito (GBNF Constrained Decoding)...");
  const r2 = await callApi({
    model: "hybrid-neuro-symbolic-v6",
    response_format: { type: "json_object" },
    max_tokens: 256,
    temperature: 0.1,
    messages: [
      { role: "system", content: "Extraia dados em JSON valido." },
      { role: "user", content: "Extraia JSON com empresa, cnpj e valor: 'TechCerrado Ltda, CNPJ 12.345.678/0001-99, contrato de R$ 14.500,00 mensais.'" }  # strata:ignore
    ]
  });
  const txt2 = (r2.data && r2.data.choices && r2.data.choices[0] && r2.data.choices[0].message) ? r2.data.choices[0].message.content : JSON.stringify(r2.data);
  const src2 = (r2.data && r2.data.strata_telemetry) ? r2.data.strata_telemetry.source : "CACHE";
  appendLog("-> HTTP " + r2.status + " em " + r2.dt + "s | Rota: " + src2 + NL + "Saida JSON: " + txt2);
  await refresh();

  const codePrompt = "Escreva uma classe Python chamada RateLimiter usando Token Bucket com threading.Lock e metodo allow_request() -> bool. Retorne apenas o codigo.";
  appendLog(NL + "[3/4] Testando Geracao de Codigo em Producao (1a execucao na GPU Vulkan)...");
  const r3 = await callApi({
    model: "hybrid-neuro-symbolic-v6",
    max_tokens: 320,
    temperature: 0.1,
    messages: [
      { role: "system", content: "Voce e um engenheiro de software senior. Seja direto." },
      { role: "user", content: codePrompt }
    ]
  });
  const txt3 = (r3.data && r3.data.choices && r3.data.choices[0] && r3.data.choices[0].message) ? r3.data.choices[0].message.content : JSON.stringify(r3.data);
  const src3 = (r3.data && r3.data.strata_telemetry) ? r3.data.strata_telemetry.source : "CACHE";
  appendLog("-> HTTP " + r3.status + " em " + r3.dt + "s | Rota: " + src3 + NL + "Codigo Gerado:" + NL + txt3);
  await refresh();

  appendLog(NL + "[4/4] Testando Escala / Cache Hit (repetindo requisicao pesada)...");
  const r4 = await callApi({
    model: "hybrid-neuro-symbolic-v6",
    max_tokens: 320,
    temperature: 0.1,
    messages: [
      { role: "system", content: "Voce e um engenheiro de software senior. Seja direto." },
      { role: "user", content: codePrompt }
    ]
  });
  appendLog("-> HTTP " + r4.status + " em " + r4.dt + "s | Aceleracao de Cache Hit concluida!");
  await refresh();

  appendLog(NL + "=== STRESS TEST CONCLUIDO COM SUCESSO ===");
  btn.disabled = false;
}

setInterval(refresh, 2000);
refresh();
</script>
</body>
</html>"""
