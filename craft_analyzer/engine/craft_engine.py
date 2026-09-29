"""
craft_analyzer/engine/craft_engine.py
Motor analítico para cálculo de custos de fabricação, margem líquida e agregação categórica.
"""

from typing import Dict, List, Optional
import logging

from craft_analyzer.config import CATEGORY_GROUPS
from craft_analyzer.database.repository import CraftRepository
from craft_analyzer.market.pricing_strategy import PricingStrategy, PricingMode
from .models import CraftAnalysis, IngredientAnalysis, CategorySubtotal

logger = logging.getLogger(__name__)


class CraftEngine:
    def __init__(self, repository: Optional[CraftRepository] = None):
        self.repository = repository or CraftRepository()

    def resolve_category_name(self, tipo_id: Optional[int], super_tipo: str) -> str:
        """Determina o grupo analítico com base no ID de tipo ou super categoria."""
        if tipo_id is not None:
            for group_name, type_ids in CATEGORY_GROUPS.items():
                if tipo_id in type_ids:
                    return group_name

        if super_tipo and super_tipo.strip():
            st = super_tipo.strip()
            if st.lower() == "recurso":
                return "Outros Recursos"
            return st
        return "Diversos"

    def analyze_craft(
        self,
        item_id: int,
        quantity: int = 1,
        pricing_mode: PricingMode = PricingMode.DECOMPOSITION,
        manual_overrides: Optional[Dict[int, float]] = None,
        sale_price: Optional[float] = None,
        servidor: str = "Draconiros"
    ) -> Optional[CraftAnalysis]:
        """
        Recebe o item e quantidade desejada e realiza o desmembramento completo:
        - Busca ingredientes e cotações de HDV para o servidor indicado
        - Aplica estratégia de decomposição exata de lotes (1000/100/10/1)
        - Permite substituição de preços manuais
        - Agrupa subtotais por categoria de insumo
        - Calcula margem líquida e percentual de retorno
        """
        manual_overrides = manual_overrides or {}
        item = self.repository.get_item_by_id(item_id)
        if not item:
            logger.warning(f"Item ID {item_id} não encontrado no catálogo.")
            return None

        recipe = self.repository.get_recipe(item_id, servidor=servidor)
        if not recipe:
            logger.info(f"Item ID {item_id} ({item['nome']}) não possui receita de confecção.")
            return CraftAnalysis(
                item_id=item_id,
                nome_item=item["nome"],
                nivel=item["nivel"],
                tipo_nome=item["tipo_nome"] or "Desconhecido",
                peso_pods=item["peso_pods"],
                preco_base_npc=item["preco_base"],
                quantidade_itens=quantity,
                ingredientes=[],
                custo_total_craft=0.0,
                preco_venda_hdv=sale_price or 0.0,
                margem_liquida=0.0,
                roi_percentual=0.0,
                subtotais_categoria={},
                total_sem_cotacao=0,
                avisos=["Este item não possui receita de artesanato cadastrada (drop, evento ou NPC)."]
            )

        ingredients_analysis: List[IngredientAnalysis] = []
        total_sem_cotacao = 0
        total_craft_cost = 0.0
        category_totals: Dict[str, float] = {}
        category_counts: Dict[str, int] = {}

        for ing in recipe["ingredientes"]:
            ing_id = ing["ingrediente_id"]
            total_required_qty = ing["quantidade"] * quantity

            lote_1 = ing["lote_1"] or 0
            lote_10 = ing["lote_10"] or 0
            lote_100 = ing["lote_100"] or 0
            lote_1000 = ing["lote_1000"] or 0

            # Lógica de precificação com decomposição exata em lotes (1000/100/10/1)
            calc_cost, calc_unit, breakdown_text, status = PricingStrategy.calculate_price_and_breakdown(
                quantity=total_required_qty,
                lote_1=lote_1,
                lote_10=lote_10,
                lote_100=lote_100,
                lote_1000=lote_1000,
                mode=pricing_mode
            )

            # Verifica sobrescrita manual
            manual_price = manual_overrides.get(ing_id)
            if manual_price is not None:
                effective_unit = manual_price
                effective_cost = round(total_required_qty * effective_unit, 2)
                status = "PREÇO MANUAL"
                breakdown_text = f"{total_required_qty} un x {manual_price:.1f} K (Manual)"
            else:
                effective_unit = calc_unit
                effective_cost = calc_cost

            if effective_unit <= 0.0:
                total_sem_cotacao += 1

            total_craft_cost += effective_cost

            cat_name = self.resolve_category_name(ing["tipo_id"], ing["super_tipo"] or "")
            category_totals[cat_name] = category_totals.get(cat_name, 0.0) + effective_cost
            category_counts[cat_name] = category_counts.get(cat_name, 0) + 1

            ingredients_analysis.append(IngredientAnalysis(
                ingrediente_id=ing_id,
                nome=ing["nome_ingrediente"],
                nivel=ing["nivel_ingrediente"] or 1,
                quantidade=total_required_qty,
                tipo_id=ing["tipo_id"],
                tipo_nome=ing["tipo_nome"] or "",
                super_tipo=ing["super_tipo"] or "",
                categoria_analitica=cat_name,
                lote_1=lote_1,
                lote_10=lote_10,
                lote_100=lote_100,
                lote_1000=lote_1000,
                lote_usado=1,
                preco_unitario=round(effective_unit, 2),
                custo_total=effective_cost,
                decomposicao_lotes=breakdown_text,
                preco_manual=manual_price,
                status=status,
                is_craftable=bool(ing["is_craftable"])
            ))

        total_craft_cost = round(total_craft_cost, 2)

        # Preço de venda
        effective_sale_price = sale_price
        if effective_sale_price is None:
            hdv_item = self.repository.get_hdv_price(item_id, servidor=servidor)
            if hdv_item:
                effective_sale_price = float(hdv_item["lote_1"] or hdv_item["lote_10"] or 0)
            else:
                effective_sale_price = 0.0

        margem_liquida = round(effective_sale_price - total_craft_cost, 2) if effective_sale_price > 0 else 0.0
        roi_percentual = round((margem_liquida / total_craft_cost * 100), 2) if total_craft_cost > 0 and effective_sale_price > 0 else 0.0

        # Subtotais consolidados por categoria
        subtotais: Dict[str, CategorySubtotal] = {}
        for cat_name, subtotal in sorted(category_totals.items(), key=lambda x: x[1], reverse=True):
            pct = round((subtotal / total_craft_cost * 100), 1) if total_craft_cost > 0 else 0.0
            subtotais[cat_name] = CategorySubtotal(
                nome_categoria=cat_name,
                subtotal=round(subtotal, 2),
                percentual=pct,
                qtd_itens=category_counts[cat_name]
            )

        avisos = []
        if total_sem_cotacao > 0:
            avisos.append(f"{total_sem_cotacao} ingrediente(s) sem cotação de mercado no HDV. O custo total pode estar subestimado.")

        return CraftAnalysis(
            item_id=item_id,
            nome_item=item["nome"],
            nivel=item["nivel"],
            tipo_nome=item["tipo_nome"] or "",
            peso_pods=item["peso_pods"],
            preco_base_npc=item["preco_base"],
            quantidade_itens=quantity,
            ingredientes=ingredients_analysis,
            custo_total_craft=total_craft_cost,
            preco_venda_hdv=effective_sale_price or 0.0,
            margem_liquida=margem_liquida,
            roi_percentual=roi_percentual,
            subtotais_categoria=subtotais,
            total_sem_cotacao=total_sem_cotacao,
            avisos=avisos
        )
