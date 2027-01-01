from pathlib import Path
from typing import Any, Dict, List
from pypdf import PdfReader

class StrataDocVault:
    def extract_pdf_text(self, pdf_path: str, max_chars: int = 3500) -> Dict[str, Any]:
        p = Path(pdf_path)
        if not p.exists():
            raise FileNotFoundError(f"PDF nao encontrado: {pdf_path}")
        reader = PdfReader(str(p))
        pages_text: List[str] = []
        for idx, page in enumerate(reader.pages, 1):
            txt = (page.extract_text() or "").strip()
            if txt:
                pages_text.append(f"[Pagina {idx}] {txt}")
        full_text = "\n".join(pages_text)
        return {
            "file_name": p.name,
            "page_count": len(reader.pages),
            "total_chars": len(full_text),
            "excerpt": full_text[:max_chars],
        }
