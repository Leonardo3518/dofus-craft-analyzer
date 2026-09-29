"""
craft_analyzer/database/repository.py
Camada de acesso a dados (Repository) para consultas rápidas ao SQLite com suporte a servidores.
"""

from pathlib import Path
import sqlite3
from typing import Any, Dict, List, Optional, Tuple

from craft_analyzer.config import DB_PATH, DEFAULT_ACTIVE_SERVER


class CraftRepository:
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = Path(db_path)
        self._ensure_indexes()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        conn.execute("PRAGMA cache_size = -64000;")
        conn.execute("PRAGMA temp_store = MEMORY;")
        return conn

    def _ensure_indexes(self):
        try:
            with self._get_connection() as conn:
                conn.execute(
                    "CREATE INDEX IF NOT EXISTS idx_hdv_servidor_item ON hdv_precos (servidor, item_id, lote_1);"
                )
        except Exception:
            pass

    def get_item_by_id(self, item_id: int) -> Optional[Dict[str, Any]]:
        """Recupera um item completo com detalhes de tipo e categoria pelo ID."""
        query = """
            SELECT i.id, i.nome, i.nivel, i.tipo_id, i.tipo_nome, i.peso_pods, 
                   i.preco_base, i.descricao, t.super_tipo, t.categoria_id,
                   CASE WHEN r.item_id IS NOT NULL THEN 1 ELSE 0 END AS has_recipe
            FROM items i
            LEFT JOIN tipos_itens t ON i.tipo_id = t.id
            LEFT JOIN receitas r ON i.id = r.item_id
            WHERE i.id = ?
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (item_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def search_items(self, query_str: str, only_craftable: bool = False, limit: int = 50) -> List[Dict[str, Any]]:
        """Pesquisa itens por ID ou Nome (case-insensitive)."""
        query_str = query_str.strip()
        if not query_str:
            return []

        with self._get_connection() as conn:
            cursor = conn.cursor()

            if query_str.isdigit():
                item_id = int(query_str)
                sql = """
                    SELECT i.id, i.nome, i.nivel, i.tipo_nome, t.super_tipo,
                           CASE WHEN r.item_id IS NOT NULL THEN 1 ELSE 0 END AS has_recipe
                    FROM items i
                    LEFT JOIN tipos_itens t ON i.tipo_id = t.id
                    LEFT JOIN receitas r ON i.id = r.item_id
                    WHERE i.id = ?
                """
                cursor.execute(sql, (item_id,))
                exact = cursor.fetchone()
                if exact:
                    if not only_craftable or exact["has_recipe"]:
                        return [dict(exact)]

            filter_craft = "AND r.item_id IS NOT NULL" if only_craftable else ""
            sql = f"""
                SELECT i.id, i.nome, i.nivel, i.tipo_nome, t.super_tipo,
                       CASE WHEN r.item_id IS NOT NULL THEN 1 ELSE 0 END AS has_recipe
                FROM items i
                LEFT JOIN tipos_itens t ON i.tipo_id = t.id
                LEFT JOIN receitas r ON i.id = r.item_id
                WHERE (i.nome LIKE ? OR CAST(i.id AS TEXT) LIKE ?)
                {filter_craft}
                ORDER BY 
                    CASE WHEN LOWER(i.nome) = LOWER(?) THEN 0
                         WHEN LOWER(i.nome) LIKE LOWER(?) THEN 1
                         ELSE 2 END,
                    i.nivel DESC, i.nome ASC
                LIMIT ?
            """
            pattern = f"%{query_str}%"
            starts_pattern = f"{query_str}%"
            cursor.execute(sql, (pattern, pattern, query_str, starts_pattern, limit))
            return [dict(row) for row in cursor.fetchall()]

    def get_recipe(self, item_id: int, servidor: str = DEFAULT_ACTIVE_SERVER) -> Optional[Dict[str, Any]]:
        """
        Retorna os dados da receita e a lista de ingredientes estruturada com cotações
        específicas do servidor selecionado.
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT item_id, nome_item, nivel, qtd_ingredientes FROM receitas WHERE item_id = ?", (item_id,))
            recipe_header = cursor.fetchone()
            if not recipe_header:
                return None

            result = dict(recipe_header)

            ingredients_sql = """
                SELECT ri.ingrediente_id, ri.quantidade, 
                       i.nome AS nome_ingrediente, i.nivel AS nivel_ingrediente,
                       i.tipo_id, i.tipo_nome, t.super_tipo, t.categoria_id,
                       h.lote_1, h.lote_10, h.lote_100, h.lote_1000,
                       CASE WHEN sub_r.item_id IS NOT NULL THEN 1 ELSE 0 END AS is_craftable
                FROM receita_ingredientes ri
                JOIN items i ON ri.ingrediente_id = i.id
                LEFT JOIN tipos_itens t ON i.tipo_id = t.id
                LEFT JOIN hdv_precos h ON ri.ingrediente_id = h.item_id AND h.servidor = ?
                LEFT JOIN receitas sub_r ON ri.ingrediente_id = sub_r.item_id
                WHERE ri.item_id = ?
                ORDER BY ri.quantidade DESC, i.nome ASC
            """
            cursor.execute(ingredients_sql, (servidor, item_id))
            result["ingredientes"] = [dict(row) for row in cursor.fetchall()]
            return result

    def has_recipe(self, item_id: int) -> bool:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM receitas WHERE item_id = ? LIMIT 1", (item_id,))
            return cursor.fetchone() is not None

    def save_hdv_prices_batch(self, rows: List[Tuple], servidor: str = DEFAULT_ACTIVE_SERVER):
        """
        Salva ou atualiza cotações do HDV em lote para um servidor específico.
        rows: [(item_id, nome_hdv, lote_1, lote_10, lote_100, lote_1000), ...]
        """
        query = """
            INSERT OR REPLACE INTO hdv_precos 
            (item_id, servidor, nome_hdv, lote_1, lote_10, lote_100, lote_1000, data_atualizacao)
            VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """
        formatted_rows = [
            (r[0], servidor, r[1], r[2], r[3], r[4], r[5])
            for r in rows
        ]
        with self._get_connection() as conn:
            conn.executemany(query, formatted_rows)

    def get_hdv_price(self, item_id: int, servidor: str = DEFAULT_ACTIVE_SERVER) -> Optional[Dict[str, Any]]:
        """Retorna cotações de HDV do item para o servidor indicado."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM hdv_precos WHERE item_id = ? AND servidor = ?", (item_id, servidor))
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_items_hdv_prices(self, item_ids: List[int], servidor: str = DEFAULT_ACTIVE_SERVER) -> Dict[int, float]:
        """Retorna {item_id: lote_1} para uma lista de item_ids no servidor."""
        if not item_ids:
            return {}
        placeholders = ",".join("?" for _ in item_ids)
        query = f"SELECT item_id, lote_1 FROM hdv_precos WHERE servidor = ? AND item_id IN ({placeholders})"
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, [servidor] + list(item_ids))
            return {row["item_id"]: (row["lote_1"] or 0.0) for row in cursor.fetchall()}

    def count_summary(self, servidor: str = DEFAULT_ACTIVE_SERVER) -> Dict[str, int]:
        """Retorna contadores gerais das tabelas."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM tipos_itens")
            n_tipos = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM items")
            n_items = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM receitas")
            n_receitas = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM hdv_precos WHERE servidor = ?", (servidor,))
            n_hdv = cursor.fetchone()[0]
            return {
                "tipos": n_tipos,
                "items": n_items,
                "receitas": n_receitas,
                "hdv_precos": n_hdv
            }
