"""
craft_analyzer/main.py
Ponto de entrada da aplicação Dofus Craft Analyzer.
Inicializa o banco de dados se necessário e inicia a interface gráfica.
"""

import sys
import logging
from pathlib import Path

# Garante que a raiz do projeto esteja no sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("antigravity.dofuscraftanalyzer.app.1.0")
    except Exception:
        pass

from craft_analyzer.config import DB_PATH, DEFAULT_HDV_CSV
from craft_analyzer.database.ingestion import DatabaseIngestor
from craft_analyzer.market.hdv_parser import HDVParser
from craft_analyzer.ui.app import CraftAnalyzerApp

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("main")


def ensure_data_ready():
    """Garante que o banco de dados SQLite e os preços de HDV estejam populados."""
    if not DB_PATH.exists():
        logger.info("Banco de dados SQLite não encontrado. Executando ingestão inicial...")
        ingestor = DatabaseIngestor()
        success = ingestor.run_full_ingestion()
        if not success:
            logger.error("Falha ao inicializar o banco de dados estático.")
            return

    # Se a tabela de preços do HDV estiver vazia, importa o CSV padrão
    from craft_analyzer.database.repository import CraftRepository
    repo = CraftRepository()
    stats = repo.count_summary()
    if stats.get("hdv_precos", 0) == 0 and DEFAULT_HDV_CSV.exists():
        logger.info(f"Importando cotações padrão do HDV a partir de {DEFAULT_HDV_CSV}...")
        parser = HDVParser(repo)
        parser.import_and_save(DEFAULT_HDV_CSV)


def main():
    logger.info("Inicializando Dofus Craft Analyzer...")
    ensure_data_ready()
    app = CraftAnalyzerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
