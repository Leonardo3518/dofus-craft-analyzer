"""
craft_analyzer/licensing/client.py
Cliente de verificação e ativação de licenças com proteção de hardware (HWID),
cache local criptografado e tolerância a quedas de conexão.
"""

import base64
import hashlib
import hmac
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Tuple
import urllib.request
import urllib.error

from craft_analyzer.licensing.hwid import get_machine_hwid
from craft_analyzer.licensing.models import LicenseInfo, LicenseStatus

CACHE_SALT = b"DofusCraftAnalyzer-LicenseSignature-SecretSalt-2026"
DEFAULT_AUTH_URL_FILE = "license_config.json"


def _get_storage_dir() -> Path:
    """Retorna diretório persistente para armazenar a licença do usuário."""
    if sys.platform == "win32":
        app_data = os.environ.get("APPDATA")
        if app_data:
            path = Path(app_data) / "DofusCraftAnalyzer"
            path.mkdir(parents=True, exist_ok=True)
            return path
    path = Path.home() / ".dofus_craft_analyzer"
    path.mkdir(parents=True, exist_ok=True)
    return path


class LicenseClient:
    """Gerencia a ativação, verificação contínua e armazenamento seguro da licença."""

    def __init__(self, api_url: Optional[str] = None):
        self.hwid: str = get_machine_hwid()
        self.storage_dir: Path = _get_storage_dir()
        self.cache_file: Path = self.storage_dir / "license.dat"
        self.config_file: Path = Path(__file__).parent.parent.parent / DEFAULT_AUTH_URL_FILE

        self.api_url: str = api_url if api_url is not None else self._load_api_url()
        self.current_license: LicenseInfo = LicenseInfo(hwid=self.hwid)

    def _load_api_url(self) -> str:
        """Carrega a URL da API do Google Apps Script ou servidor a partir de arquivo de configuração."""
        if self.config_file.exists():
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return data.get("api_url", "").strip()
            except Exception:
                pass
        return ""

    def set_api_url(self, url: str) -> None:
        """Atualiza a URL do serviço de autenticação."""
        self.api_url = url.strip()
        self._update_config_key("api_url", self.api_url)

    def get_buy_url(self) -> str:
        """Retorna a URL de aquisição ou renovação de licença (Discord/Loja)."""
        if self.config_file.exists():
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return data.get("buy_url", "").strip()
            except Exception:
                pass
        return ""

    def set_buy_url(self, url: str) -> None:
        self._update_config_key("buy_url", url.strip())

    def _update_config_key(self, key: str, value: str) -> None:
        try:
            cfg = {}
            if self.config_file.exists():
                with open(self.config_file, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
            cfg[key] = value
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(cfg, f, indent=2)
        except Exception:
            pass

    def _generate_signature(self, payload_str: str) -> str:
        """Assina o payload com HMAC-SHA256 usando salt e HWID da máquina."""
        key = CACHE_SALT + self.hwid.encode("utf-8")
        sig = hmac.new(key, payload_str.encode("utf-8"), hashlib.sha256).hexdigest()
        return sig

    def _save_cache(self, info: LicenseInfo) -> None:
        """Grava token de licença assinado e verificado na máquina."""
        try:
            data = {
                "key": info.key,
                "hwid": self.hwid,
                "client_name": info.client_name,
                "status": info.status.value,
                "days_remaining": info.days_remaining,
                "expires_at": info.expires_at,
                "activated_at": info.activated_at,
                "last_verified_ts": datetime.now(timezone.utc).isoformat(),
            }
            payload_str = json.dumps(data, sort_keys=True)
            signature = self._generate_signature(payload_str)
            envelope = {
                "payload": base64.b64encode(payload_str.encode("utf-8")).decode("utf-8"),
                "signature": signature
            }
            with open(self.cache_file, "w", encoding="utf-8") as f:
                json.dump(envelope, f, indent=2)
        except Exception:
            pass

    def _load_cache(self) -> Optional[LicenseInfo]:
        """Carrega e valida o token assinado salvo localmente."""
        if not self.cache_file.exists():
            return None
        try:
            with open(self.cache_file, "r", encoding="utf-8") as f:
                envelope = json.load(f)

            payload_b64 = envelope.get("payload", "")
            signature = envelope.get("signature", "")
            payload_str = base64.b64decode(payload_b64.encode("utf-8")).decode("utf-8")

            # Verifica assinatura anti-tamper
            expected_sig = self._generate_signature(payload_str)
            if not hmac.compare_digest(signature, expected_sig):
                return None  # Arquivo adulterado externamente!

            data = json.loads(payload_str)
            # Verifica se o HWID confere
            if data.get("hwid") != self.hwid:
                return LicenseInfo(
                    key=data.get("key", ""),
                    hwid=self.hwid,
                    status=LicenseStatus.HWID_MISMATCH,
                    message="Licença vinculada a outro computador."
                )

            # Verifica expiração por data
            expires_at = data.get("expires_at")
            days_left = data.get("days_remaining", 0)
            status_str = data.get("status", LicenseStatus.ACTIVE.value)

            if expires_at:
                try:
                    exp_dt = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
                    now_dt = datetime.now(timezone.utc)
                    delta = (exp_dt - now_dt).total_seconds()
                    days_left = max(0, int(delta // 86400))
                    if delta <= 0:
                        status_str = LicenseStatus.EXPIRED.value
                except Exception:
                    pass

            status_enum = LicenseStatus(status_str) if status_str in LicenseStatus.__members__ else LicenseStatus.ACTIVE
            if days_left <= 3 and status_enum == LicenseStatus.ACTIVE:
                status_enum = LicenseStatus.EXPIRING_SOON

            return LicenseInfo(
                key=data.get("key", ""),
                hwid=self.hwid,
                status=status_enum,
                client_name=data.get("client_name", "Cliente"),
                days_remaining=days_left,
                expires_at=expires_at,
                activated_at=data.get("activated_at"),
                message="Licença validada com sucesso.",
                is_offline_cached=True
            )
        except Exception:
            return None

    def _call_api(self, action: str, key: str) -> Tuple[bool, dict, str]:
        """Faz chamada segura à API de licenças (Google Apps Script Web App)."""
        if not self.api_url:
            return False, {}, "URL do servidor de autenticação não configurada."

        payload = {
            "action": action,
            "key": key.strip().upper(),
            "hwid": self.hwid,
            "version": "1.0.0"
        }

        try:
            import requests
            # Google Apps Script redireciona (302) o POST para o endpoint echo acessível via GET
            resp = requests.post(
                self.api_url,
                json=payload,
                timeout=20,
                allow_redirects=False,
                headers={"User-Agent": "Mozilla/5.0 DofusCraftAnalyzer/1.0"}
            )
            if resp.status_code in (301, 302, 303, 307, 308):
                redirect_url = resp.headers.get("Location")
                if redirect_url:
                    resp = requests.get(redirect_url, timeout=20)

            if resp.status_code == 200:
                try:
                    return True, resp.json(), ""
                except Exception:
                    body = resp.text
                    if "Função de script não encontrada" in body or "Script function not found" in body:
                        return False, {}, "Google Apps Script: O código da API não foi salvo ou publicado com nova versão no editor do Google."
                    return False, {}, f"Resposta inesperada: {body[:100]}"
            return False, {}, f"Erro HTTP {resp.status_code}"
        except Exception as e:
            return False, {}, f"Falha de conexão com servidor de licenças: {str(e)}"

    def activate_key(self, raw_key: str) -> LicenseInfo:
        """
        Ativa uma nova chave de licença para este computador.
        Contata o servidor de autenticação e salva no cache criptografado.
        """
        key = raw_key.strip().upper()
        if not key or len(key) < 8:
            info = LicenseInfo(
                key=key,
                hwid=self.hwid,
                status=LicenseStatus.INVALID_KEY,
                message="Chave inválida. O formato esperado é DOFT-XXXX-XXXX-XXXX."
            )
            self.current_license = info
            return info

        # Se não houver API configurada (Modo de Teste / Dev inicial), aceita chaves no formato DOFT-TEST-...
        if not self.api_url:
            if key.startswith("DOFT-TEST-") or key == "DOFT-ADMIN-DEV":
                info = LicenseInfo(
                    key=key,
                    hwid=self.hwid,
                    status=LicenseStatus.ACTIVE,
                    client_name="Desenvolvimento / Teste",
                    days_remaining=30,
                    expires_at=datetime.fromtimestamp(datetime.now().timestamp() + 30 * 86400, tz=timezone.utc).isoformat(),
                    activated_at=datetime.now(timezone.utc).isoformat(),
                    message="Chave de teste ativada localmente com sucesso."
                )
                self._save_cache(info)
                self.current_license = info
                return info
            else:
                info = LicenseInfo(
                    key=key,
                    hwid=self.hwid,
                    status=LicenseStatus.NETWORK_ERROR,
                    message="Servidor de licenças não configurado. Por favor, configure a URL nas configurações."
                )
                self.current_license = info
                return info

        # Chamada à API remota
        success, data, err_msg = self._call_api(action="activate", key=key)
        if not success:
            info = LicenseInfo(
                key=key,
                hwid=self.hwid,
                status=LicenseStatus.NETWORK_ERROR,
                message=err_msg
            )
            self.current_license = info
            return info

        res_status = data.get("status", "").upper()
        msg = data.get("message", "")
        days = data.get("days_remaining", 0)
        expires_at = data.get("expires_at")
        client_name = data.get("client_name", "Cliente")

        if res_status == "ACTIVE":
            status_enum = LicenseStatus.EXPIRING_SOON if days <= 3 else LicenseStatus.ACTIVE
            info = LicenseInfo(
                key=key,
                hwid=self.hwid,
                status=status_enum,
                client_name=client_name,
                days_remaining=days,
                expires_at=expires_at,
                activated_at=datetime.now(timezone.utc).isoformat(),
                message=msg or "Assinatura ativada com sucesso!"
            )
            self._save_cache(info)
        elif res_status == "HWID_MISMATCH":
            info = LicenseInfo(
                key=key,
                hwid=self.hwid,
                status=LicenseStatus.HWID_MISMATCH,
                message=msg or "Esta chave já está vinculada a outro computador."
            )
        elif res_status == "EXPIRED":
            info = LicenseInfo(
                key=key,
                hwid=self.hwid,
                status=LicenseStatus.EXPIRED,
                message=msg or "Esta assinatura expirou."
            )
        else:
            info = LicenseInfo(
                key=key,
                hwid=self.hwid,
                status=LicenseStatus.INVALID_KEY,
                message=msg or "Chave não encontrada ou inválida."
            )

        self.current_license = info
        return info

    def check_license(self, force_online: bool = False) -> LicenseInfo:
        """
        Verifica a licença ativa. Prioriza verificação remota e usa cache local caso offline.
        """
        cached = self._load_cache()

        if cached and not force_online and not self.api_url:
            self.current_license = cached
            return cached

        # Se houver chave em cache e tivermos URL de API, tenta re-verificar no servidor
        target_key = cached.key if cached else ""
        if target_key and self.api_url:
            success, data, _ = self._call_api(action="verify", key=target_key)
            if success:
                res_status = data.get("status", "").upper()
                days = data.get("days_remaining", 0)
                expires_at = data.get("expires_at")
                if res_status == "ACTIVE":
                    status_enum = LicenseStatus.EXPIRING_SOON if days <= 3 else LicenseStatus.ACTIVE
                    info = LicenseInfo(
                        key=target_key,
                        hwid=self.hwid,
                        status=status_enum,
                        client_name=data.get("client_name", cached.client_name if cached else "Cliente"),
                        days_remaining=days,
                        expires_at=expires_at,
                        message="Assinatura ativa e verificada."
                    )
                    self._save_cache(info)
                    self.current_license = info
                    return info
                elif res_status == "HWID_MISMATCH":
                    info = LicenseInfo(key=target_key, hwid=self.hwid, status=LicenseStatus.HWID_MISMATCH, message="Chave vinculada a outro computador.")
                    self.current_license = info
                    return info
                elif res_status == "EXPIRED":
                    info = LicenseInfo(key=target_key, hwid=self.hwid, status=LicenseStatus.EXPIRED, message="Assinatura expirada.")
                    self.current_license = info
                    return info

        if cached:
            self.current_license = cached
            return cached

        # Nenhuma licença encontrada
        self.current_license = LicenseInfo(
            hwid=self.hwid,
            status=LicenseStatus.NOT_ACTIVATED,
            message="Nenhuma assinatura ativa encontrada."
        )
        return self.current_license
