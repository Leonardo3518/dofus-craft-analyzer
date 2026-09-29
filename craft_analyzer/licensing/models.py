"""
craft_analyzer/licensing/models.py
Modelos de dados para o sistema de licenciamento e controle de assinaturas.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Optional


class LicenseStatus(str, Enum):
    ACTIVE = "ACTIVE"
    EXPIRING_SOON = "EXPIRING_SOON"
    EXPIRED = "EXPIRED"
    REVOKED = "REVOKED"
    HWID_MISMATCH = "HWID_MISMATCH"
    INVALID_KEY = "INVALID_KEY"
    NOT_ACTIVATED = "NOT_ACTIVATED"
    NETWORK_ERROR = "NETWORK_ERROR"


@dataclass
class LicenseInfo:
    key: str = ""
    hwid: str = ""
    status: LicenseStatus = LicenseStatus.NOT_ACTIVATED
    client_name: str = ""
    days_remaining: int = 0
    expires_at: Optional[str] = None
    activated_at: Optional[str] = None
    message: str = "Nenhuma licença ativada."
    is_offline_cached: bool = False

    @property
    def is_valid(self) -> bool:
        return self.status in (LicenseStatus.ACTIVE, LicenseStatus.EXPIRING_SOON)

    @property
    def time_remaining_formatted(self) -> str:
        """
        Retorna o tempo restante formatado no padrão DD/HH/MM (ex: '29d 23h 45m').
        """
        if not self.expires_at:
            if self.days_remaining > 0:
                return f"{self.days_remaining:02d}d 00h 00m"
            return "00d 00h 00m"

        try:
            exp_str = self.expires_at.replace("Z", "+00:00")
            exp_dt = datetime.fromisoformat(exp_str)
            now_dt = datetime.now(timezone.utc)
            diff_seconds = int((exp_dt - now_dt).total_seconds())

            if diff_seconds <= 0:
                return "00d 00h 00m"

            days = diff_seconds // 86400
            rem = diff_seconds % 86400
            hours = rem // 3600
            rem %= 3600
            minutes = rem // 60
            return f"{days:02d}d {hours:02d}h {minutes:02d}m"
        except Exception:
            return f"{self.days_remaining:02d}d 00h 00m"

