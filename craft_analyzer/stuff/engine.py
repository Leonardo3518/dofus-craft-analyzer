"""
craft_analyzer/stuff/engine.py
Motor de cálculo de atributos, resolução de panóplias e busca de equipamentos para o Stuff Creator.
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any

from craft_analyzer.config import DATA_DIR
from craft_analyzer.database.repository import CraftRepository
from craft_analyzer.stuff.models import (
    SlotId,
    SLOT_DEFINITIONS,
    ItemStat,
    EquippedItem,
    SetBonusInfo,
    CharacterBuild
)


# Mapeamento oficial de ActionId -> (Nome em Português, Chave de Atributo, É Negativo, É Dano de Arma)
ACTION_MAP: Dict[int, Tuple[str, str, bool, bool]] = {
    # Primários / Essenciais
    111: ("PA", "pa", False, False),
    128: ("PM", "pm", False, False),
    117: ("Alcance", "alcance", False, False),
    125: ("Vitalidade", "vitalidade", False, False),
    118: ("Força", "forca", False, False),
    126: ("Inteligência", "inteligencia", False, False),
    119: ("Agilidade", "agilidade", False, False),
    123: ("Sorte", "sorte", False, False),
    124: ("Sabedoria", "sabedoria", False, False),
    115: ("% Crítico", "critico", False, False),
    112: ("Danos", "danos", False, False),
    138: ("% Potência", "potencia", False, False),
    182: ("Invocação", "invocacao", False, False),
    174: ("Iniciativa", "iniciativa", False, False),
    175: ("Iniciativa", "iniciativa", False, False),
    176: ("Prospecção", "prospeccao", False, False),
    178: ("Cura", "cura", False, False),
    158: ("Pods", "pods", False, False),

    # Esquiva e Retirada
    160: ("Esquiva PA", "esquiva_pa", False, False),
    161: ("Esquiva PM", "esquiva_pm", False, False),
    162: ("Retirada PA", "retirada_pa", False, False),
    163: ("Retirada PM", "retirada_pm", False, False),
    410: ("Retirada PA", "retirada_pa", False, False),
    411: ("Retirada PM", "retirada_pm", False, False),
    412: ("Esquiva PA", "esquiva_pa", False, False),
    413: ("Esquiva PM", "esquiva_pm", False, False),
    414: ("Fuga", "fuga", False, False),
    416: ("Trava", "trava", False, False),
    420: ("Fuga", "fuga", False, False),

    # Danos Elementais
    418: ("Danos Neutro", "dano_neutro", False, False),
    422: ("Danos Neutro", "dano_neutro", False, False),
    424: ("Danos Terra", "dano_terra", False, False),
    426: ("Danos Fogo", "dano_fogo", False, False),
    428: ("Danos Ar", "dano_ar", False, False),
    430: ("Danos Água", "dano_agua", False, False),
    220: ("Danos Empurrão", "dano_empurrao", False, False),
    221: ("Resistência Empurrão", "res_empurrao", False, False),
    222: ("Danos Críticos", "dano_critico", False, False),
    223: ("Resistência Críticos", "res_critico", False, False),
    752: ("Danos Armas", "dano_armas", False, False),
    753: ("Danos Feitiços", "dano_feiticos", False, False),
    1021: ("% Danos Corpo a corpo", "dano_melee_pct", False, False),
    1022: ("% Danos Distância", "dano_dist_pct", False, False),
    1023: ("% Danos Feitiços", "dano_feiticos_pct", False, False),
    1024: ("% Danos Armas", "dano_armas_pct", False, False),

    # Resistências Percentuais
    210: ("% Res. Terra", "res_terra_pct", False, False),
    211: ("% Res. Água", "res_agua_pct", False, False),
    212: ("% Res. Ar", "res_ar_pct", False, False),
    213: ("% Res. Fogo", "res_fogo_pct", False, False),
    214: ("% Res. Neutro", "res_neutro_pct", False, False),
    1039: ("% Res. Corpo a corpo", "res_melee_pct", False, False),
    1040: ("% Res. Distância", "res_dist_pct", False, False),

    # Resistências Fixas
    225: ("Res. Terra", "res_terra_fixa", False, False),
    226: ("Res. Água", "res_agua_fixa", False, False),
    240: ("Res. Fogo", "res_fogo_fixa", False, False),
    241: ("Res. Neutro", "res_neutro_fixa", False, False),
    242: ("Res. Ar", "res_ar_fixa", False, False),

    # Linhas de Ataque de Armas
    100: ("Dano Neutro", "weapon_dano_neutro", False, True),
    97: ("Dano Terra", "weapon_dano_terra", False, True),
    98: ("Dano Fogo", "weapon_dano_fogo", False, True),
    99: ("Dano Ar", "weapon_dano_ar", False, True),
    96: ("Dano Água", "weapon_dano_agua", False, True),
    101: ("Roubo de Vida Neutro", "weapon_roubo_neutro", False, True),
    92: ("Roubo de Vida Terra", "weapon_roubo_terra", False, True),
    93: ("Roubo de Vida Fogo", "weapon_roubo_fogo", False, True),
    94: ("Roubo de Vida Ar", "weapon_roubo_ar", False, True),
    91: ("Roubo de Vida Água", "weapon_roubo_agua", False, True),

    # Negativos / Penalidades
    152: ("PA", "pa", True, False),
    127: ("PM", "pm", True, False),
    116: ("Alcance", "alcance", True, False),
    153: ("Vitalidade", "vitalidade", True, False),
    157: ("Força", "forca", True, False),
    155: ("Inteligência", "inteligencia", True, False),
    154: ("Agilidade", "agilidade", True, False),
    156: ("Sabedoria", "sabedoria", True, False),
    171: ("% Crítico", "critico", True, False),
    215: ("% Res. Terra", "res_terra_pct", True, False),
    216: ("% Res. Água", "res_agua_pct", True, False),
    217: ("% Res. Ar", "res_ar_pct", True, False),
    218: ("% Res. Fogo", "res_fogo_pct", True, False),
    219: ("% Res. Neutro", "res_neutro_pct", True, False),
}


class StuffEngine:
    def __init__(self, repository: CraftRepository):
        self.repository = repository
        self.items_dir = DATA_DIR / "dofusdb-export-20260915-210900" / "01-items" / "items" / "by-id"
        self.sets_dir = DATA_DIR / "dofusdb-export-20260915-210900" / "01-items" / "item-sets" / "by-id"
        self._items_cache: Dict[int, EquippedItem] = {}
        self._sets_cache: Dict[int, Dict[str, Any]] = {}
        self._items_by_slot: Dict[SlotId, List[Dict[str, Any]]] = {}
        self._preloaded: bool = False
        self._preload_equipment()

    def _preload_equipment(self):
        """Carrega todos os equipamentos do banco SQLite para memória RAM para buscas instantâneas (0ms)."""
        if self._preloaded:
            return
        try:
            with self.repository._get_connection() as conn:
                check = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='equipment_cache'"
                ).fetchone()
                if not check:
                    return

                rows = conn.execute(
                    "SELECT id, nome, nivel, tipo_id, tipo_nome, item_set_id, set_name, stats_preview, ap_cost, range_str, critical_bonus, pods FROM equipment_cache ORDER BY nivel DESC, nome ASC"
                ).fetchall()

                by_tipo: Dict[int, List[Dict[str, Any]]] = {}
                for r in rows:
                    entry = {
                        "id": r["id"],
                        "nome": r["nome"],
                        "name_lower": (r["nome"] or "").lower(),
                        "nivel": r["nivel"],
                        "tipo_id": r["tipo_id"],
                        "tipo_nome": r["tipo_nome"] or "",
                        "item_set_id": r["item_set_id"],
                        "set_name": r["set_name"] or "",
                        "stats_preview": r["stats_preview"] or "",
                        "ap_cost": r["ap_cost"] or 0,
                        "range_str": r["range_str"] or "",
                        "critical_bonus": r["critical_bonus"] or 0,
                        "peso_pods": r["pods"] or 0
                    }
                    by_tipo.setdefault(r["tipo_id"], []).append(entry)

                for slot_id, slot_def in SLOT_DEFINITIONS.items():
                    slot_items = []
                    for t in slot_def["tipos"]:
                        if t in by_tipo:
                            slot_items.extend(by_tipo[t])
                    slot_items.sort(key=lambda x: (-x["nivel"], x["nome"]))
                    self._items_by_slot[slot_id] = slot_items

                # Carrega também conjuntos de panóplias da tabela SQLite
                check_sets = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='item_sets_cache'"
                ).fetchone()
                if check_sets:
                    set_rows = conn.execute("SELECT id, name, items_json, effects_json FROM item_sets_cache").fetchall()
                    for sr in set_rows:
                        self._sets_cache[sr["id"]] = {
                            "id": sr["id"],
                            "name": {"pt": sr["name"]},
                            "items": json.loads(sr["items_json"] or "[]"),
                            "effects": json.loads(sr["effects_json"] or "[]")
                        }

                self._preloaded = True
        except Exception:
            pass

    def get_items_for_slot(
        self,
        slot_id: SlotId,
        query: str = "",
        min_lvl: int = 1,
        max_lvl: int = 200,
        limit: int = 25
    ) -> List[Dict[str, Any]]:
        """Busca instantânea (<1ms) em memória dos itens válidos para equipar no slot."""
        if not self._preloaded:
            self._preload_equipment()

        cached_items = self._items_by_slot.get(slot_id)
        if cached_items is not None:
            q = query.strip().lower()
            res = []
            for it in cached_items:
                if min_lvl <= it["nivel"] <= max_lvl:
                    if not q or q in it["name_lower"]:
                        res.append(it)
                        if len(res) >= limit:
                            break
            return res

        # Fallback para consulta SQL caso o cache de memória não esteja ativo
        tipos = SLOT_DEFINITIONS[slot_id]["tipos"]
        placeholders = ",".join("?" * len(tipos))
        params: List[Any] = list(tipos)

        sql = f"""
            SELECT id, nome, nivel, tipo_id, tipo_nome, peso_pods
            FROM items
            WHERE tipo_id IN ({placeholders})
              AND nivel BETWEEN ? AND ?
        """
        params.extend([min_lvl, max_lvl])

        if query.strip():
            sql += " AND nome LIKE ? COLLATE NOCASE"
            params.append(f"%{query.strip()}%")

        sql += " ORDER BY nivel DESC, nome ASC LIMIT ?"
        params.append(limit)

        with self.repository._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            rows = cursor.fetchall()

        return [
            {
                "id": r["id"],
                "nome": r["nome"],
                "name_lower": (r["nome"] or "").lower(),
                "nivel": r["nivel"],
                "tipo_id": r["tipo_id"],
                "tipo_nome": r["tipo_nome"] or "",
                "peso_pods": r["peso_pods"] or 0
            }
            for r in rows
        ]

    def load_item(self, item_id: int) -> Optional[EquippedItem]:
        """Carrega e analisa os dados e efeitos de um item (RAM -> SQLite -> Disco)."""
        if item_id in self._items_cache:
            return self._items_cache[item_id]

        # 1. Carrega velozmente do SQLite compilado
        try:
            with self.repository._get_connection() as conn:
                row = conn.execute(
                    """SELECT id, nome, nivel, tipo_id, tipo_nome, item_set_id, set_name, 
                              stats_json, ap_cost, range_str, critical_bonus, pods 
                       FROM equipment_cache WHERE id = ?""",
                    (item_id,)
                ).fetchone()

            if row:
                stats = []
                raw_stats = json.loads(row["stats_json"] or "[]")
                for s in raw_stats:
                    stats.append(ItemStat(
                        stat_key=s["key"],
                        label=s["label"],
                        min_val=s["min"],
                        max_val=s["max"],
                        is_negative=s.get("neg", False),
                        is_damage_line=s.get("dmg", False)
                    ))

                equipped_item = EquippedItem(
                    item_id=row["id"],
                    name=row["nome"],
                    level=row["nivel"],
                    type_id=row["tipo_id"],
                    type_name=row["tipo_nome"] or "",
                    item_set_id=row["item_set_id"],
                    set_name=row["set_name"] or "",
                    stats=stats,
                    ap_cost=row["ap_cost"] or 0,
                    range_str=row["range_str"] or "",
                    critical_bonus=row["critical_bonus"] or 0,
                    pods=row["pods"] or 0
                )
                self._items_cache[item_id] = equipped_item
                return equipped_item
        except Exception:
            pass

        # 2. Fallback para disco JSON
        file_path = self.items_dir / f"{item_id}.json"
        if not file_path.exists():
            basic = self.repository.get_item_by_id(item_id)
            if not basic:
                return None
            item = EquippedItem(
                item_id=item_id,
                name=basic["nome"],
                level=basic["nivel"],
                type_id=basic["tipo_id"] or 0,
                type_name=basic["tipo_nome"] or ""
            )
            self._items_cache[item_id] = item
            return item

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            nome = data.get("name", {}).get("pt") or data.get("name", {}).get("fr") or str(item_id)
            nivel = data.get("level", 1)
            tipo_id = data.get("typeId", 0)
            tipo_nome = data.get("type", {}).get("name", {}).get("pt", "")
            set_id = data.get("itemSetId")
            if set_id and set_id <= 0:
                set_id = None

            # Propriedades de arma (se aplicável)
            ap_cost = data.get("apCost", 0)
            min_r = data.get("minRange", 0)
            max_r = data.get("range", 0)
            range_str = f"{min_r}-{max_r}" if min_r != max_r else str(max_r)
            crit_bonus = data.get("criticalHitBonus", 0)

            stats: List[ItemStat] = []
            for eff in data.get("possibleEffects", []):
                eid = eff.get("effectId")
                if eid in ACTION_MAP:
                    label, stat_key, is_neg, is_dmg = ACTION_MAP[eid]
                    dice_num = eff.get("diceNum", 0) or 0
                    dice_side = eff.get("diceSide", 0) or 0
                    value = eff.get("value", 0) or 0

                    if dice_side > 0:
                        min_v = dice_num
                        max_v = dice_side
                    else:
                        val = dice_num if dice_num > 0 else value
                        min_v = val
                        max_v = val

                    if min_v != 0 or max_v != 0:
                        stats.append(ItemStat(
                            stat_key=stat_key,
                            label=label,
                            min_val=min_v,
                            max_val=max_v,
                            is_negative=is_neg,
                            is_damage_line=is_dmg
                        ))

            desc = data.get("description", {}).get("pt") or data.get("description", {}).get("fr") or ""
            pods = data.get("realWeight", 0)
            price = data.get("price", 0)
            set_name = ""
            if set_id:
                s_data = self._get_set_data(set_id)
                if s_data:
                    set_name = s_data.get("name", {}).get("pt") or s_data.get("name", {}).get("fr") or ""

            equipped_item = EquippedItem(
                item_id=item_id,
                name=nome,
                level=nivel,
                type_id=tipo_id,
                type_name=tipo_nome,
                item_set_id=set_id,
                set_name=set_name,
                description=desc,
                pods=pods,
                innkeeper_price=price,
                stats=stats,
                ap_cost=ap_cost,
                range_str=range_str,
                critical_bonus=crit_bonus
            )
            self._items_cache[item_id] = equipped_item
            return equipped_item

        except Exception as e:
            return None

    def get_set_bonuses(self, equipped_items: List[EquippedItem]) -> List[SetBonusInfo]:
        """Calcula os bônus de panóplia para conjuntos equipados com 2 ou mais partes."""
        set_counts: Dict[int, List[EquippedItem]] = {}
        for it in equipped_items:
            if it.item_set_id:
                set_counts.setdefault(it.item_set_id, []).append(it)

        bonuses: List[SetBonusInfo] = []
        for set_id, items in set_counts.items():
            count = len(items)
            if count < 2:
                continue

            set_data = self._get_set_data(set_id)
            if not set_data:
                continue

            set_name = set_data.get("name", {}).get("pt") or set_data.get("name", {}).get("fr") or f"Panóplia {set_id}"
            all_set_items = set_data.get("items", [])
            total_in_set = len(all_set_items)

            effects_list = set_data.get("effects", [])
            # O array de efeitos do conjunto é indexado por (número de itens - 1)
            # ex: índice 1 = bônus para 2 itens, índice 2 = bônus para 3 itens
            idx = count - 1
            bonus_stats: List[ItemStat] = []
            if 0 <= idx < len(effects_list):
                for eff in effects_list[idx]:
                    eid = eff.get("effectId")
                    val = eff.get("from", 0) or eff.get("diceNum", 0)
                    if eid in ACTION_MAP and val > 0:
                        lbl, key, is_neg, is_dmg = ACTION_MAP[eid]
                        bonus_stats.append(ItemStat(
                            stat_key=key,
                            label=lbl,
                            min_val=val,
                            max_val=val,
                            is_negative=is_neg,
                            is_damage_line=is_dmg
                        ))

            if bonus_stats:
                bonuses.append(SetBonusInfo(
                    set_id=set_id,
                    set_name=set_name,
                    equipped_count=count,
                    total_items_in_set=total_in_set,
                    bonus_stats=bonus_stats
                ))

        return bonuses

    def _get_set_data(self, set_id: int) -> Optional[Dict[str, Any]]:
        if set_id in self._sets_cache:
            return self._sets_cache[set_id]

        # 1. Tenta carregar do SQLite compilado
        try:
            with self.repository._get_connection() as conn:
                row = conn.execute(
                    "SELECT id, name, items_json, effects_json FROM item_sets_cache WHERE id = ?",
                    (set_id,)
                ).fetchone()
            if row:
                data = {
                    "id": row["id"],
                    "name": {"pt": row["name"]},
                    "items": json.loads(row["items_json"] or "[]"),
                    "effects": json.loads(row["effects_json"] or "[]")
                }
                self._sets_cache[set_id] = data
                return data
        except Exception:
            pass

        # 2. Fallback para disco JSON
        path = self.sets_dir / f"{set_id}.json"
        if not path.exists():
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._sets_cache[set_id] = data
            return data
        except Exception:
            return None

    def calculate_build_stats(
        self,
        build: CharacterBuild,
        servidor: str = "Draconiros"
    ) -> Dict[str, Any]:
        """Calcula o somatório total de atributos e métricas do personagem."""
        equipped_items = [it for it in build.equipped.values() if it is not None]
        set_bonuses = self.get_set_bonuses(equipped_items)

        # 1. Base Level 200/Nível
        lvl = build.level
        base_pv = 50 + (lvl * 5)
        base_pa = 6 + (1 if lvl >= 100 else 0)
        base_pm = 3
        base_alcance = 0
        base_invoc = 1

        # Dicionário acumulador de atributos brutos de itens e panóplias (adota Jet Max por padrão)
        acc: Dict[str, int] = {}

        def add_stat(stat_key: str, val: int, is_neg: bool):
            factor = -1 if is_neg else 1
            acc[stat_key] = acc.get(stat_key, 0) + (val * factor)

        for it in equipped_items:
            for st in it.stats:
                if not st.is_damage_line:
                    val = it.custom_stats.get(st.stat_key, st.max_val)
                    add_stat(st.stat_key, val, st.is_negative)
            # Adiciona Exomagia do item
            if it.exo_pa:
                add_stat("pa", it.exo_pa, False)
            if it.exo_pm:
                add_stat("pm", it.exo_pm, False)
            if it.exo_alcance:
                add_stat("alcance", it.exo_alcance, False)

        for sb in set_bonuses:
            for st in sb.bonus_stats:
                if not st.is_damage_line:
                    add_stat(st.stat_key, st.max_val, st.is_negative)

        # 2. Características Principais
        total_vit = build.base_vitality + build.parchment_vitality + acc.get("vitalidade", 0)
        total_forca = build.base_strength + build.parchment_strength + acc.get("forca", 0)
        total_int = build.base_intelligence + build.parchment_intelligence + acc.get("inteligencia", 0)
        total_sorte = build.base_chance + build.parchment_chance + acc.get("sorte", 0)
        total_agi = build.base_agility + build.parchment_agility + acc.get("agilidade", 0)
        total_sab = build.base_wisdom + build.parchment_wisdom + acc.get("sabedoria", 0)

        # Pontos de Vida (PV total = base do nível + vitalidade)
        total_pv = base_pv + total_vit

        # PA e PM totais
        total_pa = base_pa + acc.get("pa", 0)
        total_pm = base_pm + acc.get("pm", 0)
        total_alcance = base_alcance + acc.get("alcance", 0)
        total_invoc = base_invoc + acc.get("invocacao", 0)

        # Iniciativa = Soma das características elementais + vitalidade + iniciativa de itens
        total_ini = (total_forca + total_int + total_sorte + total_agi + total_vit) + acc.get("iniciativa", 0)

        # Secundários
        total_potencia = acc.get("potencia", 0)
        total_crit = acc.get("critico", 0)
        total_prosp = 100 + (total_sorte // 10) + acc.get("prospeccao", 0)
        total_cura = acc.get("cura", 0)
        total_trava = (total_agi // 10) + acc.get("trava", 0)
        total_fuga = (total_agi // 10) + acc.get("fuga", 0)
        total_esq_pa = (total_sab // 10) + acc.get("esquiva_pa", 0)
        total_esq_pm = (total_sab // 10) + acc.get("esquiva_pm", 0)
        total_ret_pa = (total_sab // 10) + acc.get("retirada_pa", 0)
        total_ret_pm = (total_sab // 10) + acc.get("retirada_pm", 0)

        # Resistências Percentuais (teto de 50% nas regras do jogo)
        res_neutro_pct = min(50, acc.get("res_neutro_pct", 0))
        res_terra_pct = min(50, acc.get("res_terra_pct", 0))
        res_fogo_pct = min(50, acc.get("res_fogo_pct", 0))
        res_agua_pct = min(50, acc.get("res_agua_pct", 0))
        res_ar_pct = min(50, acc.get("res_ar_pct", 0))

        # Custo Total de Craft e Preço de Loja (HDV) dos equipamentos equipados
        total_craft_cost = 0.0
        total_shop_cost = 0.0

        equipped_ids = [it.item_id for it in equipped_items]
        shop_prices = self.repository.get_items_hdv_prices(equipped_ids, servidor=servidor)

        for it in equipped_items:
            it.shop_price = shop_prices.get(it.item_id, 0.0)
            total_shop_cost += it.shop_price

            recipe = self.repository.get_recipe(it.item_id, servidor=servidor)
            it_craft = 0.0
            if recipe and "ingredientes" in recipe:
                for ing in recipe["ingredientes"]:
                    qtd = ing.get("quantidade", 1)
                    lote1 = ing.get("lote_1") or 0.0
                    it_craft += lote1 * qtd
            it.craft_cost = it_craft
            total_craft_cost += it_craft

        total_savings = total_shop_cost - total_craft_cost
        savings_pct = (total_savings / total_shop_cost * 100.0) if total_shop_cost > 0 else 0.0

        return {
            "pv": total_pv,
            "pa": total_pa,
            "pm": total_pm,
            "alcance": total_alcance,
            "iniciativa": total_ini,
            "invocacao": total_invoc,
            "vitalidade": total_vit,
            "forca": total_forca,
            "inteligencia": total_int,
            "sorte": total_sorte,
            "agilidade": total_agi,
            "sabedoria": total_sab,
            "potencia": total_potencia,
            "critico": total_crit,
            "prospeccao": total_prosp,
            "cura": total_cura,
            "trava": total_trava,
            "fuga": total_fuga,
            "esquiva_pa": total_esq_pa,
            "esquiva_pm": total_esq_pm,
            "retirada_pa": total_ret_pa,
            "retirada_pm": total_ret_pm,
            "dano_neutro": acc.get("dano_neutro", 0) + acc.get("danos", 0),
            "dano_terra": acc.get("dano_terra", 0) + acc.get("danos", 0),
            "dano_fogo": acc.get("dano_fogo", 0) + acc.get("danos", 0),
            "dano_agua": acc.get("dano_agua", 0) + acc.get("danos", 0),
            "dano_ar": acc.get("dano_ar", 0) + acc.get("danos", 0),
            "dano_critico": acc.get("dano_critico", 0),
            "dano_empurrao": acc.get("dano_empurrao", 0),
            "res_neutro_pct": res_neutro_pct,
            "res_terra_pct": res_terra_pct,
            "res_fogo_pct": res_fogo_pct,
            "res_agua_pct": res_agua_pct,
            "res_ar_pct": res_ar_pct,
            "res_neutro_fixa": acc.get("res_neutro_fixa", 0),
            "res_terra_fixa": acc.get("res_terra_fixa", 0),
            "res_fogo_fixa": acc.get("res_fogo_fixa", 0),
            "res_agua_fixa": acc.get("res_agua_fixa", 0),
            "res_ar_fixa": acc.get("res_ar_fixa", 0),
            "set_bonuses": set_bonuses,
            "total_craft_cost": total_craft_cost,
            "total_shop_cost": total_shop_cost,
            "total_savings": total_savings,
            "savings_pct": savings_pct,
        }

    def get_build_shopping_list(self, build: CharacterBuild, servidor: Optional[str] = None) -> Dict[str, Any]:
        """
        Gera a lista de compras consolidada de todos os equipamentos equipados na build.
        Agrupa os ingredientes somando as quantidades necessárias para fabricar o set completo.
        """
        server = servidor or "Draconiros"
        equipped_items = [it for it in build.equipped.values() if it is not None]
        equipped_ids = [it.item_id for it in equipped_items]
        shop_prices = self.repository.get_items_hdv_prices(equipped_ids, servidor=server)

        aggregated: Dict[int, Dict[str, Any]] = {}
        items_in_build: List[Dict[str, Any]] = []
        total_craft_cost = 0.0
        total_shop_cost = 0.0

        for slot_id, item in build.equipped.items():
            if not item:
                continue
            recipe_data = self.repository.get_recipe(item.item_id, servidor=server)
            has_recipe = recipe_data is not None and len(recipe_data.get("ingredientes", [])) > 0
            
            # Recalcula craft_cost do item se necessário
            craft_cost = item.craft_cost
            if craft_cost <= 0 and has_recipe and recipe_data:
                for ing in recipe_data.get("ingredientes", []):
                    qtd = int(ing.get("quantidade") or 0)
                    unit_price = float(ing.get("lote_1") or 0.0)
                    craft_cost += unit_price * qtd
                item.craft_cost = craft_cost

            shop_price = shop_prices.get(item.item_id, 0.0)
            item.shop_price = shop_price

            items_in_build.append({
                "slot_id": slot_id.value,
                "item_id": item.item_id,
                "name": item.name,
                "level": item.level,
                "type_name": item.type_name,
                "craft_cost": craft_cost,
                "shop_price": shop_price,
                "has_recipe": has_recipe,
            })
            total_craft_cost += craft_cost
            total_shop_cost += shop_price

            if has_recipe and recipe_data:
                for ing in recipe_data["ingredientes"]:
                    r_id = ing["ingrediente_id"]
                    qtd = int(ing.get("quantidade") or 0)
                    unit_price = float(ing.get("lote_1") or 0.0)
                    lote10 = ing.get("lote_10") or 0.0
                    if unit_price <= 0 and float(lote10) > 0:
                        unit_price = float(lote10) / 10.0

                    ing_name = ing.get("nome_ingrediente") or ing.get("nome") or f"Item {r_id}"
                    if r_id not in aggregated:
                        aggregated[r_id] = {
                            "id": r_id,
                            "nome": ing_name,
                            "quantidade": 0,
                            "categoria": ing.get("super_tipo") or ing.get("tipo_nome") or "Recursos",
                            "preco_unitario": unit_price
                        }
                    aggregated[r_id]["quantidade"] += qtd

        # Ordenar ingredientes por categoria e nome
        ing_list = list(aggregated.values())
        ing_list.sort(key=lambda x: (x["categoria"], x["nome"]))

        total_savings = total_shop_cost - total_craft_cost
        savings_pct = (total_savings / total_shop_cost * 100.0) if total_shop_cost > 0 else 0.0

        return {
            "items": items_in_build,
            "ingredients": ing_list,
            "total_craft_cost": total_craft_cost,
            "total_shop_cost": total_shop_cost,
            "total_savings": total_savings,
            "savings_pct": savings_pct,
        }

    def _get_builds_file(self) -> Path:
        import os
        app_data = os.environ.get("APPDATA")
        if app_data:
            dir_path = Path(app_data) / "DofusCraftAnalyzer"
            dir_path.mkdir(parents=True, exist_ok=True)
            return dir_path / "saved_builds.json"
        return DATA_DIR / "saved_builds.json"

    def list_saved_builds(self) -> List[Dict[str, Any]]:
        file_path = self._get_builds_file()
        if not file_path.exists():
            return []
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("builds", [])
        except Exception:
            return []

    def save_build(self, name: str, build: CharacterBuild, class_name: str = "") -> bool:
        name = name.strip()
        if not name:
            return False
        file_path = self._get_builds_file()
        builds = self.list_saved_builds()
        # Remove build existente com o mesmo nome
        builds = [b for b in builds if b.get("name", "").lower() != name.lower()]

        equipped_dict = {}
        for slot_id, item in build.equipped.items():
            if item:
                equipped_dict[slot_id.value] = {
                    "item_id": item.item_id,
                    "exo_pa": item.exo_pa,
                    "exo_pm": item.exo_pm,
                    "exo_alcance": item.exo_alcance,
                }

        from datetime import datetime
        build_entry = {
            "name": name,
            "class_name": class_name,
            "level": build.level,
            "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "stats": {
                "base_vitality": build.base_vitality,
                "base_strength": build.base_strength,
                "base_intelligence": build.base_intelligence,
                "base_chance": build.base_chance,
                "base_agility": build.base_agility,
                "base_wisdom": build.base_wisdom,
                "parchment_vitality": build.parchment_vitality,
                "parchment_strength": build.parchment_strength,
                "parchment_intelligence": build.parchment_intelligence,
                "parchment_chance": build.parchment_chance,
                "parchment_agility": build.parchment_agility,
                "parchment_wisdom": build.parchment_wisdom,
            },
            "equipped": equipped_dict
        }
        builds.insert(0, build_entry)
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump({"builds": builds}, f, indent=2, ensure_ascii=False)
            return True
        except Exception:
            return False

    def load_build(self, name: str) -> Optional[Tuple[CharacterBuild, str]]:
        builds = self.list_saved_builds()
        entry = next((b for b in builds if b.get("name", "").lower() == name.lower()), None)
        if not entry:
            return None

        build = CharacterBuild(level=entry.get("level", 200))
        stats = entry.get("stats", {})
        build.base_vitality = stats.get("base_vitality", 0)
        build.base_strength = stats.get("base_strength", 0)
        build.base_intelligence = stats.get("base_intelligence", 0)
        build.base_chance = stats.get("base_chance", 0)
        build.base_agility = stats.get("base_agility", 0)
        build.base_wisdom = stats.get("base_wisdom", 0)

        build.parchment_vitality = stats.get("parchment_vitality", 0)
        build.parchment_strength = stats.get("parchment_strength", 0)
        build.parchment_intelligence = stats.get("parchment_intelligence", 0)
        build.parchment_chance = stats.get("parchment_chance", 0)
        build.parchment_agility = stats.get("parchment_agility", 0)
        build.parchment_wisdom = stats.get("parchment_wisdom", 0)

        equipped_data = entry.get("equipped", {})
        for slot_key, item_info in equipped_data.items():
            try:
                slot_id = SlotId(slot_key)
                item_id = item_info.get("item_id")
                if item_id:
                    eq = self.load_item(item_id)
                    if eq:
                        eq.exo_pa = item_info.get("exo_pa", 0)
                        eq.exo_pm = item_info.get("exo_pm", 0)
                        eq.exo_alcance = item_info.get("exo_alcance", 0)
                        build.equipped[slot_id] = eq
            except Exception:
                pass

        return build, entry.get("class_name", "")

    def delete_saved_build(self, name: str) -> bool:
        file_path = self._get_builds_file()
        builds = self.list_saved_builds()
        filtered = [b for b in builds if b.get("name", "").lower() != name.lower()]
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump({"builds": filtered}, f, indent=2, ensure_ascii=False)
            return True
        except Exception:
            return False
