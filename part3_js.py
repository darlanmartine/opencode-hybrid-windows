# -*- coding: utf-8 -*-
HTML_SCRIPT = r"""<script>
  let cofre = {}, termosExtras = [], ultimoHash = "", nomeBase = "documento_strata", perfilAtual = "geral", sessionIdAtual = "", ignorados = new Set(), textoBlindadoBase = "", ultimoPdfBruto = null;
  const LABELS_AREA = { juridico: "Área: Jurídico & Processos", contabil: "Área: Contábil & Fiscal", saude: "Área: Saúde & Prontuários", contratos: "Área: Contratos & Corporativo", geral: "Área: Documento Geral" };
  const PROMPTS_PERFIL = {
    juridico: "Atue como Jurista Sênior. Analise os documentos abaixo mantendo TODAS as etiquetas ([PESSOA_1], [CPF_1], etc.) intactas.",
    contabil: "Atue como Auditor Contábil. Consolide valores e impostos mantendo TODAS as etiquetas intactas.",
    saude: "Atue como Assistente Clínico (LGPD Art. 11). Organize o resumo mantendo TODAS as etiquetas intactas.",
    contratos: "Atue como Especialista em Contratos. Aponte riscos e multas mantendo TODAS as etiquetas intactas.",
    geral: "Analise e organize o documento abaixo mantendo TODAS as etiquetas intactas."
  };

  function mostrarToast(msg) { const t = document.getElementById('toastBox'); t.innerText = msg; t.classList.add('show'); setTimeout(() => t.classList.remove('show'), 3000); }
  function escapeHtml(s) { return s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;"); }
  function renderizarPreviewDestacado(txt) {
    const box = document.getElementById('previewBlindado');
    if (!txt) { box.innerText = "O texto anonimizado aparecerá aqui..."; return; }
    box.innerHTML = escapeHtml(txt).replace(/(\[[A-Z_]+_\d+\])/g, '<span class="hl-tag">$1</span>');
  }
  function toggleSettings() { document.getElementById('settingsDrawer').classList.toggle('open'); }
  function ajustarEndpoint() { const p = document.getElementById('aiProvider').value; document.getElementById('aiModel').value = p === 'ollama' ? 'qwen2.5:7b' : (p === 'strata' ? 'strata-local' : 'gpt-4o-mini'); }

  async function inicializarPagina() {
    try {
      const st = await (await fetch('/status')).json();
      if (st.has_ocr) document.getElementById('ocrPill').innerHTML = "LGPD Zero-Upload &bull; OCR Ativo";
      await atualizarListaSessoes();
    } catch (e) {}
  }

  async function atualizarListaSessoes() {
    const lista = await (await fetch('/sessions')).json();
    const sel = document.getElementById('sessionSelect');
    sel.innerHTML = '<option value="">Histórico de Sessões</option>';
    lista.forEach(s => { const o = document.createElement('option'); o.value = s.session_id; o.textContent = `${s.created_at} - ${s.nome_base} (${s.qtd})`; sel.appendChild(o); });
  }

  async function carregarSessaoSalva(sid) {
    if (!sid) return;
    const r = await fetch(`/session?id=${encodeURIComponent(sid)}`);
    if (!r.ok) return;
    const d = await r.json();
    sessionIdAtual = d.session_id; nomeBase = d.nome_base; perfilAtual = d.perfil || "geral"; cofre = d.cofre; ignorados.clear(); ultimoHash = d.hash_sha256;
    document.getElementById('areaDetectedBadge').innerText = LABELS_AREA[perfilAtual] || LABELS_AREA.geral;
    renderizarCofre(); mostrarToast("Cofre restaurado!");
  }

  window.addEventListener('dragover', e => { e.preventDefault(); e.stopPropagation(); }, false);
  window.addEventListener('drop', e => { e.preventDefault(); e.stopPropagation(); if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length) enviarLoteLocal(e.dataTransfer.files); }, false);

  async function enviarLoteLocal(fileList) {
    if (!fileList || !fileList.length) return;
    ultimoPdfBruto = fileList[0].name.toLowerCase().endsWith('.pdf') ? fileList[0] : null;
    const st = document.getElementById('fileStatus');
    let txt = ""; nomeBase = fileList[0].name.replace(/\.[^/.]+$/, "");
    for (let i = 0; i < fileList.length; i++) {
      const f = fileList[i]; st.style.color = "#2563eb"; st.innerText = `Lendo ${i+1}/${fileList.length}: "${f.name}"...`;
      const resp = await fetch('/extract', { method: 'POST', headers: { 'X-Filename': encodeURIComponent(f.name) }, body: await f.arrayBuffer() });
      const data = await resp.json();
      if (!resp.ok) { st.style.color = "#dc2626"; st.innerText = data.error; return; }
      txt += `\n\n--- ARQUIVO: ${f.name} ${data.info} ---\n` + data.text;
    }
    document.getElementById('inputOriginal').value = txt.trim();
    document.getElementById('docPages').innerText = `${fileList.length} arquivo(s)`;
    st.style.color = "#059669"; st.innerText = "Lote processado com sucesso!";
    await executarBlindagem();
  }

  function adicionarTermoManual() {
    const inp = document.getElementById('termoManual'), t = inp.value.trim();
    if (!t) return;
    if (!termosExtras.includes(t)) termosExtras.push(t);
    inp.value = ""; executarBlindagem(); mostrarToast(`Termo "${t}" ocultado.`);
  }

  function alternarItemCofre(tok) { if (ignorados.has(tok)) ignorados.delete(tok); else ignorados.add(tok); aplicarFiltroSeletivo(); }
  function getCofreAtivo() { const a = {}; for (const [k, v] of Object.entries(cofre)) if (!ignorados.has(k)) a[k] = v; return a; }

  function aplicarFiltroSeletivo() {
    let adj = textoBlindadoBase;
    for (const tok of ignorados) if (cofre[tok]) adj = adj.split(tok).join(cofre[tok]);
    const tMap = {
      padrao: PROMPTS_PERFIL[perfilAtual] || PROMPTS_PERFIL.geral,
      cronologia: "Extraia uma LINHA DO TEMPO CRONOLOGICA com datas e fatos mantendo TODAS as etiquetas intactas.",
      riscos: "Identifique RISCOS, multas e prazos mantendo TODAS as etiquetas intactas.",
      valores: "Faca uma AUDITORIA DE VALORES E VERBAS mantendo TODAS as etiquetas intactas."
    };
    const preset = document.getElementById('taskPreset').value;
    const pFinal = `INSTRUCAO: ${tMap[preset]}\n\n--- DOCUMENTO ANONIMIZADO ---\n${adj}`;
    document.getElementById('outputBlindado').value = pFinal;
    renderizarPreviewDestacado(pFinal); renderizarCofre();
  }

  function renderizarCofre() {
    const ch = Object.keys(cofre), at = ch.filter(k => !ignorados.has(k)).length;
    document.getElementById('statsBadge').innerText = `${at}/${ch.length} ativo(s)`;
    document.getElementById('metricCount').innerText = at;
    document.getElementById('metricRisk').innerText = at >= 5 ? "Crítico Blindado" : (at > 0 ? "Blindado" : "Sem Risco");
    document.getElementById('tokenList').innerHTML = ch.length ? ch.map(k => `<label class="token-pill" style="${ignorados.has(k)?'opacity:0.4;text-decoration:line-through;':''}"><input type="checkbox" ${!ignorados.has(k)?'checked':''} onchange="alternarItemCofre('${k}')" style="margin-right:5px;">${k} &rarr; ${escapeHtml(cofre[k])}</label>`).join('') : "Nenhum dado sensível encontrado.";
  }

  async function executarBlindagem() {
    const texto = document.getElementById('inputOriginal').value;
    if (!texto.trim()) return mostrarToast("Cole um texto ou arraste um arquivo.");
    const t0 = performance.now();
    const resp = await fetch('/anonymize', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ texto, termosExtras, nomeBase, sessionId: sessionIdAtual }) });
    const data = await resp.json();
    cofre = data.cofre; ultimoHash = data.hash; sessionIdAtual = data.sessionId; perfilAtual = data.perfil || "geral"; textoBlindadoBase = data.blindado; ignorados.clear();
    document.getElementById('areaDetectedBadge').innerText = LABELS_AREA[perfilAtual] || LABELS_AREA.geral;
    document.getElementById('metricTime').innerText = `${(performance.now() - t0).toFixed(1)} ms`;
    aplicarFiltroSeletivo();
    document.getElementById('auditHash').innerHTML = `SHA-256: ${ultimoHash.slice(0, 32)}...`;
    await atualizarListaSessoes();
  }

  async function executarFluxoCompleto1Clique() {
    const texto = document.getElementById('inputOriginal').value;
    if (!texto.trim()) return mostrarToast("Cole um texto ou arraste um arquivo.");
    const btn = document.getElementById('btnAutoIA'); btn.disabled = true; btn.innerText = "Processando...";
    try {
      await executarBlindagem();
      const resp = await fetch('/ai_relay', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ provider: document.getElementById('aiProvider').value, model: document.getElementById('aiModel').value, apiKey: document.getElementById('aiKey').value, prompt: document.getElementById('outputBlindado').value }) });
      const data = await resp.json();
      document.getElementById('inputRespostaIA').value = data.reply;
      restaurarDocumentoFinal(); mostrarToast("Concluído e restaurado!");
    } finally { btn.disabled = false; btn.innerText = "Executar IA (1-Clique)"; }
  }

  function restaurarDocumentoFinal() {
    let r = document.getElementById('inputRespostaIA').value;
    if (!r.trim()) return mostrarToast("Cole a resposta da IA primeiro.");
    for (const [tok, val] of Object.entries(cofre)) r = r.split(tok).join(val);
    document.getElementById('outputFinal').value = r; mostrarToast("Dados restaurados!");
  }

  function copiarTexto(id) { const el = document.getElementById(id); if (!el.value) return mostrarToast("Vazio."); navigator.clipboard.writeText(el.value); mostrarToast("Copiado!"); }

  async function baixarPdfTarjado() {
    if (!ultimoPdfBruto) return mostrarToast("Arraste um arquivo .PDF primeiro.");
    const cofreEnc = encodeURIComponent(JSON.stringify(getCofreAtivo()));
    const resp = await fetch('/redact_pdf', { method: 'POST', headers: { 'X-Cofre': cofreEnc }, body: await ultimoPdfBruto.arrayBuffer() });
    if (!resp.ok) return mostrarToast("Erro ao tarjar PDF.");
    const a = document.createElement('a'); a.href = URL.createObjectURL(await resp.blob()); a.download = `${nomeBase}_TARJADO_LGPD.pdf`; a.click();
    mostrarToast("PDF Tarjado baixado!");
  }

  async function exportarArquivo(formato) {
    const txt = document.getElementById('outputFinal').value;
    if ((formato === 'docx' || formato === 'pdf') && !txt.trim()) return mostrarToast("Restaure o documento final antes.");
    if ((formato === 'xlsx' || formato === 'certificado_pdf') && !ultimoHash) return mostrarToast("Blinde um documento primeiro.");
    const resp = await fetch('/export', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ formato, texto: txt, cofre: getCofreAtivo(), hash: ultimoHash, perfil: perfilAtual }) });
    const ext = { docx: '.docx', pdf: '.pdf', xlsx: '_AUDITORIA.xlsx', certificado_pdf: '_CERTIFICADO_LGPD.pdf' };
    const a = document.createElement('a'); a.href = URL.createObjectURL(await resp.blob()); a.download = `${nomeBase}${ext[formato]}`; a.click();
    mostrarToast("Arquivo baixado!");
  }

  function carregarDemonstracao() {
    ultimoPdfBruto = null;
    document.getElementById('inputOriginal').value = "CONTRATO DE PRESTAÇÃO DE SERVIÇOS\nReclamante: DARLAN MARTINS MORAIS, brasileiro, CPF 123.456.789-00, Quadra 18 Conjunto C Lote 12, e-mail darlan@exemplo.com.br, Tel (61) 99876-5432.\nContratante: CONSTRUTORA HORIZONTE S/A, CNPJ 12.345.678/0001-99, CEP 70.000-000.\nProcesso: 0004821-77.2026.5.10.0014 | OAB/DF 48.912 | Valor: R$ 168.819,98.";
    executarBlindagem(); mostrarToast("Exemplo carregado e blindado!");
  }

  function limparTela() {
    cofre = {}; termosExtras = []; ultimoHash = ""; ignorados.clear(); textoBlindadoBase = ""; ultimoPdfBruto = null;
    ['inputOriginal','outputBlindado','inputRespostaIA','outputFinal'].forEach(id => document.getElementById(id).value = '');
    renderizarPreviewDestacado(""); document.getElementById('tokenList').innerHTML = "Tela limpa."; document.getElementById('metricCount').innerText = "0";
  }

  inicializarPagina();
</script></body></html>"""
