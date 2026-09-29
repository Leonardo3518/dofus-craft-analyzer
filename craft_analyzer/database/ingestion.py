"""
craft_analyzer/database/ingestion.py
Motor de Ingestão de Dados Estáticos e Criação do Banco Relacional SQLite.
"""

from pathlib import Path
import glob
import logging
import re
import sqlite3
from typing import Dict, List, Tuple

from craft_analyzer.config import DB_PATH, MARKDOWN_DIR, DATA_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


class DatabaseIngestor:
    def __init__(self, db_path: Path = DB_PATH, markdown_dir: Path = MARKDOWN_DIR):
        self.db_path = Path(db_path)
        self.markdown_dir = Path(markdown_dir)
        from craft_analyzer.config import BUNDLE_DIR
        candidate = Path(__file__).resolve().parent / "schema.sql"
        if not candidate.exists():
            candidate = BUNDLE_DIR / "craft_analyzer" / "database" / "schema.sql"
        self.schema_file = candidate

    def init_database(self) -> sqlite3.Connection:
        """Cria as tabelas e índices no SQLite a partir do arquivo schema.sql."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")

        if self.schema_file.exists():
            with open(self.schema_file, "r", encoding="utf-8") as f:
                conn.executescript(f.read())
        else:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS tipos_itens (
                    id INTEGER PRIMARY KEY,
                    nome_tipo TEXT NOT NULL,
                    super_tipo TEXT NOT NULL,
                    categoria_id INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS items (
                    id INTEGER PRIMARY KEY,
                    nome TEXT NOT NULL,
                    nivel INTEGER NOT NULL DEFAULT 1,
                    tipo_id INTEGER,
                    tipo_nome TEXT,
                    peso_pods INTEGER DEFAULT 0,
                    preco_base INTEGER DEFAULT 0,
                    descricao TEXT,
                    FOREIGN KEY (tipo_id) REFERENCES tipos_itens (id)
                );
                CREATE INDEX IF NOT EXISTS idx_items_nome ON items (nome COLLATE NOCASE);
                CREATE INDEX IF NOT EXISTS idx_items_tipo ON items (tipo_id);
                CREATE INDEX IF NOT EXISTS idx_items_nivel ON items (nivel);
                CREATE TABLE IF NOT EXISTS receitas (
                    item_id INTEGER PRIMARY KEY,
                    nome_item TEXT NOT NULL,
                    nivel INTEGER NOT NULL,
                    qtd_ingredientes INTEGER NOT NULL,
                    FOREIGN KEY (item_id) REFERENCES items (id)
                );
                CREATE TABLE IF NOT EXISTS receita_ingredientes (
                    item_id INTEGER NOT NULL,
                    ingrediente_id INTEGER NOT NULL,
                    quantidade INTEGER NOT NULL,
                    PRIMARY KEY (item_id, ingrediente_id),
                    FOREIGN KEY (item_id) REFERENCES receitas (item_id),
                    FOREIGN KEY (ingrediente_id) REFERENCES items (id)
                );
                CREATE INDEX IF NOT EXISTS idx_receita_ing_item ON receita_ingredientes (item_id);
                CREATE INDEX IF NOT EXISTS idx_receita_ing_insumo ON receita_ingredientes (ingrediente_id);
                CREATE TABLE IF NOT EXISTS hdv_precos (
                    item_id INTEGER PRIMARY KEY,
                    nome_hdv TEXT,
                    lote_1 INTEGER DEFAULT 0,
                    lote_10 INTEGER DEFAULT 0,
                    lote_100 INTEGER DEFAULT 0,
                    lote_1000 INTEGER DEFAULT 0,
                    data_atualizacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (item_id) REFERENCES items (id)
                );
            """)
        return conn

    def ingest_tipos(self, conn: sqlite3.Connection) -> Dict[str, int]:
        """Importa os tipos de itens de 01_Tipos_de_Itens.md."""
        file_path = self.markdown_dir / "01_Tipos_de_Itens.md"
        if not file_path.exists():
            logger.warning(f"Arquivo não encontrado: {file_path}")
            return {}

        tipos_map = {}
        rows: List[Tuple[int, str, str, int]] = []

        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line.startswith("|") or "ID Categoria" in line or "---" in line:
                    continue
                parts = [p.strip() for p in line.split("|")[1:-1]]
                if len(parts) >= 4:
                    try:
                        tipo_id = int(parts[0])
                        nome_tipo = parts[1]
                        super_tipo = parts[2]
                        categoria_id = int(parts[3])
                        rows.append((tipo_id, nome_tipo, super_tipo, categoria_id))
                        tipos_map[nome_tipo.lower()] = tipo_id
                    except ValueError:
                        continue

        conn.executemany(
            "INSERT OR REPLACE INTO tipos_itens (id, nome_tipo, super_tipo, categoria_id) VALUES (?, ?, ?, ?)",
            rows,
        )
        logger.info(f"Ingestão de Tipos concluída: {len(rows)} tipos cadastrados.")
        return tipos_map

    def ingest_items(self, conn: sqlite3.Connection, tipos_map: Dict[str, int]):
        """Importa os ~21.776 itens dos arquivos 01_Itens_Equipamentos_Parte_*.md."""
        files = sorted(glob.glob(str(self.markdown_dir / "01_Itens_Equipamentos_Parte_*.md")))
        rows: List[Tuple[int, str, int, int | None, str, int, int, str]] = []

        for fp in files:
            with open(fp, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line.startswith("|") or "Nome do Item" in line or "---" in line:
                        continue
                    parts = [p.strip() for p in line.split("|")[1:-1]]
                    if len(parts) >= 6:
                        try:
                            item_id = int(parts[0])
                            nome = parts[1]
                            nivel = int(parts[2]) if parts[2].isdigit() else 1
                            tipo_nome = parts[3]
                            tipo_id = tipos_map.get(tipo_nome.lower())
                            peso_pods = int(parts[4]) if parts[4].isdigit() else 0
                            preco_base = int(parts[5]) if parts[5].isdigit() else 0
                            descricao = parts[6] if len(parts) >= 7 else ""
                            rows.append((item_id, nome, nivel, tipo_id, tipo_nome, peso_pods, preco_base, descricao))
                        except (ValueError, IndexError):
                            continue

        conn.executemany(
            """INSERT OR REPLACE INTO items 
               (id, nome, nivel, tipo_id, tipo_nome, peso_pods, preco_base, descricao)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            rows,
        )
        logger.info(f"Ingestão de Itens concluída: {len(rows)} itens cadastrados.")

    def ingest_receitas(self, conn: sqlite3.Connection):
        """Importa as 4.858 receitas e seus ingredientes de 01_Receitas_Craft.md."""
        file_path = self.markdown_dir / "01_Receitas_Craft.md"
        if not file_path.exists():
            logger.warning(f"Arquivo não encontrado: {file_path}")
            return

        receitas_rows: List[Tuple[int, str, int, int]] = []
        ingredientes_rows: List[Tuple[int, int, int]] = []

        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line.startswith("|") or "ID Item Produzido" in line or "---" in line:
                    continue
                parts = [p.strip() for p in line.split("|")[1:-1]]
                if len(parts) >= 5:
                    try:
                        item_id = int(parts[0])
                        nome_item = parts[1]
                        nivel = int(parts[2]) if parts[2].isdigit() else 1
                        qtd_ingredientes = int(parts[3]) if parts[3].isdigit() else 0
                        raw_ing = parts[4]

                        # Extrai padrões: ID (xQuantidade)
                        matches = re.findall(r"(\d+)\s*\(x(\d+)\)", raw_ing)
                        receitas_rows.append((item_id, nome_item, nivel, qtd_ingredientes))

                        for ing_id_str, qtd_str in matches:
                            ingredientes_rows.append((item_id, int(ing_id_str), int(qtd_str)))
                    except (ValueError, IndexError):
                        continue

        conn.executemany(
            "INSERT OR REPLACE INTO receitas (item_id, nome_item, nivel, qtd_ingredientes) VALUES (?, ?, ?, ?)",
            receitas_rows,
        )
        conn.executemany(
            "INSERT OR REPLACE INTO receita_ingredientes (item_id, ingrediente_id, quantidade) VALUES (?, ?, ?)",
            ingredientes_rows,
        )
        logger.info(f"Ingestão de Receitas concluída: {len(receitas_rows)} receitas e {len(ingredientes_rows)} insumos.")

    def run_full_ingestion(self) -> bool:
        """Executa a ingestão completa com commit único."""
        logger.info(f"Iniciando ingestão no banco: {self.db_path}")
        conn = self.init_database()
        try:
            with conn:
                tipos_map = self.ingest_tipos(conn)
                self.ingest_items(conn, tipos_map)
                self.ingest_receitas(conn)
            logger.info("Ingestão completa finalizada com sucesso!")
            return True
        except Exception as e:
            logger.error(f"Erro na ingestão: {e}", exc_info=True)
            return False
        finally:
            conn.close()


if __name__ == "__main__":
    ingestor = DatabaseIngestor()
    ingestor.run_full_ingestion()
