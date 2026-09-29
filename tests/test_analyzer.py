"""
tests/test_analyzer.py
Testes automatizados cobrindo Ingestão, Repository, HDV Parser, Pricing Strategy (Decomposição de Lotes) e ImageManager.
"""

import unittest
from craft_analyzer.config import DB_PATH
from craft_analyzer.database.repository import CraftRepository
from craft_analyzer.market.pricing_strategy import PricingStrategy, PricingMode
from craft_analyzer.engine.craft_engine import CraftEngine
from craft_analyzer.ui.image_manager import ImageManager


class TestDofusCraftAnalyzer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = CraftRepository(DB_PATH)
        cls.engine = CraftEngine(cls.repo)
        cls.img_mgr = ImageManager.get_instance()

    def test_database_counts(self):
        """Verifica se o banco foi populado com as contagens exatas da base de dados."""
        counts = self.repo.count_summary()
        self.assertEqual(counts["tipos"], 239)
        self.assertEqual(counts["items"], 21776)
        self.assertEqual(counts["receitas"], 4858)
        self.assertGreater(counts["hdv_precos"], 1000)

    def test_item_search_by_id_and_name(self):
        """Testa busca por ID exato e busca textual por substring."""
        by_id = self.repo.get_item_by_id(17572)
        self.assertIsNotNone(by_id)
        self.assertEqual(by_id["nome"], "Botas do Rei Jogador")
        self.assertEqual(by_id["nivel"], 200)

        by_search = self.repo.search_items("Gatolho", only_craftable=True)
        self.assertTrue(any(i["id"] == 17578 for i in by_search))

    def test_exact_quantity_decomposition(self):
        """Testa a regra de negócio de decomposição em milhares, centenas, dezenas e unidades."""
        # 1. Até 9 unidades
        self.assertEqual(PricingStrategy.decompose_quantity(7), (0, 0, 0, 7))

        # 2. De 10 a 99 (até 9 dezenas e 9 unidades)
        self.assertEqual(PricingStrategy.decompose_quantity(45), (0, 0, 4, 5))
        self.assertEqual(PricingStrategy.decompose_quantity(99), (0, 0, 9, 9))

        # 3. De 100 a 999 (até 9 centenas, 9 dezenas e 9 unidades)
        self.assertEqual(PricingStrategy.decompose_quantity(345), (0, 3, 4, 5))
        self.assertEqual(PricingStrategy.decompose_quantity(999), (0, 9, 9, 9))

        # 4. Acima de 1000
        self.assertEqual(PricingStrategy.decompose_quantity(1000), (1, 0, 0, 0))
        self.assertEqual(PricingStrategy.decompose_quantity(2468), (2, 4, 6, 8))

    def test_pricing_with_exact_decomposition(self):
        """Testa a soma precisa dos lotes de mercado para 45 unidades (4x Lote 10 + 5x Lote 1)."""
        # Lote 1 = 150 K, Lote 10 = 1.000 K, Lote 100 = 8.000 K, Lote 1000 = 70.000 K
        # Custo esperado para 45 unidades: 4 * 1.000 + 5 * 150 = 4.000 + 750 = 4.750 K
        cost, unit, breakdown, status = PricingStrategy.calculate_price_and_breakdown(
            quantity=45, lote_1=150, lote_10=1000, lote_100=8000, lote_1000=70000,
            mode=PricingMode.DECOMPOSITION
        )
        self.assertEqual(cost, 4750.0)
        self.assertEqual(unit, round(4750.0 / 45, 2))
        self.assertEqual(breakdown, "4x Lote 10 + 5x Unidade")
        self.assertEqual(status, "EM ESTOQUE")

    def test_pricing_decomposition_with_fallback(self):
        """Testa quando a parcela unitária está zerada no HDV e utiliza fallback do Lote 10."""
        # Lote 1 zerado, Lote 10 = 1.000 K (unitário 100 K)
        # Custo esperado para 45 un: 4 * 1.000 + (5 * 100) = 4.500 K
        cost, unit, breakdown, status = PricingStrategy.calculate_price_and_breakdown(
            quantity=45, lote_1=0, lote_10=1000, lote_100=8000, lote_1000=70000,
            mode=PricingMode.DECOMPOSITION
        )
        self.assertEqual(cost, 4500.0)
        self.assertIn("Fallback", status)

    def test_craft_engine_analysis(self):
        """Testa o desmembramento da receita, soma de custos e categorias."""
        analysis = self.engine.analyze_craft(item_id=44, quantity=2, pricing_mode=PricingMode.DECOMPOSITION)
        self.assertIsNotNone(analysis)
        self.assertEqual(analysis.nome_item, "Espada de graveto")
        self.assertEqual(len(analysis.ingredientes), 2)

        # Qtd multiplicada por 2 (3 * 2 = 6 unidades)
        for ing in analysis.ingredientes:
            self.assertEqual(ing.quantidade, 6)
            if ing.status != "SEM COTAÇÃO":
                self.assertIn("Unidade", ing.decomposicao_lotes)

        self.assertTrue("Madeiras" in analysis.subtotais_categoria)

    def test_manual_override_recalculation(self):
        """Testa a sobrescrita manual de preço sem alterar o banco."""
        analysis_before = self.engine.analyze_craft(item_id=44, quantity=1)
        cost_before = analysis_before.custo_total_craft

        overrides = {16512: 500.0}
        analysis_after = self.engine.analyze_craft(item_id=44, quantity=1, manual_overrides=overrides)
        self.assertEqual(analysis_after.custo_total_craft, cost_before + (3 * 500.0))

        ing_mod = next(i for i in analysis_after.ingredientes if i.ingrediente_id == 16512)
        self.assertEqual(ing_mod.status, "PREÇO MANUAL")
        self.assertEqual(ing_mod.preco_unitario, 500.0)

    def test_image_manager_placeholder(self):
        """Verifica se o ImageManager gera placeholder sem falhas para IDs inexistentes."""
        icon = self.img_mgr.get_image(999999, size=(32, 32), item_name="Item Teste")
        self.assertIsNotNone(icon)


if __name__ == "__main__":
    unittest.main()
