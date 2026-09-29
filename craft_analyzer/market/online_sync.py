"""
craft_analyzer/market/online_sync.py
Serviço de Sincronização Online de Cotações (Google Sheets, Excel Online e URLs públicas).
Baixa os preços do servidor selecionado pela internet e atualiza o banco local automaticamente.
"""

from pathlib import Path
import json
import logging
import re
from typing import Dict, List, Optional, Tuple
import requests

from craft_analyzer.config import SERVERS_CONFIG_FILE, DEFAULT_SERVERS, DEFAULT_ACTIVE_SERVER, DATA_DIR
from craft_analyzer.database.repository import CraftRepository
from craft_analyzer.market.hdv_parser import HDVParser

logger = logging.getLogger(__name__)


class OnlineSyncService:
    def __init__(self, repository: Optional[CraftRepository] = None):
        self.repository = repository or CraftRepository()
        self.hdv_parser = HDVParser(self.repository)
        self.config = self._load_config()

    def _load_config(self) -> Dict:
        """Carrega a configuração dos servidores e links online, criando padrão se não existir."""
        if SERVERS_CONFIG_FILE.exists():
            try:
                with open(SERVERS_CONFIG_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Erro ao ler {SERVERS_CONFIG_FILE}: {e}")

        default_cfg = {
            "active_server": DEFAULT_ACTIVE_SERVER,
            "servers": DEFAULT_SERVERS
        }
        self._save_config(default_cfg)
        return default_cfg

    def _save_config(self, cfg: Optional[Dict] = None):
        data = cfg or self.config
        try:
            with open(SERVERS_CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Erro ao salvar {SERVERS_CONFIG_FILE}: {e}")

    def get_servers_list(self) -> List[str]:
        return list(self.config.get("servers", {}).keys())

    def get_active_server(self) -> str:
        return self.config.get("active_server", DEFAULT_ACTIVE_SERVER)

    def set_active_server(self, server_name: str):
        if server_name in self.get_servers_list():
            self.config["active_server"] = server_name
            self._save_config()

    def get_server_url(self, server_name: str) -> str:
        servers = self.config.get("servers", {})
        return servers.get(server_name, {}).get("online_url", "")

    def set_server_url(self, server_name: str, url: str):
        if server_name in self.config.get("servers", {}):
            self.config["servers"][server_name]["online_url"] = url.strip()
            self._save_config()

    @staticmethod
    def normalize_google_sheets_url(url: str) -> str:
        """
        Converte automaticamente links de visualização do Google Sheets
        para o endpoint de exportação direta em CSV.
        Ex: https://docs.google.com/spreadsheets/d/DOC_ID/edit#gid=123
         -> https://docs.google.com/spreadsheets/d/DOC_ID/export?format=csv&gid=123
        """
        url = url.strip()
        if "docs.google.com/spreadsheets" in url:
            doc_match = re.search(r"/d/([a-zA-Z0-9-_]+)", url)
            gid_match = re.search(r"gid=(\d+)", url)
            if doc_match:
                doc_id = doc_match.group(1)
                gid = gid_match.group(1) if gid_match else "0"
                return f"https://docs.google.com/spreadsheets/d/{doc_id}/export?format=csv&gid={gid}"
        return url

    def sync_server_prices(self, server_name: str, custom_url: str = "") -> Tuple[bool, str, Dict]:
        """
        Baixa a planilha de cotações online para o servidor e salva no banco de dados SQLite.
        Salva também um backup em cache local para funcionamento offline.
        """
        url = custom_url.strip() or self.get_server_url(server_name)
        if not url:
            return False, f"Nenhuma URL de planilha online configurada para o servidor '{server_name}'.", {}

        export_url = self.normalize_google_sheets_url(url)
        logger.info(f"Baixando cotações online de: {export_url} para servidor '{server_name}'...")

        try:
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) DofusCraftAnalyzer"}
            response = requests.get(export_url, headers=headers, timeout=15)
            response.raise_for_status()

            # Processa o conteúdo CSV recebido
            content = response.text
            records, stats = self.hdv_parser.parse_content(content)

            if not records:
                return False, "A planilha online foi baixada, mas nenhum registro válido de cotação foi identificado.", stats

            # Salva no banco associando ao servidor
            rows_to_insert = [
                (r["item_id"], r["nome_hdv"], r["lote_1"], r["lote_10"], r["lote_100"], r["lote_1000"])
                for r in records
            ]
            self.repository.save_hdv_prices_batch(rows_to_insert, servidor=server_name)

            # Salva backup em cache local
            cache_file = DATA_DIR / f"precos_cache_{server_name.lower().replace(' ', '_')}.csv"
            try:
                cache_file.parent.mkdir(parents=True, exist_ok=True)
                with open(cache_file, "w", encoding="utf-8") as f:
                    f.write(content)
            except Exception:
                pass

            msg = f"{len(records)} cotações sincronizadas com sucesso para {server_name}!"
            return True, msg, stats

        except requests.exceptions.RequestException as e:
            logger.error(f"Erro ao baixar planilha online: {e}")
            return False, f"Falha de conexão com a planilha online:\n{e}", {}
        except Exception as e:
            logger.error(f"Erro no processamento da planilha: {e}")
            return False, f"Erro ao processar dados da planilha:\n{e}", {}
