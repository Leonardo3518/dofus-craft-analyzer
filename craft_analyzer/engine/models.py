"""
craft_analyzer/engine/models.py
Modelos e Dataclasses para análise de crafting e custos de mercado.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class IngredientAnalysis:
    ingrediente_id: int
    nome: str
    nivel: int
    quantidade: int
    tipo_id: Optional[int]
    tipo_nome: str
    super_tipo: str
    categoria_analitica: str
    lote_1: int
    lote_10: int
    lote_100: int
    lote_1000: int
    lote_usado: int
    preco_unitario: float
    custo_total: float
    decomposicao_lotes: str = ""
    preco_manual: Optional[float] = None
    status: str = "EM ESTOQUE"
    is_craftable: bool = False


@dataclass
class CategorySubtotal:
    nome_categoria: str
    subtotal: float
    percentual: float
    qtd_itens: int


@dataclass
class CraftAnalysis:
    item_id: int
    nome_item: str
    nivel: int
    tipo_nome: str
    peso_pods: int
    preco_base_npc: int
    quantidade_itens: int
    ingredientes: List[IngredientAnalysis]
    custo_total_craft: float
    preco_venda_hdv: float
    margem_liquida: float
    roi_percentual: float
    subtotais_categoria: Dict[str, CategorySubtotal]
    total_sem_cotacao: int
    avisos: List[str] = field(default_factory=list)
