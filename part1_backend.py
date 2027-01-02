# -*- coding: utf-8 -*-
import io, re, sqlite3, hashlib, textwrap
from datetime import datetime
from pypdf import PdfReader
import docx
from docx.shared import Pt, Inches, RGBColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import openpyxl

try:
    import pymupdf as fitz
    from rapidocr_onnxruntime import RapidOCR
    OCR_ENGINE = RapidOCR()
    HAS_OCR = True
except Exception:
    OCR_ENGINE = None
    HAS_OCR = False

try:
    pdfmetrics.registerFont(TTFont("ArialCustom", r"C:\Windows\Fonts\arial.ttf"))
    pdfmetrics.registerFont(TTFont("ArialBold", r"C:\Windows\Fonts\arialbd.ttf"))
    FONT_REG, FONT_BOLD = "ArialCustom", "ArialBold"
except Exception:
    FONT_REG, FONT_BOLD = "Helvetica", "Helvetica-Bold"

DB_PATH = "strata_final.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("CREATE TABLE IF NOT EXISTS sessions (session_id TEXT PRIMARY KEY, created_at TEXT, nome_base TEXT, perfil TEXT, cofre_json TEXT, hash_sha256 TEXT)")
    conn.commit()
    conn.close()

init_db()

PRENOMES_BR = {
    "João", "José", "Antônio", "Francisco", "Carlos", "Paulo", "Pedro", "Lucas", "Luiz", "Luís",
    "Marcos", "Gabriel", "Rafael", "Daniel", "Marcelo", "Bruno", "Eduardo", "Felipe", "Raimundo",
    "Rodrigo", "Manoel", "Mateus", "André", "Fernando", "Fábio", "Leonardo", "Gustavo", "Guilherme",
    "Leandro", "Tiago", "Thiago", "Anderson", "Ricardo", "Márcio", "Jorge", "Sebastião", "Alexandre",
    "Roberto", "Edson", "Diego", "Vitor", "Victor", "Sérgio", "Cláudio", "Matheus", "Renato", "Alex",
    "Darlan", "Wellington", "Jefferson", "Emerson", "Cristiano", "Fabrício", "Vinícius", "Caio", "Igor",
    "Henrique", "Murilo", "Danilo", "Douglas", "Jonathan", "Wesley", "Rogério", "César", "Flávio",
    "Maria", "Ana", "Francisca", "Antônia", "Adriana", "Juliana", "Márcia", "Fernanda", "Patrícia",
    "Aline", "Sandra", "Camila", "Amanda", "Bruna", "Jéssica", "Letícia", "Júlia", "Luciana", "Vanessa",
    "Mariana", "Gabriela", "Vera", "Vitória", "Larissa", "Cláudia", "Beatriz", "Rita", "Luana", "Sônia",
    "Renata", "Eliane", "Josefa", "Simone", "Natália", "Cristiane", "Carla", "Débora", "Rosângela",
    "Jaqueline", "Daniela", "Aparecida", "Helena", "Raquel", "Fátima", "Bianca", "Tatiane", "Fabiana"
}

def detectar_area(texto):
    t = texto.lower()
    scores = {
        "juridico": sum(t.count(w) for w in ["processo", "reclamante", "reclamada", "autor", "réu", "juiz", "tribunal", "oab", "petição", "sentença", "acórdão", "trt", "tst", "stj", "stf"]),
        "contabil": sum(t.count(w) for w in ["nfe", "nf-e", "icms", "iss", "tributo", "fiscal", "balanço", "faturamento", "fornecedor", "imposto", "danfe", "contábil"]),
        "saude": sum(t.count(w) for w in ["paciente", "prontuário", "clínica", "médico", "crm", "diagnóstico", "exame", "ressonância", "cid", "hospital", "cirurgia", "laudo médico"]),
        "contratos": sum(t.count(w) for w in ["contratante", "contratada", "cláusula", "rescisão", "vigência", "multa", "objeto do contrato", "prestação de serviços", "foro"])
    }
    melhor = max(scores, key=scores.get)
    return melhor if scores[melhor] > 0 else "geral"

