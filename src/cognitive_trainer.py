import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

DB_PATH = Path("strata_brain_memory.db")

class CognitiveBrainTrainer:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        conn = sqlite3.connect(str(self.db_path))
        conn.execute("""
            CREATE TABLE IF NOT EXISTS episodic_memory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT,
                domain TEXT,
                keywords TEXT,
                prompt TEXT,
                gold_response TEXT,
                score REAL
            )
        """)
        conn.commit()
        conn.close()

    @staticmethod
    def _extract_keywords(text: str) -> set[str]:
        tokens = re.findall(r"[a-zA-Z0-9_]{3,}", text.lower())
        stop = {"para", "com", "uma", "que", "como", "the", "and", "for", "with"}
        return {t for t in tokens if t not in stop}

    def store_gold_example(self, domain: str, prompt: str, response: str, score: float = 1.0) -> None:
        kw = " ".join(sorted(self._extract_keywords(prompt)))
        conn = sqlite3.connect(str(self.db_path))
        exists = conn.execute("SELECT id FROM episodic_memory WHERE prompt = ? LIMIT 1", (prompt,)).fetchone()
        if exists:
            conn.execute("UPDATE episodic_memory SET gold_response = ?, created_at = ? WHERE id = ?", (response, datetime.now(timezone.utc).isoformat(), exists[0]))
        else:
            conn.execute(
                "INSERT INTO episodic_memory (created_at, domain, keywords, prompt, gold_response, score) VALUES (?, ?, ?, ?, ?, ?)",
                (datetime.now(timezone.utc).isoformat(), domain, kw, prompt, response, score),
            )
        conn.execute("DELETE FROM episodic_memory WHERE id NOT IN (SELECT id FROM episodic_memory ORDER BY score DESC, id DESC LIMIT 500)")
        conn.commit()
        conn.close()

    def retrieve_context_hints(self, user_query: str, top_k: int = 2) -> str:
        q_kw = self._extract_keywords(user_query)
        if not q_kw or not self.db_path.exists():
            return ""
        conn = sqlite3.connect(str(self.db_path))
        rows = conn.execute("SELECT domain, keywords, prompt, gold_response FROM episodic_memory ORDER BY score DESC, id DESC LIMIT 50").fetchall()
        conn.close()

        scored = []
        for domain, kw_str, pr, resp in rows:
            r_kw = set(kw_str.split())
            overlap = len(q_kw & r_kw)
            if overlap > 0:
                scored.append((overlap, domain, pr, resp))
        scored.sort(key=lambda x: x[0], reverse=True)
        if not scored:
            return ""

        blocks = ["[STRATA EPISODIC MEMORY ? VERIFIED GOLD PATTERNS]"]
        for _, dom, pr, resp in scored[:top_k]:
            blocks.append(f"Domain: {dom} | Ref Task: {pr[:120]}\nVerified Output:\n{resp[:600]}")
        return "\n---\n".join(blocks)

    def get_memory_stats(self) -> Dict[str, Any]:
        if not self.db_path.exists():
            return {"learned_patterns": 0}
        conn = sqlite3.connect(str(self.db_path))
        count = conn.execute("SELECT COUNT(*) FROM episodic_memory").fetchone()[0]
        conn.close()
        return {"learned_patterns": count, "db_path": str(self.db_path)}
