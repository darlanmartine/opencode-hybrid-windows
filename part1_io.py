# -*- coding: utf-8 -*-
import io, textwrap
from datetime import datetime
from pypdf import PdfReader
import docx
from docx.shared import Pt, Inches, RGBColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
import openpyxl
from part1_backend import HAS_OCR, OCR_ENGINE, FONT_REG, FONT_BOLD, fitz

def extrair_arquivo(raw, fname):
    if fname.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(raw))
        text = "\n\n".join(p.extract_text() or "" for p in reader.pages).strip()
        info = f"({len(reader.pages)} págs PDF)"
        if len(text) < 25 and HAS_OCR:
            doc_fitz = fitz.open(stream=raw, filetype="pdf")
            ocr_pages = []
            for idx, page in enumerate(doc_fitz):
                pix = page.get_pixmap(dpi=180)
                res, _ = OCR_ENGINE(pix.tobytes("png"))
                if res: ocr_pages.append(f"--- Página {idx+1} (OCR) ---\n" + "\n".join(item[1] for item in res))
            text = "\n\n".join(ocr_pages).strip()
            info = f"({len(doc_fitz)} págs PDF via OCR)"
        if not text: raise ValueError("Não foi possível extrair texto deste PDF.")
        return text, info
    elif fname.endswith(".docx"):
        d = docx.Document(io.BytesIO(raw))
        return "\n".join(p.text for p in d.paragraphs).strip(), "(Word DOCX)"
    elif fname.endswith(".xlsx"):
        wb = openpyxl.load_workbook(io.BytesIO(raw), data_only=True)
        linhas = []
        for sheet in wb.sheetnames:
            ws = wb[sheet]
            linhas.append(f"--- Aba: {sheet} ---")
            for row in ws.iter_rows(values_only=True):
                vals = [str(v) for v in row if v is not None]
                if vals: linhas.append(" | ".join(vals))
        return "\n".join(linhas).strip(), "(Planilha XLSX)"
    return raw.decode("utf-8", errors="ignore").strip(), "(TXT)"

def tarjar_pdf_fisico(raw_pdf_bytes, cofre):
    if not fitz: raise ValueError("Motor PyMuPDF indisponível.")
    doc = fitz.open(stream=raw_pdf_bytes, filetype="pdf")
    valores = sorted(set(cofre.values()), key=len, reverse=True)
    for page in doc:
        achou = 0
        for val in valores:
            if len(val) < 3: continue
            for rect in page.search_for(val):
                page.add_redact_annot(rect, fill=(0.05, 0.05, 0.05))
                achou += 1
        if achou == 0 and OCR_ENGINE:
            scale = 150 / 72.0
            pix = page.get_pixmap(dpi=150)
            res, _ = OCR_ENGINE(pix.tobytes("png"))
            if res:
                for box, txt_ocr, _ in res:
                    if any(v.lower() in txt_ocr.lower() for v in valores if len(v) >= 4):
                        xs = [p[0] / scale for p in box]
                        ys = [p[1] / scale for p in box]
                        rect = fitz.Rect(min(xs), min(ys), max(xs), max(ys))
                        page.add_redact_annot(rect, fill=(0.05, 0.05, 0.05))
        page.apply_redactions()
    buf = io.BytesIO()
    doc.save(buf, garbage=4, deflate=True)
    return buf.getvalue()

def gerar_pdf(titulo, linhas, hash_str):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    largura, altura = A4
    def cab():
        c.setFillColorRGB(0.06, 0.09, 0.16)
        c.rect(0, altura - 68, largura, 68, fill=1, stroke=0)
        c.setFillColorRGB(1, 1, 1)
        c.setFont(FONT_BOLD, 13)
        c.drawString(45, altura - 34, titulo)
        c.setFont(FONT_REG, 8)
        c.drawString(45, altura - 50, f"Strata Sovereign Enterprise | SHA-256: {hash_str[:52]}...")
        c.setFillColorRGB(0.1, 0.1, 0.1)
    cab()
    y = altura - 95
    c.setFont(FONT_REG, 10)
    for par in linhas.split("\n"):
        if not par.strip(): y -= 8; continue
        for line in textwrap.wrap(par, width=90, break_long_words=True):
            c.drawString(50, y, line)
            y -= 15
            if y < 55: c.showPage(); cab(); y = altura - 95; c.setFont(FONT_REG, 10)
    c.save()
    return buf.getvalue()

def exportar_bytes(formato, texto, cofre, h, perfil):
    if formato == "docx":
        doc = docx.Document()
        for sec in doc.sections:
            sec.top_margin, sec.bottom_margin = Inches(1.0), Inches(0.8)
            sec.left_margin, sec.right_margin = Inches(1.1), Inches(0.8)
        t = doc.add_heading("DOCUMENTO PROCESSADO — STRATA SOVEREIGN", level=1)
        t.runs[0].font.color.rgb = RGBColor(15, 23, 42)
        sub = doc.add_paragraph(f"Auditoria LGPD Local | Área: {perfil.upper()} | SHA-256: {h[:36]}...")
        sub.runs[0].font.size = Pt(8.5)
        for p in texto.split("\n"):
            par = doc.add_paragraph(p)
            par.paragraph_format.space_after = Pt(6)
            for r in par.runs: r.font.name, r.font.size = "Calibri", Pt(11)
        buf = io.BytesIO(); doc.save(buf)
        return buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    elif formato == "pdf":
        return gerar_pdf("DOCUMENTO FINAL CONSOLIDADO — STRATA SOVEREIGN", texto, h), "application/pdf"
    elif formato == "certificado_pdf":
        rel = f"CERTIFICADO TECNICO DE CONFORMIDADE LGPD\nData/Hora: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\nArea: {perfil.upper()}\nEntidades Protegidas: {len(cofre)}\nSHA-256: {h}\n\nETIQUETAS MASCARADAS:\n" + "\n".join(f"- {k} ({k.strip('[]').rsplit('_', 1)[0]})" for k in cofre.keys())
        return gerar_pdf("CERTIFICADO OFICIAL DE CONFORMIDADE LGPD", rel, h), "application/pdf"
    elif formato == "xlsx":
        wb = openpyxl.Workbook()
        ws = wb.active; ws.title = "Auditoria LGPD"
        ws.append(["Etiqueta Protegida", "Categoria", "Valor Original", "Data/Hora", "Hash"])
        agora = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        for tok, val in cofre.items(): ws.append([tok, tok.strip("[]").rsplit("_", 1)[0], val, agora, h[:24]])
        buf = io.BytesIO(); wb.save(buf)
        return buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    raise ValueError("Formato inválido")
