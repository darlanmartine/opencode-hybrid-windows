# -*- coding: utf-8 -*-
HTML_SCRIPT = r"""<script>
  let cofre = {}, termosExtras = [], ultimoHash = "", nomeBase = "documento_strata", perfilAtual = "geral", sessionIdAtual = "", ignorados = new Set(), textoBlindadoBase = "", ultimoPdfBruto = null, currentLang = "pt";
  const LABELS_AREA = { juridico: "Área: Jurídico & Processos", contabil: "Área: Contábil & Fiscal", saude: "Área: Saúde & Prontuários", contratos: "Área: Contratos & Corporativo", geral: "Área: Documento Geral" };
  const PROMPTS_PERFIL = {
    juridico: "Atue como Jurista Sênior. Analise os documentos abaixo mantendo TODAS as etiquetas ([PESSOA_1], [CPF_1], etc.) intactas.",
    contabil: "Atue como Auditor Contábil. Consolide valores e impostos mantendo TODAS as etiquetas intactas.",
    saude: "Atue como Assistente Clínico (LGPD Art. 11). Organize o resumo mantendo TODAS as etiquetas intactas.",
    contratos: "Atue como Especialista em Contratos. Aponte riscos e multas mantendo TODAS as etiquetas intactas.",
    geral: "Analise e organize o documento abaixo mantendo TODAS as etiquetas intactas."
  };

  const I18N = {
    pt: {
      btnSettings: "Configurar Motor IA", btnClear: "Limpar",
      heroTitle: "Use Inteligência Artificial nos seus documentos sem expor dados sigilosos",
      heroSub: "Arraste contratos, processos, prontuários ou planilhas fiscais. O Strata oculta CPFs, nomes e valores localmente e reconstitui o documento pronto em segundos.",
      btnDemo: "Testar com Contrato de Exemplo",
      dropTitle: "+ Arraste seus arquivos aqui (.PDF, .DOCX, .XLSX, .TXT) ou clique para selecionar",
      fileStatus: "Suporta PDF digital, PDF escaneado (OCR), Word e Excel.",
      lblMet1: "Entidades Protegidas", lblMet2: "Exposição Externa", lblMet3: "Risco de Privacidade", lblMet4: "Tempo",
      lblVault: "Cofre de Dados Protegidos", btnExportXlsx: "Baixar Planilha Auditoria (.XLSX)",
      termoPh: "Ocultar palavra ou sigla extra...", btnAddTerm: "+ Ocultar Termo",
      lblBox1: "1. Documento Original", inOrigPh: "Solte um arquivo acima ou cole seu texto aqui...",
      btnShield: "Blindar Documento", optTask1: "Tarefa: Análise Completa", optTask2: "Tarefa: Linha do Tempo", optTask3: "Tarefa: Mapa de Riscos", optTask4: "Tarefa: Auditoria de Valores",
      btnAutoIA: "Executar IA (1-Clique)", lblBox2: "2. Texto Blindado (Seguro para IA)",
      btnCopySafe: "Copiar Prompt Seguro", btnCertPdf: "Certificado LGPD (.PDF)", btnRedactPdf: "Tarjar PDF Original (Tarja Preta)",
      lblBox3: "3. Retorno da Inteligência Artificial", inIaPh: "Cole aqui a resposta da IA...",
      btnRestore: "Restaurar Dados Originais", lblBox4: "4. Documento Final Pronto",
      btnCopyFinal: "Copiar", btnDownDocx: "Baixar Word (.DOCX)", btnDownPdf: "Baixar PDF (.PDF)"
    },
    en: {
      btnSettings: "AI Engine Settings", btnClear: "Clear",
      heroTitle: "Use AI on Your Confidential Documents Without Exposing Sensitive Data",
      heroSub: "Drop contracts, legal filings, medical records, or financial spreadsheets. Strata masks PII locally before AI processing and restores the final document in seconds.",
      btnDemo: "Try with Sample Contract",
      dropTitle: "+ Drop your files here (.PDF, .DOCX, .XLSX, .TXT) or click to browse",
      fileStatus: "Supports native PDF, scanned PDF (OCR), Word, and Excel.",
      lblMet1: "Protected Entities", lblMet2: "External Exposure", lblMet3: "Privacy Risk", lblMet4: "Speed",
      lblVault: "Protected Data Vault", btnExportXlsx: "Download Audit Sheet (.XLSX)",
      termoPh: "Mask custom word or acronym...", btnAddTerm: "+ Mask Term",
      lblBox1: "1. Original Document", inOrigPh: "Drop a file above or paste your text here...",
      btnShield: "Shield Document", optTask1: "Task: Full Analysis", optTask2: "Task: Timeline & Dates", optTask3: "Task: Risk & Penalty Map", optTask4: "Task: Financial Audit",
      btnAutoIA: "Run AI (1-Click)", lblBox2: "2. Shielded Text (Safe for AI)",
      btnCopySafe: "Copy Safe Prompt", btnCertPdf: "Compliance Certificate (.PDF)", btnRedactPdf: "Redact Original PDF (Blackout)",
      lblBox3: "3. AI Response", inIaPh: "Paste the AI response here...",
      btnRestore: "Restore Original Data", lblBox4: "4. Final Ready Document",
      btnCopyFinal: "Copy", btnDownDocx: "Download Word (.DOCX)", btnDownPdf: "Download PDF (.PDF)"
    },
    es: {
      btnSettings: "Configurar Motor IA", btnClear: "Limpiar",
      heroTitle: "Use Inteligencia Artificial en sus documentos sin exponer datos confidenciales",
      heroSub: "Arrastre contratos, expedientes, historias clínicas o planillas. Strata oculta datos sensibles localmente y reconstruye el documento final en segundos.",
      btnDemo: "Probar con Contrato de Ejemplo",
      dropTitle: "+ Arrastre sus archivos aquí (.PDF, .DOCX, .XLSX, .TXT) o haga clic",
      fileStatus: "Soporta PDF digital, PDF escaneado (OCR), Word y Excel.",
      lblMet1: "Entidades Protegidas", lblMet2: "Exposición Externa", lblMet3: "Riesgo de Privacidad", lblMet4: "Tiempo",
      lblVault: "Bóveda de Datos Protegidos", btnExportXlsx: "Descargar Planilla Auditoría (.XLSX)",
      termoPh: "Ocultar palabra o sigla extra...", btnAddTerm: "+ Ocultar Término",
      lblBox1: "1. Documento Original", inOrigPh: "Suelte un archivo arriba o pegue su texto aquí...",
      btnShield: "Blindar Documento", optTask1: "Tarea: Análisis Completo", optTask2: "Tarea: Línea de Tiempo", optTask3: "Tarea: Mapa de Riesgos", optTask4: "Tarea: Auditoría de Valores",
      btnAutoIA: "Ejecutar IA (1-Clic)", lblBox2: "2. Texto Blindado (Seguro para IA)",
      btnCopySafe: "Copiar Prompt Seguro", btnCertPdf: "Certificado de Cumplimiento (.PDF)", btnRedactPdf: "Tachar PDF Original (Censura Física)",
      lblBox3: "3. Respuesta de la IA", inIaPh: "Pegue aquí la respuesta de la IA...",
      btnRestore: "Restaurar Datos Originales", lblBox4: "4. Documento Final Listo",
      btnCopyFinal: "Copiar", btnDownDocx: "Descargar Word (.DOCX)", btnDownPdf: "Descargar PDF (.PDF)"
    }
  };

  function mudarIdioma(lang) {
    currentLang = lang;
    const t = I18N[lang] || I18N.pt;
    const ids = ["btnSettings","btnClear","heroTitle","heroSub","btnDemo","dropTitle","fileStatus","lblMet1","lblMet2","lblMet3","lblMet4","lblVault","btnExportXlsx","btnAddTerm","lblBox1","btnShield","optTask1","optTask2","optTask3","optTask4","btnAutoIA","lblBox2","btnCopySafe","btnCertPdf","btnRedactPdf","lblBox3","btnRestore","lblBox4","btnCopyFinal","btnDownDocx","btnDownPdf"];
    ids.forEach(id => { const el = document.getElementById(id); if (el && t[id]) el.innerText = t[id]; });
    document.getElementById("termoManual").placeholder = t.termoPh;
    document.getElementById("inputOriginal").placeholder = t.inOrigPh;
    document.getElementById("inputRespostaIA").placeholder = t.inIaPh;
  }

  function mostrarToast(msg) { const t = document.getElementById('toastBox'); t.innerText = msg; t.classList.add('show'); setTimeout(() => t.classList.remove('show'), 3000); }
  function escapeHtml(s) { return s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;"); }
  function renderizarPreviewDestacado(txt) {
    const box = document.getElementById('previewBlindado');
    if (!txt) { box.innerText = "..."; return; }
    box.innerHTML = escapeHtml(txt).replace(/(\[[A-Z_]+_\d+\])/g, '<span class="hl-tag">$1</span>');
  }
  function toggleSettings() { document.getElementById('settingsDrawer').classList.toggle('open'); }
  function ajustarEndpoint() { const p = document.getElementById('aiProvider').value; document.getElementById('aiModel').value = p === 'ollama' ? 'qwen2.5:7b' : (p === 'strata' ? 'strata-local' : 'gpt-4o-mini'); }

  async function inicializarPagina() {
    const navLang = (navigator.language || "pt").slice(0, 2).toLowerCase();
    if (["pt", "en", "es"].includes(navLang)) {
      document.getElementById("langSelect").value = navLang;
      mudarIdioma(navLang);
    }
    try {
      const st = await (await fetch('/status')).json();
      if (st.has_ocr) document.getElementById('ocrPill').innerHTML = "Zero-Upload &bull; OCR Active";
      await atualizarListaSessoes();
    } catch (e) {}
  }

  async function atualizarListaSessoes() {
    const lista = await (await fetch('/sessions')).json();
    const sel = document.getElementById('sessionSelect');
    sel.innerHTML = '<option value="">Sessions / Histórico</option>';
    lista.forEach(s => { const o = document.createElement('option'); o.value = s.session_id; o.textContent = `${s.created_at} - ${s.nome_base} (${s.qtd})`; sel.appendChild(o); });
  }

  async function carregarSessaoSalva(sid) {
    if (!sid) return;
    const r = await fetch(`/session?id=${encodeURIComponent(sid)}`);
    if (!r.ok) return;
    const d = await r.json();
    sessionIdAtual = d.session_id; nomeBase = d.nome_base; perfilAtual = d.perfil || "geral"; cofre = d.cofre; ignorados.clear(); ultimoHash = d.hash_sha256;
    document.getElementById('areaDetectedBadge').innerText = LABELS_AREA[perfilAtual] || LABELS_AREA.geral;
    renderizarCofre(); mostrarToast("Vault restored!");
  }

  window.addEventListener('dragover', e => { e.preventDefault(); e.stopPropagation(); }, false);
  window.addEventListener('drop', e => { e.preventDefault(); e.stopPropagation(); if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length) enviarLoteLocal(e.dataTransfer.files); }, false);

  async function enviarLoteLocal(fileList) {
    if (!fileList || !fileList.length) return;
    ultimoPdfBruto = fileList[0].name.toLowerCase().endsWith('.pdf') ? fileList[0] : null;
    const st = document.getElementById('fileStatus');
    let txt = ""; nomeBase = fileList[0].name.replace(/\.[^/.]+$/, "");
    for (let i = 0; i < fileList.length; i++) {
      const f = fileList[i]; st.style.color = "#2563eb"; st.innerText = `${i+1}/${fileList.length}: "${f.name}"...`;
      const resp = await fetch('/extract', { method: 'POST', headers: { 'X-Filename': encodeURIComponent(f.name) }, body: await f.arrayBuffer() });
      const data = await resp.json();
      if (!resp.ok) { st.style.color = "#dc2626"; st.innerText = data.error; return; }
      txt += `\n\n--- FILE: ${f.name} ${data.info} ---\n` + data.text;
    }
    document.getElementById('inputOriginal').value = txt.trim();
    document.getElementById('docPages').innerText = `${fileList.length} file(s)`;
    st.style.color = "#059669"; st.innerText = "OK!";
    await executarBlindagem();
  }

  function adicionarTermoManual() {
    const inp = document.getElementById('termoManual'), t = inp.value.trim();
    if (!t) return;
    if (!termosExtras.includes(t)) termosExtras.push(t);
    inp.value = ""; executarBlindagem(); mostrarToast(`"${t}" masked.`);
  }

  function alternarItemCofre(tok) { if (ignorados.has(tok)) ignorados.delete(tok); else ignorados.add(tok); aplicarFiltroSeletivo(); }
  function getCofreAtivo() { const a = {}; for (const [k, v] of Object.entries(cofre)) if (!ignorados.has(k)) a[k] = v; return a; }

  function aplicarFiltroSeletivo() {
    let adj = textoBlindadoBase;
    for (const tok of ignorados) if (cofre[tok]) adj = adj.split(tok).join(cofre[tok]);
    const tMap = {
      padrao: PROMPTS_PERFIL[perfilAtual] || PROMPTS_PERFIL.geral,
      cronologia: "Extract a detailed CHRONOLOGICAL TIMELINE keeping ALL bracketed tags ([PESSOA_1], [CPF_1], etc.) intact.",
      riscos: "Identify ALL RISKS, penalties, and deadlines keeping ALL bracketed tags intact.",
      valores: "Perform a FINANCIAL AUDIT listing all monetary amounts keeping ALL bracketed tags intact."
    };
    const preset = document.getElementById('taskPreset').value;
    const pFinal = `SYSTEM: ${tMap[preset]}\n\n--- ANONYMIZED DOCUMENT ---\n${adj}`;
    document.getElementById('outputBlindado').value = pFinal;
    renderizarPreviewDestacado(pFinal); renderizarCofre();
  }

  function renderizarCofre() {
    const ch = Object.keys(cofre), at = ch.filter(k => !ignorados.has(k)).length;
    document.getElementById('statsBadge').innerText = `${at}/${ch.length}`;
    document.getElementById('metricCount').innerText = at;
    document.getElementById('metricRisk').innerText = at >= 5 ? "High Risk Shielded" : (at > 0 ? "Shielded" : "Clean");
    document.getElementById('tokenList').innerHTML = ch.length ? ch.map(k => `<label class="token-pill" style="${ignorados.has(k)?'opacity:0.4;text-decoration:line-through;':''}"><input type="checkbox" ${!ignorados.has(k)?'checked':''} onchange="alternarItemCofre('${k}')" style="margin-right:5px;">${k} &rarr; ${escapeHtml(cofre[k])}</label>`).join('') : "...";
  }

  async function executarBlindagem() {
    const texto = document.getElementById('inputOriginal').value;
    if (!texto.trim()) return mostrarToast("Empty document.");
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
    if (!texto.trim()) return mostrarToast("Empty document.");
    const btn = document.getElementById('btnAutoIA'); btn.disabled = true;
    try {
      await executarBlindagem();
      const resp = await fetch('/ai_relay', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ provider: document.getElementById('aiProvider').value, model: document.getElementById('aiModel').value, apiKey: document.getElementById('aiKey').value, prompt: document.getElementById('outputBlindado').value }) });
      const data = await resp.json();
      document.getElementById('inputRespostaIA').value = data.reply;
      restaurarDocumentoFinal(); mostrarToast("Done!");
    } finally { btn.disabled = false; }
  }

  function restaurarDocumentoFinal() {
    let r = document.getElementById('inputRespostaIA').value;
    if (!r.trim()) return mostrarToast("Paste AI response first.");
    for (const [tok, val] of Object.entries(cofre)) r = r.split(tok).join(val);
    document.getElementById('outputFinal').value = r; mostrarToast("Restored!");
  }

  function copiarTexto(id) { const el = document.getElementById(id); if (!el.value) return; navigator.clipboard.writeText(el.value); mostrarToast("Copied!"); }

  async function baixarPdfTarjado() {
    if (!ultimoPdfBruto) return mostrarToast("Drop a .PDF file first.");
    const cofreEnc = encodeURIComponent(JSON.stringify(getCofreAtivo()));
    const resp = await fetch('/redact_pdf', { method: 'POST', headers: { 'X-Cofre': cofreEnc }, body: await ultimoPdfBruto.arrayBuffer() });
    if (!resp.ok) return mostrarToast("Error redacting PDF.");
    const a = document.createElement('a'); a.href = URL.createObjectURL(await resp.blob()); a.download = `${nomeBase}_REDACTED.pdf`; a.click();
    mostrarToast("Redacted PDF downloaded!");
  }

  async function exportarArquivo(formato) {
    const txt = document.getElementById('outputFinal').value;
    if ((formato === 'docx' || formato === 'pdf') && !txt.trim()) return mostrarToast("Restore final document first.");
    if ((formato === 'xlsx' || formato === 'certificado_pdf') && !ultimoHash) return mostrarToast("Shield a document first.");
    const resp = await fetch('/export', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ formato, texto: txt, cofre: getCofreAtivo(), hash: ultimoHash, perfil: perfilAtual }) });
    const ext = { docx: '.docx', pdf: '.pdf', xlsx: '_AUDIT.xlsx', certificado_pdf: '_CERTIFICATE.pdf' };
    const a = document.createElement('a'); a.href = URL.createObjectURL(await resp.blob()); a.download = `${nomeBase}${ext[formato]}`; a.click();
    mostrarToast("Downloaded!");
  }

  function carregarDemonstracao() {
    ultimoPdfBruto = null;
    document.getElementById('inputOriginal').value = "SERVICE & NDA AGREEMENT\nParty A: DARLAN MARTINS MORAIS, CPF 123.456.789-00, Quadra 18 Conjunto C Lote 12, email darlan@example.com, Tel (61) 99876-5432.\nParty B: HORIZON CONSTRUCTION CORP S/A, CNPJ 12.345.678/0001-99, ZIP 70.000-000.\nCase: 0004821-77.2026.5.10.0014 | Bar ID: OAB/DF 48.912 | Amount: R$ 168.819,98.";
    executarBlindagem(); mostrarToast("Sample loaded!");
  }

  function limparTela() {
    cofre = {}; termosExtras = []; ultimoHash = ""; ignorados.clear(); textoBlindadoBase = ""; ultimoPdfBruto = null;
    ['inputOriginal','outputBlindado','inputRespostaIA','outputFinal'].forEach(id => document.getElementById(id).value = '');
    renderizarPreviewDestacado(""); document.getElementById('tokenList').innerHTML = "..."; document.getElementById('metricCount').innerText = "0";
  }

  inicializarPagina();
</script></body></html>"""
