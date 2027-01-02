# -*- coding: utf-8 -*-
HTML_TOP = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Strata Privacy Shield — AI Zero-Upload Redaction</title>
  <style>
    :root { --bg:#f8fafc; --surface:#ffffff; --border:#e2e8f0; --border-strong:#cbd5e1; --text:#0f172a; --muted:#475569; --primary:#059669; --blue:#2563eb; --indigo:#4f46e5; --danger:#dc2626; }
    * { box-sizing: border-box; font-family: 'Segoe UI', system-ui, sans-serif; }
    body { margin: 0; background: linear-gradient(180deg, #e0f2fe 0%, #f8fafc 320px); color: var(--text); }
    .navbar { background: #fff; border-bottom: 1px solid var(--border); position: sticky; top: 0; z-index: 50; }
    .nav-inner { max-width: 1240px; margin: 0 auto; padding: 14px 24px; display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }
    .logo-wrap { display: flex; align-items: center; gap: 10px; }
    .logo-icon { width: 36px; height: 36px; border-radius: 9px; background: linear-gradient(135deg, #059669, #2563eb); display: flex; align-items: center; justify-content: center; font-weight: 800; color: #fff; }
    .logo-tag { font-size: 11.5px; font-weight: 600; padding: 4px 10px; border-radius: 999px; background: #ecfdf5; color: var(--primary); border: 1px solid #a7f3d0; }
    .container { max-width: 1240px; margin: 0 auto; padding: 72px 24px 60px; }
    .hero { text-align: center; max-width: 760px; margin: 0 auto 26px; }
    .hero h1 { font-size: 30px; font-weight: 800; margin: 0 0 10px; }
    .hero p { font-size: 15px; color: var(--muted); margin: 0 0 16px; }
    .settings-drawer { display: none; background: #fff; border: 1px solid var(--border-strong); border-radius: 12px; padding: 14px 20px; margin-bottom: 20px; align-items: center; gap: 10px; flex-wrap: wrap; }
    .settings-drawer.open { display: flex; }
    select, input[type="text"], input[type="password"] { background: #fff; border: 1px solid var(--border-strong); color: var(--text); padding: 8px 12px; border-radius: 8px; font-size: 13px; }
    .upload-card { background: #fff; border: 2px dashed #93c5fd; border-radius: 16px; padding: 28px 20px; text-align: center; cursor: pointer; margin-bottom: 20px; }
    .upload-card:hover { border-color: var(--primary); background: #f0fdf4; }
    .metrics-strip { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 20px; }
    .metric-box { background: #fff; border: 1px solid var(--border); border-radius: 12px; padding: 14px 18px; }
    .metric-label { font-size: 11px; font-weight: 700; color: var(--muted); text-transform: uppercase; }
    .metric-val { font-size: 20px; font-weight: 800; margin-top: 4px; }
    .shield-panel, .step-card { background: #fff; border: 1px solid var(--border); border-radius: 14px; padding: 18px 20px; margin-bottom: 20px; }
    .token-list { max-height: 110px; overflow-y: auto; margin: 10px 0; }
    .token-pill { background: #f8fafc; border: 1px solid #cbd5e1; padding: 4px 10px; border-radius: 7px; font-family: Consolas, monospace; color: #0369a1; margin: 4px 6px 0 0; display: inline-block; font-size: 12px; cursor: pointer; }
    .workspace-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
    textarea { width: 100%; height: 210px; background: #f8fafc; color: #0f172a; border: 1px solid var(--border-strong); border-radius: 10px; padding: 12px; font-size: 13px; line-height: 1.55; }
    .preview-box { width: 100%; height: 210px; background: #f1f5f9; border: 1px solid var(--border-strong); border-radius: 10px; padding: 12px; font-size: 13px; line-height: 1.6; overflow-y: auto; white-space: pre-wrap; }
    .hl-tag { background: #dcfce7; color: #065f46; border: 1px solid #6ee7b7; padding: 1px 6px; border-radius: 5px; font-family: Consolas, monospace; font-weight: 700; font-size: 12px; }
    .btn-row { display: flex; gap: 8px; margin-top: 12px; flex-wrap: wrap; align-items: center; }
    button { border: none; border-radius: 8px; padding: 9px 14px; font-weight: 600; font-size: 13px; cursor: pointer; }
    .btn-primary { background: var(--primary); color: #fff; }
    .btn-indigo { background: var(--indigo); color: #fff; }
    .btn-blue { background: var(--blue); color: #fff; }
    .btn-secondary { background: #fff; color: #334155; border: 1px solid var(--border-strong); }
    .btn-danger { background: #fef2f2; color: var(--danger); border: 1px solid #fecaca; }
    .toast { position: fixed; bottom: 20px; right: 20px; z-index: 999; background: #0f172a; color: #fff; padding: 11px 16px; border-radius: 9px; font-size: 13px; font-weight: 600; opacity: 0; transition: 0.2s; pointer-events: none; }
    .toast.show { opacity: 1; }
    @media (max-width: 900px) { .workspace-grid, .metrics-strip { grid-template-columns: 1fr; } }
  </style>
</head>
<body>
  <div class="toast" id="toastBox">OK</div>
  <nav class="navbar"><div class="nav-inner">
    <div class="logo-wrap"><div class="logo-icon">S</div><strong>Strata Shield</strong><span class="logo-tag" id="ocrPill">Zero-Upload &bull; Local</span></div>
    <div style="display:flex; gap:8px; flex-wrap:wrap;">
      <select id="langSelect" onchange="mudarIdioma(this.value)">
        <option value="pt">Português (BR)</option>
        <option value="en">English (US)</option>
        <option value="es">Español</option>
      </select>
      <select id="sessionSelect" onchange="carregarSessaoSalva(this.value)"><option value="">Histórico de Sessões</option></select>
      <button type="button" class="btn-secondary" id="btnSettings" onclick="toggleSettings()">Configurar Motor IA</button>
      <button type="button" class="btn-danger" id="btnClear" onclick="limparTela()">Limpar</button>
    </div>
  </div></nav>
  <main class="container">
    <section class="hero">
      <h1 id="heroTitle">Use Inteligência Artificial nos seus documentos sem expor dados sigilosos</h1>
      <p id="heroSub">Arraste contratos, processos, prontuários ou planilhas fiscais. O Strata oculta CPFs, nomes e valores localmente e reconstitui o documento pronto em segundos.</p>
      <button type="button" class="btn-secondary" id="btnDemo" onclick="carregarDemonstracao()">Testar com Contrato de Exemplo</button>
    </section>
    <div class="settings-drawer" id="settingsDrawer">
      <strong id="lblProvider">Provedor IA:</strong>
      <select id="aiProvider" onchange="ajustarEndpoint()">
        <option value="strata">Strata Proxy Local (4000)</option>
        <option value="ollama">Ollama Local (11434)</option>
        <option value="openai">OpenAI API</option>
      </select>
      <input type="text" id="aiModel" value="gpt-4o-mini" style="width:150px;">
      <input type="password" id="aiKey" value="sk-strata-local" style="width:150px;">
    </div>
    <div class="upload-card" id="dropZone" onclick="document.getElementById('fileInput').click()">
      <input type="file" id="fileInput" accept=".pdf,.docx,.xlsx,.txt" multiple style="display:none" onchange="enviarLoteLocal(this.files)">
      <div id="dropTitle" style="font-size:16px; font-weight:700; margin-bottom:6px;">+ Arraste seus arquivos aqui (.PDF, .DOCX, .XLSX, .TXT) ou clique para selecionar</div>
      <div id="fileStatus" style="font-size:13px; color:#475569;">Suporta PDF digital, PDF escaneado (OCR), Word e Excel.</div>
    </div>
    <section class="metrics-strip">
      <div class="metric-box"><div class="metric-label" id="lblMet1">Entidades Protegidas</div><div class="metric-val" style="color:#059669;" id="metricCount">0</div></div>
      <div class="metric-box"><div class="metric-label" id="lblMet2">Exposição Externa</div><div class="metric-val" style="color:#2563eb;">0 KB (Zero-Upload)</div></div>
      <div class="metric-box"><div class="metric-label" id="lblMet3">Risco de Privacidade</div><div class="metric-val" id="metricRisk">Aguardando</div></div>
      <div class="metric-box"><div class="metric-label" id="lblMet4">Tempo</div><div class="metric-val" id="metricTime">-- ms</div></div>
    </section>
    <section class="shield-panel">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
        <div><strong id="lblVault">Cofre de Dados Protegidos</strong> <span id="areaDetectedBadge" style="margin-left:8px; font-size:12px; color:#4338ca; background:#eef2ff; padding:3px 10px; border-radius:999px;">Detecção Automática</span></div>
        <button type="button" class="btn-secondary" id="btnExportXlsx" onclick="exportarArquivo('xlsx')">Baixar Planilha Auditoria (.XLSX)</button>
      </div>
      <div class="token-list" id="tokenList" style="color:#475569; font-size:13px;">Nenhum dado sensível processado ainda.</div>
      <div style="display:flex; gap:8px; padding-top:10px; border-top:1px solid #e2e8f0;">
        <input type="text" id="termoManual" placeholder="Ocultar palavra ou sigla extra..." style="flex:1;">
        <button type="button" class="btn-secondary" id="btnAddTerm" onclick="adicionarTermoManual()">+ Ocultar Termo</button>
      </div>
    </section>
    <section class="workspace-grid">
      <div class="step-card">
        <div style="display:flex; justify-content:space-between; margin-bottom:8px;"><strong id="lblBox1">1. Documento Original</strong><span id="docPages" style="font-size:12px; color:#475569;"></span></div>
        <textarea id="inputOriginal" placeholder="Solte um arquivo acima ou cole seu texto aqui..."></textarea>
        <div class="btn-row">
          <button type="button" class="btn-primary" id="btnShield" onclick="executarBlindagem()">Blindar Documento</button>
          <select id="taskPreset" onchange="if(textoBlindadoBase) aplicarFiltroSeletivo()">
            <option value="padrao" id="optTask1">Tarefa: Análise Completa</option>
            <option value="cronologia" id="optTask2">Tarefa: Linha do Tempo</option>
            <option value="riscos" id="optTask3">Tarefa: Mapa de Riscos</option>
            <option value="valores" id="optTask4">Tarefa: Auditoria de Valores</option>
          </select>
          <button type="button" class="btn-indigo" id="btnAutoIA" onclick="executarFluxoCompleto1Clique()">Executar IA (1-Clique)</button>
        </div>
      </div>
      <div class="step-card">
        <div style="display:flex; justify-content:space-between; margin-bottom:8px;"><strong id="lblBox2">2. Texto Blindado (Seguro para IA)</strong><span id="statsBadge" style="font-size:12px; color:#059669; font-weight:700;"></span></div>
        <textarea id="outputBlindado" style="display:none;" readonly></textarea>
        <div class="preview-box" id="previewBlindado">O texto anonimizado aparecerá aqui...</div>
        <div class="btn-row">
          <button type="button" class="btn-blue" id="btnCopySafe" onclick="copiarTexto('outputBlindado')">Copiar Prompt Seguro</button>
          <button type="button" class="btn-secondary" id="btnCertPdf" onclick="exportarArquivo('certificado_pdf')">Certificado LGPD (.PDF)</button>
          <button type="button" class="btn-danger" id="btnRedactPdf" onclick="baixarPdfTarjado()">Tarjar PDF Original (Tarja Preta)</button>
        </div>
      </div>
    </section>
    <section class="workspace-grid">
      <div class="step-card">
        <div style="margin-bottom:8px;"><strong id="lblBox3">3. Retorno da Inteligência Artificial</strong></div>
        <textarea id="inputRespostaIA" placeholder="Cole aqui a resposta da IA..."></textarea>
        <div class="btn-row"><button type="button" class="btn-primary" id="btnRestore" onclick="restaurarDocumentoFinal()">Restaurar Dados Originais</button></div>
      </div>
      <div class="step-card">
        <div style="margin-bottom:8px;"><strong id="lblBox4">4. Documento Final Pronto</strong></div>
        <textarea id="outputFinal" readonly placeholder="O documento final pronto aparecerá aqui..."></textarea>
        <div class="btn-row">
          <button type="button" class="btn-blue" id="btnCopyFinal" onclick="copiarTexto('outputFinal')">Copiar</button>
          <button type="button" class="btn-primary" id="btnDownDocx" onclick="exportarArquivo('docx')">Baixar Word (.DOCX)</button>
          <button type="button" class="btn-secondary" id="btnDownPdf" onclick="exportarArquivo('pdf')">Baixar PDF (.PDF)</button>
        </div>
      </div>
    </section>
    <div style="font-size:12px; color:#475569; display:flex; justify-content:space-between;" id="auditFooter">
      <span id="auditHash">Cofre SQLite ativo</span><span>Strata Sovereign Enterprise (Global Edition)</span>
    </div>
  </main>
"""