def blindar_texto(texto, termos_extras):
    cofre, reverso, contadores = {}, {}, {}
    def tok(cat, val):
        limpo = val.strip()
        if not limpo or len(limpo) < 2: return val
        if limpo in reverso: return reverso[limpo]
        contadores[cat] = contadores.get(cat, 0) + 1
        etiqueta = f"[{cat}_{contadores[cat]}]"
        cofre[etiqueta] = limpo
        reverso[limpo] = etiqueta
        return etiqueta

    blindado = texto
    for t in termos_extras:
        if t and t.strip():
            blindado = re.sub(rf"\b{re.escape(t.strip())}\b", lambda m: tok("SIGILO", m.group(0)), blindado)

    blindado = re.sub(r"\b\d{44}\b", lambda m: tok("CHAVE_NFE", m.group(0)), blindado)
    blindado = re.sub(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b", lambda m: tok("CNPJ", m.group(0)), blindado)
    blindado = re.sub(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b", lambda m: tok("CPF", m.group(0)), blindado)
    blindado = re.sub(r"\b\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}\b", lambda m: tok("PROCESSO_CNJ", m.group(0)), blindado)
    blindado = re.sub(r"\bIDs?\.?\s*[a-f0-9]{6,10}\b", lambda m: tok("ID_DOC", m.group(0)), blindado, flags=re.I)
    blindado = re.sub(r"\b(?:OAB|CRM|CRC|CREA)/[A-Z]{2}\s*\d[\d\.]*\b", lambda m: tok("REGISTRO_PROF", m.group(0)), blindado, flags=re.I)
    blindado = re.sub(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", lambda m: tok("EMAIL", m.group(0)), blindado)
    blindado = re.sub(r"(\(?\d{2}\)?\s?9?\d{4}-\d{4})", lambda m: tok("TEL", m.group(0)), blindado)
    blindado = re.sub(r"\b\d{2}\.\d{3}-\d{3}\b", lambda m: tok("CEP", m.group(0)), blindado)
    blindado = re.sub(r"(?i)\b(?:Quadra|Rua|Avenida|Av\.|Alameda|Travessa|SIA|Setor)\s+[A-Za-z0-9ÁÉÍÓÚÂÊÔÃÕÇ\s,.-]{6,65}?(?=\s*(?:,|CEP|\n|\.|Tel|CPF|$))", lambda m: tok("ENDERECO", m.group(0)), blindado)
    blindado = re.sub(r"R\$\s?\d{1,3}(?:\.\d{3})*,\d{2}", lambda m: tok("VALOR", m.group(0)), blindado)
    blindado = re.sub(r"\b([A-ZÁÉÍÓÚÂÊÔÃÕÇ0-9][A-ZÁÉÍÓÚÂÊÔÃÕÇ0-9\s&\.-]{2,45}\s+(?:LTDA|S/A|S\.A\.|EIRELI|ME|EPP))\b", lambda m: tok("EMPRESA", m.group(0)), blindado)
    blindado = re.sub(r"(?i)(?:Sr\.|Sra\.|Dr\.|Dra\.|Contratante|Contratada|Autor|Réu|Reu|Reclamante|Reclamada|Cliente|Paciente|Advogadoa|Advogado|Testemunha|Sócio|Socio)(?:\s*\d+)?\s*:\s*([A-ZÁÉÍÓÚÂÊÔÃÕÇ][A-ZÁÉÍÓÚÂÊÔÃÕÇa-záéíóúâêôãõç\s]{4,60}?)(?=\s*(?:,|\n|\.|CPF|CNPJ|OAB|inscrit|brasileir|$))", lambda m: m.group(0).replace(m.group(1), tok("PESSOA", m.group(1))), blindado)
    blindado = re.sub(r"\b([A-ZÁÉÍÓÚÂÊÔÃÕÇ][A-ZÁÉÍÓÚÂÊÔÃÕÇa-záéíóúâêôãõç]+(?:\s+(?:de|da|do|dos|das|e|DE|DA|DO|[A-ZÁÉÍÓÚÂÊÔÃÕÇ][A-ZÁÉÍÓÚÂÊÔÃÕÇa-záéíóúâêôãõç]+)){1,4})(?=\s*,\s*(?:brasileir|inscrit|portador|residente|solteir|casad|divorciad))", lambda m: tok("PESSOA", m.group(1)), blindado, flags=re.I)

    def nome_solto(match):
        cand = match.group(0)
        palavras = cand.split()
        if palavras[0].capitalize() in PRENOMES_BR and len(palavras) >= 2:
            return tok("PESSOA", cand)
        return cand

    blindado = re.sub(r"\b[A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõçA-ZÁÉÍÓÚÂÊÔÃÕÇ]+(?:\s+(?:de|da|do|dos|das|e|DE|DA|DO|[A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõçA-ZÁÉÍÓÚÂÊÔÃÕÇ]+)){1,4}\b", nome_solto, blindado)
    perfil = detectar_area(texto)
    h = hashlib.sha256((blindado + datetime.now().isoformat()).encode("utf-8")).hexdigest()
    return blindado, cofre, h, perfil
