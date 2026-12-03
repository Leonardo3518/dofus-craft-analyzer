"""
craft_analyzer/config.py
Configurações centrais, caminhos de dados, servidores suportados e constantes.
"""

import sys
from pathlib import Path

# Raiz do projeto (compatível com PyInstaller e modo standalone)
if getattr(sys, "frozen", False):
    ROOT_DIR = Path(sys.executable).resolve().parent
    BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", ROOT_DIR))
else:
    ROOT_DIR = Path(__file__).resolve().parent.parent
    BUNDLE_DIR = ROOT_DIR

# Diretórios de Dados
DATA_DIR = ROOT_DIR / "base dados"
if not DATA_DIR.exists() and (BUNDLE_DIR / "base dados").exists():
    DATA_DIR = BUNDLE_DIR / "base dados"

MARKDOWN_DIR = DATA_DIR / "export-markdown-notebooklm"
DOFUS_RAW_DIR = DATA_DIR / "Dofus-20260923T162922Z-1-001" / "Dofus"

# Arquivo de Configuração de Servidores e Planilhas Online
SERVERS_CONFIG_FILE = ROOT_DIR / "servers_config.json"

# Diretórios de Imagens
DEFAULT_IMAGES_DIRS = [
    DATA_DIR / "dofusdb-export-20260915-210900" / "16-media" / "items",
    ROOT_DIR / "imagens",
    ROOT_DIR / "images",
    DATA_DIR / "imagens",
    DATA_DIR / "images",
    DOFUS_RAW_DIR / "images",
    ROOT_DIR / "assets" / "images",
]

# Banco de dados SQLite padrão
DB_PATH = ROOT_DIR / "crafting_database.db"
bundled_db = BUNDLE_DIR / "crafting_database.db"

if bundled_db.exists() and BUNDLE_DIR != ROOT_DIR:
    if not DB_PATH.exists():
        try:
            import shutil
            shutil.copy2(bundled_db, DB_PATH)
        except Exception:
            DB_PATH = bundled_db
    else:
        try:
            import sqlite3
            with sqlite3.connect(DB_PATH) as _conn:
                _has_icons = _conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='item_icons'").fetchone()
            if not _has_icons:
                import shutil
                shutil.copy2(bundled_db, DB_PATH)
            else:
                with sqlite3.connect(DB_PATH) as _conn:
                    _local_srvs = {
                        r[0] for r in _conn.execute("SELECT DISTINCT servidor FROM hdv_precos").fetchall()
                    }
                    _conn.execute("ATTACH DATABASE ? AS bundled", (str(bundled_db),))
                    _bundled_srvs = {
                        r[0] for r in _conn.execute("SELECT DISTINCT servidor FROM bundled.hdv_precos").fetchall()
                    }
                    _missing_srvs = _bundled_srvs - _local_srvs
                    if _missing_srvs:
                        for _srv in _missing_srvs:
                            _conn.execute(
                                """
                                INSERT OR IGNORE INTO hdv_precos
                                (item_id, servidor, nome_hdv, lote_1, lote_10, lote_100, lote_1000, data_atualizacao)
                                SELECT item_id, servidor, nome_hdv, lote_1, lote_10, lote_100, lote_1000, data_atualizacao
                                FROM bundled.hdv_precos
                                WHERE servidor = ?
                                """,
                                (_srv,),
                            )
                        _conn.commit()
                    _conn.execute("DETACH DATABASE bundled")
        except Exception:
            pass

# Arquivo HDV padrão inicial (backup offline)
DEFAULT_HDV_CSV = DOFUS_RAW_DIR / "hdv_recursos_geral.csv"

# Servidores Oficiais do Dofus Suportados
DEFAULT_SERVERS = {
    "Draconiros": {
        "name": "Draconiros (Monoconta)",
        "online_url": "",  # URL do Google Sheets / Excel online
        "description": "Servidor Internacional Monoconta"
    },
    "Tal Kasha": {
        "name": "Tal Kasha (Multiconta)",
        "online_url": "",
        "description": "Servidor Internacional Multiconta"
    },
    "Imagiro": {
        "name": "Imagiro (Multiconta)",
        "online_url": "",
        "description": "Servidor Francófono Multiconta"
    },
    "Orukam": {
        "name": "Orukam (Multiconta)",
        "online_url": "",
        "description": "Servidor Francófono Multiconta"
    },
    "Tylezia": {
        "name": "Tylezia (Multiconta)",
        "online_url": "",
        "description": "Servidor Francófono Multiconta"
    },
    "Hell Mina": {
        "name": "Hell Mina (Multiconta)",
        "online_url": "",
        "description": "Servidor Francófono Multiconta"
    },
    "Ombre": {
        "name": "Ombre (Épico)",
        "online_url": "",
        "description": "Servidor Épico (Morte Definitiva em Monstros)"
    }
}

DEFAULT_ACTIVE_SERVER = "Draconiros"

# Escala de lotes oficiais do mercado Dofus
LOT_SIZES = [1, 10, 100, 1000]

# Mapeamento semântico de categorias de recursos
RESOURCE_SUPER_CATEGORY_ID = 2  # Super Tipo Recurso
EQUIPMENT_CATEGORY_ID = 0       # Equipamentos e Armas
CONSUMABLE_CATEGORY_ID = 1      # Consumíveis

# Agrupamento analítico para exibição de custos
CATEGORY_GROUPS = {
    "Madeiras": [38],
    "Minérios e Ligas": [39, 40],
    "Drops de Monstros": [15, 47, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 68, 69, 70, 71],
    "Plantas e Cereais": [34, 35, 36, 46],
    "Peixes e Carnes": [41, 49, 134, 135],
    "Pedras e Gemas": [50, 51],
    "Recursos Especiais / Koliseu": [26, 178, 179],
}
