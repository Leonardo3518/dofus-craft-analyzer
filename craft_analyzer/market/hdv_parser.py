"""
craft_analyzer/market/hdv_parser.py
Leitor e normalizador de arquivos de HDV (CSV e Excel).
Suporta múltiplos encodings, delimitadores e associa cotações ao servidor ativo.
"""

from pathlib import Path
import csv
import logging
from typing import Dict, List, Optional, Tuple

from craft_analyzer.config import DEFAULT_HDV_CSV, DEFAULT_ACTIVE_SERVER
from craft_analyzer.database.repository import CraftRepository

logger = logging.getLogger(__name__)


class HDVParser:
    SUPPORTED_ENCODINGS = ["cp1252", "utf-8-sig", "utf-8", "latin1"]

    def __init__(self, repository: Optional[CraftRepository] = None):
        self.repository = repository or CraftRepository()

    def parse_content(self, raw_text: str) -> Tuple[List[Dict[str, any]], Dict[str, int]]:
        """Processa o conteúdo textual de um CSV do HDV (local ou baixado via web)."""
        records: List[Dict[str, any]] = []
        stats = {
            "total_linhas": 0,
            "itens_com_estoque": 0,
            "itens_zerados": 0,
            "erros_parse": 0
        }

        lines = raw_text.splitlines()
        # Detecta delimitador (, ou ;)
        delimiter = ";"
        for line in lines[:5]:
            if line.strip().startswith("sep="):
                continue
            if ";" in line:
                delimiter = ";"
                break
            elif "," in line:
                delimiter = ","
                break

        reader = csv.reader(lines, delimiter=delimiter)
        header = None

        for row in reader:
            if not row:
                continue
            if len(row) == 1 and row[0].startswith("sep="):
                continue
            if header is None:
                header = [col.strip().upper() for col in row]
                continue

            stats["total_linhas"] += 1
            try:
                if len(row) < 2:
                    continue

                item_id = int(row[0].strip())
                nome = row[1].strip()

                def parse_val(idx: int) -> int:
                    if idx < len(row):
                        raw = row[idx].strip().replace(" ", "").replace(".", "")
                        return int(raw) if raw.isdigit() else 0
                    return 0

                lote_1 = parse_val(2)
                lote_10 = parse_val(3)
                lote_100 = parse_val(4)
                lote_1000 = parse_val(5)

                has_stock = any(x > 0 for x in (lote_1, lote_10, lote_100, lote_1000))
                if has_stock:
                    stats["itens_com_estoque"] += 1
                else:
                    stats["itens_zerados"] += 1

                records.append({
                    "item_id": item_id,
                    "nome_hdv": nome,
                    "lote_1": lote_1,
                    "lote_10": lote_10,
                    "lote_100": lote_100,
                    "lote_1000": lote_1000,
                    "tem_estoque": has_stock
                })
            except Exception as e:
                stats["erros_parse"] += 1
                logger.debug(f"Erro ao processar linha {row}: {e}")

        return records, stats

    def parse_file(self, file_path: Path | str = DEFAULT_HDV_CSV) -> Tuple[List[Dict[str, any]], Dict[str, int]]:
        """Lê o arquivo local CSV de cotações do HDV com detecção de encoding."""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Arquivo CSV de HDV não encontrado: {path}")

        content = None
        for enc in self.SUPPORTED_ENCODINGS:
            try:
                with open(path, "r", encoding=enc) as f:
                    content = f.read()
                    break
            except (UnicodeDecodeError, LookupError):
                continue

        if content is None:
            raise ValueError(f"Não foi possível decodificar o arquivo {path}.")

        return self.parse_content(content)

    def import_and_save(
        self,
        file_path: Path | str = DEFAULT_HDV_CSV,
        servidor: str = DEFAULT_ACTIVE_SERVER
    ) -> Dict[str, int]:
        """Lê o arquivo CSV e salva as cotações no banco associadas ao servidor indicado."""
        records, stats = self.parse_file(file_path)
        rows_to_insert = [
            (r["item_id"], r["nome_hdv"], r["lote_1"], r["lote_10"], r["lote_100"], r["lote_1000"])
            for r in records
        ]
        self.repository.save_hdv_prices_batch(rows_to_insert, servidor=servidor)
        return stats
