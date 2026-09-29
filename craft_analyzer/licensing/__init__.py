"""
craft_analyzer/licensing
Módulo de autenticação, licenciamento, extração de HWID e controle de assinaturas.
"""

from craft_analyzer.licensing.models import LicenseStatus, LicenseInfo
from craft_analyzer.licensing.hwid import get_machine_hwid

__all__ = ["LicenseStatus", "LicenseInfo", "get_machine_hwid"]
