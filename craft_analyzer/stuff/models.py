"""
craft_analyzer/stuff/models.py
Modelos de dados para o Stuff Creator (slots de equipamentos, atributos e cálculo agregado).
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any


class SlotId(str, Enum):
    HAT = "hat"
    CLOAK = "cloak"
    AMULET = "amulet"
    RING_1 = "ring1"
    RING_2 = "ring2"
    BELT = "belt"
    BOOTS = "boots"
    WEAPON = "weapon"
    SHIELD = "shield"
    PET = "pet"
    DOFUS_1 = "dofus1"
    DOFUS_2 = "dofus2"
    DOFUS_3 = "dofus3"
    DOFUS_4 = "dofus4"
    DOFUS_5 = "dofus5"
    DOFUS_6 = "dofus6"


SLOT_DEFINITIONS: Dict[SlotId, Dict[str, Any]] = {
    SlotId.HAT: {
        "name": "Chapéu",
        "icon_symbol": "🎩",
        "tipos": [16],
        "grid_pos": (0, 0),  # Lado direito superior
    },
    SlotId.CLOAK: {
        "name": "Capa",
        "icon_symbol": "🧥",
        "tipos": [17],
        "grid_pos": (1, 0),
    },
    SlotId.AMULET: {
        "name": "Amuleto",
        "icon_symbol": "📿",
        "tipos": [1],
        "grid_pos": (0, 0),
    },
    SlotId.RING_1: {
        "name": "Anel 1",
        "icon_symbol": "💍",
        "tipos": [9],
        "grid_pos": (1, 0),
    },
    SlotId.RING_2: {
        "name": "Anel 2",
        "icon_symbol": "💍",
        "tipos": [9],
        "grid_pos": (2, 0),
    },
    SlotId.BELT: {
        "name": "Cinto",
        "icon_symbol": "🥋",
        "tipos": [10],
        "grid_pos": (2, 0),
    },
    SlotId.BOOTS: {
        "name": "Botas",
        "icon_symbol": "👢",
        "tipos": [11],
        "grid_pos": (3, 0),
    },
    SlotId.WEAPON: {
        "name": "Arma",
        "icon_symbol": "⚔️",
        "tipos": [2, 3, 4, 5, 6, 7, 8, 19, 21, 22],
        "grid_pos": (3, 0),
    },
    SlotId.SHIELD: {
        "name": "Escudo",
        "icon_symbol": "🛡️",
        "tipos": [82],
        "grid_pos": (4, 0),
    },
    SlotId.PET: {
        "name": "Mascote / Montaria",
        "icon_symbol": "🐾",
        "tipos": [18, 121, 311, 331, 332, 333],
        "grid_pos": (4, 0),
    },
    SlotId.DOFUS_1: {
        "name": "Dofus / Troféu 1",
        "icon_symbol": "🥚",
        "tipos": [23, 151, 217],
    },
    SlotId.DOFUS_2: {
        "name": "Dofus / Troféu 2",
        "icon_symbol": "🥚",
        "tipos": [23, 151, 217],
    },
    SlotId.DOFUS_3: {
        "name": "Dofus / Troféu 3",
        "icon_symbol": "🥚",
        "tipos": [23, 151, 217],
    },
    SlotId.DOFUS_4: {
        "name": "Dofus / Troféu 4",
        "icon_symbol": "🥚",
        "tipos": [23, 151, 217],
    },
    SlotId.DOFUS_5: {
        "name": "Dofus / Troféu 5",
        "icon_symbol": "🥚",
        "tipos": [23, 151, 217],
    },
    SlotId.DOFUS_6: {
        "name": "Dofus / Troféu 6",
        "icon_symbol": "🥚",
        "tipos": [23, 151, 217],
    },
}


@dataclass
class ItemStat:
    stat_key: str
    label: str
    min_val: int
    max_val: int
    is_negative: bool = False
    is_damage_line: bool = False

    @property
    def display_text(self) -> str:
        if self.is_damage_line:
            if self.min_val == self.max_val:
                return f"{self.min_val} ({self.label})"
            return f"{self.min_val} a {self.max_val} ({self.label})"
        sign = "-" if self.is_negative else "+"
        if self.min_val == self.max_val:
            return f"{sign}{self.min_val} {self.label}"
        return f"{sign}{self.min_val} a {self.max_val} {self.label}"


@dataclass
class EquippedItem:
    item_id: int
    name: str
    level: int
    type_id: int
    type_name: str
    item_set_id: Optional[int] = None
    set_name: str = ""
    description: str = ""
    pods: int = 0
    innkeeper_price: int = 0
    stats: List[ItemStat] = field(default_factory=list)
    craft_cost: float = 0.0
    shop_price: float = 0.0
    ap_cost: int = 0
    range_str: str = ""
    critical_bonus: int = 0
    exo_pa: int = 0
    exo_pm: int = 0
    exo_alcance: int = 0
    custom_stats: Dict[str, int] = field(default_factory=dict)


@dataclass
class SetBonusInfo:
    set_id: int
    set_name: str
    equipped_count: int
    total_items_in_set: int
    bonus_stats: List[ItemStat] = field(default_factory=list)


@dataclass
class CharacterBuild:
    level: int = 200
    base_vitality: int = 0
    base_strength: int = 0
    base_intelligence: int = 0
    base_chance: int = 0
    base_agility: int = 0
    base_wisdom: int = 0

    parchment_vitality: int = 0
    parchment_strength: int = 0
    parchment_intelligence: int = 0
    parchment_chance: int = 0
    parchment_agility: int = 0
    parchment_wisdom: int = 0

    equipped: Dict[SlotId, Optional[EquippedItem]] = field(default_factory=dict)
