"""
craft_analyzer/market/pricing_strategy.py
Lógica de determinação de preço unitário e custo com base na decomposição exata de lotes de mercado:
- Até 9 unidades: compra individual no Lote 1
- De 10 a 99: até 9 lotes de 10 + até 9 unidades individuais
- De 100 a 999: até 9 lotes de 100 + até 9 lotes de 10 + até 9 unidades individuais
- Acima de 1000: lotes de 1000 + decomposição das sobras seguindo as regras acima
"""

from enum import Enum
from typing import Dict, List, Optional, Tuple


class PricingMode(str, Enum):
    DECOMPOSITION = "Decomposição Real (1000/100/10/1)"
    AUTO_SCALE = "Escala por Faixa Única"
    LOTE_1 = "Fixar Lote 1"
    LOTE_10 = "Fixar Lote 10"
    LOTE_100 = "Fixar Lote 100"
    LOTE_1000 = "Fixar Lote 1000"


class PricingStrategy:
    LOT_SIZES = [1000, 100, 10, 1]

    @classmethod
    def decompose_quantity(cls, quantity: int) -> Tuple[int, int, int, int]:
        """
        Decompõe a quantidade necessária Q em lotes de mercado:
        Retorna: (lotes_1000, lotes_100, lotes_10, lotes_1)
        Exemplos:
          Q = 7    -> (0, 0, 0, 7)
          Q = 45   -> (0, 0, 4, 5)
          Q = 99   -> (0, 0, 9, 9)
          Q = 345  -> (0, 3, 4, 5)
          Q = 2468 -> (2, 4, 6, 8)
        """
        if quantity <= 0:
            return (0, 0, 0, 0)

        k = quantity // 1000
        rem1 = quantity % 1000

        c = rem1 // 100
        rem2 = rem1 % 100

        d = rem2 // 10
        u = rem2 % 10

        return (k, c, d, u)

    @classmethod
    def get_fallback_unit_price(cls, desired_lot: int, available_lots: Dict[int, int]) -> float:
        """Encontra o preço unitário do lote disponível mais próximo quando o lote desejado está zerado."""
        if not available_lots:
            return 0.0
        # Seleciona o lote com estoque mais próximo do desejado
        nearest_lot = min(available_lots.keys(), key=lambda x: abs(x - desired_lot))
        return available_lots[nearest_lot] / nearest_lot

    @classmethod
    def calculate_price_and_breakdown(
        cls,
        quantity: int,
        lote_1: int,
        lote_10: int,
        lote_100: int,
        lote_1000: int,
        mode: PricingMode = PricingMode.DECOMPOSITION
    ) -> Tuple[float, float, str, str]:
        """
        Calcula o custo total e o preço unitário equivalente.
        Retorna: (custo_total, preco_unitario_medio, texto_decomposicao, status)
        """
        if quantity <= 0:
            return 0.0, 0.0, "0x", "SEM QUANTIDADE"

        lots = {
            1: lote_1 or 0,
            10: lote_10 or 0,
            100: lote_100 or 0,
            1000: lote_1000 or 0
        }
        available_lots = {k: v for k, v in lots.items() if v > 0}

        if not available_lots:
            return 0.0, 0.0, "Sem cotações disponíveis", "SEM COTAÇÃO"

        # Se for modo de decomposição exata (regra de negócio solicitada):
        if mode == PricingMode.DECOMPOSITION:
            k, c, d, u = cls.decompose_quantity(quantity)
            total_cost = 0.0
            breakdown_parts = []
            fallbacks_used = []

            lot_demands = [
                (1000, k, "Lote 1000"),
                (100, c, "Lote 100"),
                (10, d, "Lote 10"),
                (1, u, "Unidade")
            ]

            for lot_size, count, label in lot_demands:
                if count <= 0:
                    continue

                if lots.get(lot_size, 0) > 0:
                    lot_cost = count * lots[lot_size]
                    total_cost += lot_cost
                    breakdown_parts.append(f"{count}x {label}")
                else:
                    # Fallback individual para esta parcela
                    unit_fallback = cls.get_fallback_unit_price(lot_size, available_lots)
                    lot_cost = (count * lot_size) * unit_fallback
                    total_cost += lot_cost
                    breakdown_parts.append(f"{count}x {label}*")
                    fallbacks_used.append(label)

            total_cost = round(total_cost, 2)
            unit_price = round(total_cost / quantity, 2)
            breakdown_str = " + ".join(breakdown_parts) if breakdown_parts else f"{quantity}x Unidade"

            if not fallbacks_used:
                status = "EM ESTOQUE"
            else:
                status = f"ESTOQUE PARCIAL (*Fallback em {', '.join(fallbacks_used)})"

            return total_cost, unit_price, breakdown_str, status

        # Modos alternativos (fixação em lote ou faixa única)
        target_lot = 1
        if mode == PricingMode.LOTE_1:
            target_lot = 1 if 1 in available_lots else min(available_lots.keys())
        elif mode == PricingMode.LOTE_10:
            target_lot = 10 if 10 in available_lots else min(available_lots.keys(), key=lambda x: abs(x - 10))
        elif mode == PricingMode.LOTE_100:
            target_lot = 100 if 100 in available_lots else min(available_lots.keys(), key=lambda x: abs(x - 100))
        elif mode == PricingMode.LOTE_1000:
            target_lot = 1000 if 1000 in available_lots else max(available_lots.keys())
        else: # AUTO_SCALE
            if quantity < 10:
                ideal = 1
            elif quantity < 100:
                ideal = 10
            elif quantity < 1000:
                ideal = 100
            else:
                ideal = 1000
            target_lot = ideal if ideal in available_lots else min(available_lots.keys(), key=lambda x: abs(x - ideal))

        unit_price = lots[target_lot] / target_lot
        total_cost = round(quantity * unit_price, 2)
        breakdown_str = f"{quantity} un (base Lote {target_lot})"
        status = "EM ESTOQUE" if target_lot in available_lots else "FALLBACK"
        return total_cost, unit_price, breakdown_str, status
