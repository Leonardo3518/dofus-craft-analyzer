"""
tests/test_stuff.py
Testes unitários automatizados para o motor do Stuff Creator.
"""

import unittest
from craft_analyzer.database.repository import CraftRepository
from craft_analyzer.stuff.engine import StuffEngine
from craft_analyzer.stuff.models import SlotId, CharacterBuild


class TestStuffEngine(unittest.TestCase):
    def setUp(self):
        self.repo = CraftRepository()
        self.engine = StuffEngine(self.repo)

    def test_get_items_for_slot(self):
        # Anéis
        rings = self.engine.get_items_for_slot(SlotId.RING_1, limit=10)
        self.assertTrue(len(rings) > 0)
        for r in rings:
            self.assertEqual(r["tipo_id"], 9)  # Tipo 9 = Anel

        # Armas
        weapons = self.engine.get_items_for_slot(SlotId.WEAPON, limit=10)
        self.assertTrue(len(weapons) > 0)
        valid_weapon_types = [2, 3, 4, 5, 6, 7, 8, 19, 21, 22]
        for w in weapons:
            self.assertIn(w["tipo_id"], valid_weapon_types)

    def test_load_item_details(self):
        # Item 14077 = Anel do Conde Traspafrent (Nível 200)
        item = self.engine.load_item(14077)
        self.assertIsNotNone(item)
        self.assertEqual(item.level, 200)
        self.assertEqual(item.item_set_id, 270)
        self.assertTrue(len(item.stats) > 0)

        # Verifica se possui vitalidade e força
        stat_keys = [s.stat_key for s in item.stats]
        self.assertIn("vitalidade", stat_keys)
        self.assertIn("forca", stat_keys)

    def test_build_stats_calculation(self):
        build = CharacterBuild(level=200)
        # Equip Anel do Conde Traspafrent
        it_ring = self.engine.load_item(14077)
        build.equipped[SlotId.RING_1] = it_ring

        stats = self.engine.calculate_build_stats(build)
        # Base PV em nível 200 = 50 + 200*5 = 1050
        # Anel Conde Traspafrent Jet Max = 350 Vitalidade -> Total PV = 1400
        self.assertEqual(stats["pv"], 1400)
        self.assertEqual(stats["pa"], 7)
        self.assertEqual(stats["pm"], 3)
        self.assertEqual(stats["forca"], 50)  # Jet Max = 50 Força

    def test_weapon_properties(self):
        # Item 15496 = Espada da Rainha dos Ladrões
        sword = self.engine.load_item(15496)
        self.assertIsNotNone(sword)
        self.assertEqual(sword.ap_cost, 5)
        self.assertEqual(sword.range_str, "1")
        self.assertEqual(sword.critical_bonus, 5)

    def test_shop_prices_and_economic_calculation(self):
        # Test batch prices retrieval
        prices = self.repo.get_items_hdv_prices([14077, 15496], servidor="Draconiros")
        self.assertIsInstance(prices, dict)

        # Build calculation with economic comparison
        build = CharacterBuild(level=200)
        it_ring = self.engine.load_item(14077)
        build.equipped[SlotId.RING_1] = it_ring

        stats = self.engine.calculate_build_stats(build, servidor="Draconiros")
        self.assertIn("total_craft_cost", stats)
        self.assertIn("total_shop_cost", stats)
        self.assertIn("total_savings", stats)
        self.assertIn("savings_pct", stats)

        # Shopping list
        shop_data = self.engine.get_build_shopping_list(build, servidor="Draconiros")
        self.assertIn("items", shop_data)
        self.assertIn("ingredients", shop_data)
        self.assertIn("total_shop_cost", shop_data)
        self.assertIn("total_savings", shop_data)


if __name__ == "__main__":
    unittest.main()
