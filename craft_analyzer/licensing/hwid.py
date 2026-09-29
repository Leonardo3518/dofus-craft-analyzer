"""
craft_analyzer/licensing/hwid.py
Extração determinística de Identificador de Hardware (HWID) em ambientes Windows.
Combina MachineGuid do registro, UUID da placa-mãe e ID do processador com hash criptográfico SHA-256.
"""

import hashlib
import os
import platform
import subprocess
import sys
from typing import Optional

HWID_SALT = "DofusCraftAnalyzer-HWID-Security-v1-Salt-2026"


def _get_windows_machine_guid() -> Optional[str]:
    """Obtém o MachineGuid único da instalação do Windows através do registro."""
    if sys.platform != "win32":
        return None
    try:
        import winreg
        key_path = r"SOFTWARE\Microsoft\Cryptography"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
            val, _ = winreg.QueryValueEx(key, "MachineGuid")
            if val and isinstance(val, str) and len(val.strip()) > 8:
                return val.strip()
    except Exception:
        pass

    try:
        import winreg
        key_path = r"SOFTWARE\Microsoft\Cryptography"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path, 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, "MachineGuid")
            if val and isinstance(val, str) and len(val.strip()) > 8:
                return val.strip()
    except Exception:
        pass

    return None


def _get_hardware_uuid_wmi() -> Optional[str]:
    """Obtém o UUID do hardware via PowerShell / WMI."""
    if sys.platform != "win32":
        return None
    try:
        cmd = [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            "(Get-CimInstance Win32_ComputerSystemProduct).UUID"
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=3, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        uuid_str = res.stdout.strip()
        if uuid_str and len(uuid_str) > 10 and "FFFFFFFF" not in uuid_str.upper():
            return uuid_str
    except Exception:
        pass

    try:
        cmd = ["wmic", "csproduct", "get", "uuid"]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=3, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        lines = [line.strip() for line in res.stdout.splitlines() if line.strip() and "UUID" not in line.upper()]
        if lines and len(lines[0]) > 10:
            return lines[0]
    except Exception:
        pass

    return None


def _get_processor_identifier() -> str:
    """Obtém identificador da CPU e arquitetura."""
    try:
        cpu = platform.processor() or os.environ.get("PROCESSOR_IDENTIFIER", "")
        return cpu.strip()
    except Exception:
        return "UNKNOWN_CPU"


def get_machine_hwid() -> str:
    """
    Gera um identificador de hardware (HWID) único e determinístico para a máquina.
    Formato: DCA-XXXX-XXXX-XXXX-XXXX
    """
    guid = _get_windows_machine_guid() or "NO_GUID"
    hw_uuid = _get_hardware_uuid_wmi() or "NO_UUID"
    cpu = _get_processor_identifier()
    node = platform.node() or "NODE"

    raw_signature = f"{HWID_SALT}::{guid}::{hw_uuid}::{cpu}::{node}"
    digest = hashlib.sha256(raw_signature.encode("utf-8")).hexdigest().upper()

    # Formatar em 4 blocos de 4 caracteres
    chunk1 = digest[0:4]
    chunk2 = digest[4:8]
    chunk3 = digest[8:12]
    chunk4 = digest[12:16]

    return f"DCA-{chunk1}-{chunk2}-{chunk3}-{chunk4}"


if __name__ == "__main__":
    hwid = get_machine_hwid()
    print(f"Hardware ID Identificado: {hwid}")
