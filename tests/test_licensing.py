"""
tests/test_licensing.py
Testes unitários do sistema de licenciamento, HWID e cache anti-tamper.
"""

import json
import shutil
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from craft_analyzer.licensing.hwid import get_machine_hwid
from craft_analyzer.licensing.models import LicenseInfo, LicenseStatus
from craft_analyzer.licensing.client import LicenseClient


class TestLicensingSystem(unittest.TestCase):
    def setUp(self):
        self.test_dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_hwid_generation_consistency_and_format(self):
        hwid1 = get_machine_hwid()
        hwid2 = get_machine_hwid()

        self.assertEqual(hwid1, hwid2)
        self.assertTrue(hwid1.startswith("DCA-"))
        parts = hwid1.split("-")
        self.assertEqual(len(parts), 5)  # DCA, 4x, 4x, 4x, 4x
        for p in parts[1:]:
            self.assertEqual(len(p), 4)

    def test_client_local_activation_and_cache(self):
        client = LicenseClient(api_url="")
        # Usar diretório temporário para não alterar a licença real do usuário
        client.storage_dir = self.test_dir
        client.cache_file = self.test_dir / "license.dat"

        # Ativação de chave de teste/dev
        info = client.activate_key("DOFT-TEST-XPTO-1234")
        self.assertTrue(info.is_valid)
        self.assertEqual(info.status, LicenseStatus.ACTIVE)
        self.assertGreater(info.days_remaining, 0)
        self.assertTrue(client.cache_file.exists())

        # Recarrega do cache em um novo cliente
        client2 = LicenseClient(api_url="")
        client2.storage_dir = self.test_dir
        client2.cache_file = self.test_dir / "license.dat"
        loaded = client2.check_license()

        self.assertTrue(loaded.is_valid)
        self.assertEqual(loaded.key, "DOFT-TEST-XPTO-1234")
        self.assertTrue(loaded.is_offline_cached)

    def test_cache_tamper_resistance(self):
        client = LicenseClient(api_url="")
        client.storage_dir = self.test_dir
        client.cache_file = self.test_dir / "license.dat"

        client.activate_key("DOFT-TEST-SAFE-9999")
        self.assertTrue(client.cache_file.exists())

        # Tenta adulterar o arquivo gravando dados forjados
        with open(client.cache_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Adulterar assinatura
        data["signature"] = "tampered_signature_12345"
        with open(client.cache_file, "w", encoding="utf-8") as f:
            json.dump(data, f)

        # Cliente deve detectar a violação e rejeitar o cache
        client2 = LicenseClient(api_url="")
        client2.storage_dir = self.test_dir
        client2.cache_file = self.test_dir / "license.dat"
        loaded = client2.check_license()

        self.assertFalse(loaded.is_valid)
        self.assertEqual(loaded.status, LicenseStatus.NOT_ACTIVATED)

    def test_invalid_key_format(self):
        client = LicenseClient(api_url="")
        client.storage_dir = self.test_dir
        client.cache_file = self.test_dir / "license.dat"

        info = client.activate_key("123")
        self.assertEqual(info.status, LicenseStatus.INVALID_KEY)
        self.assertFalse(info.is_valid)

    def test_time_remaining_formatted(self):
        from datetime import datetime, timezone, timedelta
        now = datetime.now(timezone.utc)
        # 10 dias, 5 horas e 30 minutos
        exp = now + timedelta(days=10, hours=5, minutes=30, seconds=5)
        info = LicenseInfo(
            key="DOFT-TEST-TIME-1234",
            status=LicenseStatus.ACTIVE,
            expires_at=exp.isoformat()
        )
        formatted = info.time_remaining_formatted
        self.assertTrue(formatted.startswith("10d 05h 30m"))


if __name__ == "__main__":
    unittest.main()
