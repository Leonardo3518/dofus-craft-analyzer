"""
tests/test_updater.py
Testes unitários de parsing e comparação de versões do AutoUpdater.
"""

import unittest
from craft_analyzer.updater.auto_updater import parse_version, is_newer_version


class TestAutoUpdater(unittest.TestCase):
    def test_parse_version(self):
        self.assertEqual(parse_version("1.0.0"), (1, 0, 0))
        self.assertEqual(parse_version("v1.2.3"), (1, 2, 3))
        self.assertEqual(parse_version("v2.10.4-beta"), (2, 10, 4))
        self.assertEqual(parse_version(""), (0,))

    def test_is_newer_version(self):
        self.assertTrue(is_newer_version("1.0.0", "v1.0.1"))
        self.assertTrue(is_newer_version("1.0.0", "1.1.0"))
        self.assertTrue(is_newer_version("1.9.9", "v2.0.0"))
        self.assertFalse(is_newer_version("1.0.1", "v1.0.1"))
        self.assertFalse(is_newer_version("2.0.0", "v1.9.9"))
        self.assertFalse(is_newer_version("1.5.0", "v1.4.9"))


if __name__ == "__main__":
    unittest.main()
