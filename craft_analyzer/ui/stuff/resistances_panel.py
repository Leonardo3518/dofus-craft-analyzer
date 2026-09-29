"""
craft_analyzer/ui/stuff/resistances_panel.py
Painel de Resistências %, Danos Fixos, Bônus de Panóplias e Custo Total de Crafting do Set em Kamas.
"""

from typing import Dict, Any, List
import customtkinter as ctk

from craft_analyzer.stuff.models import SetBonusInfo


class ResistancesPanel(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.lbls_res_pct: Dict[str, ctk.CTkLabel] = {}
        self.lbls_res_fixa: Dict[str, ctk.CTkLabel] = {}
        self.lbls_danos: Dict[str, ctk.CTkLabel] = {}

        self._build_ui()

    def _build_ui(self):
        # 1. Custo Total de Crafting e Preço na Loja (Destaque Econômico)
        cost_card = ctk.CTkFrame(self, fg_color=("#E5E7EB", "#181825"), corner_radius=8)
        cost_card.pack(fill="x", padx=8, pady=(8, 4))

        lbl_c_title = ctk.CTkLabel(
            cost_card,
            text="💰 Análise Econômica do Set",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        lbl_c_title.pack(anchor="w", padx=10, pady=(6, 4))

        econ_grid = ctk.CTkFrame(cost_card, fg_color="transparent")
        econ_grid.pack(fill="x", padx=10, pady=(0, 6))

        # Linha 1: Custo de Craft
        ctk.CTkLabel(
            econ_grid,
            text="🔨 Custo Fabricação:",
            font=ctk.CTkFont(size=11),
            text_color="#9CA3AF",
            anchor="w"
        ).grid(row=0, column=0, sticky="w", pady=1)

        self.lbl_craft_cost = ctk.CTkLabel(
            econ_grid,
            text="0 K",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#10B981",
            anchor="e"
        )
        self.lbl_craft_cost.grid(row=0, column=1, sticky="e", padx=(10, 0), pady=1)

        # Linha 2: Preço na Loja (HDV)
        ctk.CTkLabel(
            econ_grid,
            text="🏷️ Preço Loja (HDV):",
            font=ctk.CTkFont(size=11),
            text_color="#9CA3AF",
            anchor="w"
        ).grid(row=1, column=0, sticky="w", pady=1)

        self.lbl_shop_cost = ctk.CTkLabel(
            econ_grid,
            text="0 K",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#60A5FA",
            anchor="e"
        )
        self.lbl_shop_cost.grid(row=1, column=1, sticky="e", padx=(10, 0), pady=1)

        # Linha 3: Economia ao Fabricar
        ctk.CTkLabel(
            econ_grid,
            text="⚖️ Economia:",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#E2E8F0",
            anchor="w"
        ).grid(row=2, column=0, sticky="w", pady=1)

        self.lbl_savings = ctk.CTkLabel(
            econ_grid,
            text="0 K (0%)",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#34D399",
            anchor="e"
        )
        self.lbl_savings.grid(row=2, column=1, sticky="e", padx=(10, 0), pady=1)

        econ_grid.columnconfigure(0, weight=1)

        # 2. Tabela de Resistências (% e Fixas)
        res_card = ctk.CTkFrame(self, fg_color=("#F3F4F6", "#21222C"), corner_radius=8)
        res_card.pack(fill="x", padx=8, pady=4)

        ctk.CTkLabel(
            res_card,
            text="🛡️ Resistências Elementais (Máx 50%)",
            font=ctk.CTkFont(size=12, weight="bold")
        ).pack(anchor="w", padx=10, pady=(6, 4))

        res_table = ctk.CTkFrame(res_card, fg_color="transparent")
        res_table.pack(fill="x", padx=8, pady=(0, 6))

        # Cabeçalho
        ctk.CTkLabel(res_table, text="Elem.", width=45, font=ctk.CTkFont(size=10, weight="bold"), anchor="w").grid(row=0, column=0, padx=2)
        ctk.CTkLabel(res_table, text="Res %", width=65, font=ctk.CTkFont(size=10, weight="bold"), anchor="center").grid(row=0, column=1, padx=2)
        ctk.CTkLabel(res_table, text="Fixa", width=55, font=ctk.CTkFont(size=10, weight="bold"), anchor="center").grid(row=0, column=2, padx=2)
        ctk.CTkLabel(res_table, text="Dano", width=55, font=ctk.CTkFont(size=10, weight="bold"), anchor="center").grid(row=0, column=3, padx=2)

        elems = [
            ("neutro", "⚪ Neutro", "#9CA3AF"),
            ("terra", "🪨 Terra", "#D97706"),
            ("fogo", "🔥 Fogo", "#EF4444"),
            ("agua", "💧 Água", "#3B82F6"),
            ("ar", "🌿 Ar", "#10B981"),
        ]

        for row_idx, (key, label, col) in enumerate(elems, start=1):
            ctk.CTkLabel(res_table, text=label, width=45, font=ctk.CTkFont(size=10), text_color=col, anchor="w").grid(row=row_idx, column=0, padx=2, pady=1)

            pct_lbl = ctk.CTkLabel(res_table, text="0%", width=65, font=ctk.CTkFont(size=11, weight="bold"), anchor="center")
            pct_lbl.grid(row=row_idx, column=1, padx=2, pady=1)
            self.lbls_res_pct[key] = pct_lbl

            fixa_lbl = ctk.CTkLabel(res_table, text="0", width=55, font=ctk.CTkFont(size=10), anchor="center")
            fixa_lbl.grid(row=row_idx, column=2, padx=2, pady=1)
            self.lbls_res_fixa[key] = fixa_lbl

            dano_lbl = ctk.CTkLabel(res_table, text="0", width=55, font=ctk.CTkFont(size=10, weight="bold"), text_color=col, anchor="center")
            dano_lbl.grid(row=row_idx, column=3, padx=2, pady=1)
            self.lbls_danos[key] = dano_lbl

        # 3. Bônus de Panóplias Ativas (Sets)
        self.sets_card = ctk.CTkFrame(self, fg_color=("#F3F4F6", "#21222C"), corner_radius=8)
        self.sets_card.pack(fill="both", expand=True, padx=8, pady=4)

        ctk.CTkLabel(
            self.sets_card,
            text="👑 Bônus de Conjunto Ativo",
            font=ctk.CTkFont(size=12, weight="bold")
        ).pack(anchor="w", padx=10, pady=(6, 4))

        self.sets_scroll = ctk.CTkScrollableFrame(self.sets_card, height=130, fg_color="transparent")
        self.sets_scroll.pack(fill="both", expand=True, padx=8, pady=(0, 6))

        self.lbl_empty_sets = ctk.CTkLabel(self.sets_scroll, text="Nenhum conjunto ativo (equipe 2+ itens do mesmo set).", text_color="gray", font=ctk.CTkFont(size=11))
        self.lbl_empty_sets.pack(pady=20)

    def update_stats(self, stats: Dict[str, Any]):
        # Atualiza Economia do Set
        craft_cost = stats.get("total_craft_cost", 0.0)
        shop_cost = stats.get("total_shop_cost", 0.0)
        savings = stats.get("total_savings", shop_cost - craft_cost)
        savings_pct = stats.get("savings_pct", 0.0)

        self.lbl_craft_cost.configure(text=f"{craft_cost:,.0f} K")
        self.lbl_shop_cost.configure(text=f"{shop_cost:,.0f} K" if shop_cost > 0 else "Sem cotação")

        if shop_cost > 0:
            if savings >= 0:
                self.lbl_savings.configure(
                    text=f"+{savings:,.0f} K (+{savings_pct:.1f}%)",
                    text_color="#10B981"
                )
            else:
                self.lbl_savings.configure(
                    text=f"{savings:,.0f} K ({savings_pct:.1f}%)",
                    text_color="#EF4444"
                )
        else:
            self.lbl_savings.configure(text="--", text_color="#9CA3AF")

        # Atualiza Resistências e Danos
        for elem in ["neutro", "terra", "fogo", "agua", "ar"]:
            pct_val = stats.get(f"res_{elem}_pct", 0)
            fix_val = stats.get(f"res_{elem}_fixa", 0)
            dano_val = stats.get(f"dano_{elem}", 0)

            # Cor de alerta se atingir o teto de 50%
            color = "#10B981" if pct_val >= 50 else ("#3B82F6" if pct_val > 0 else ("#EF4444" if pct_val < 0 else "#9CA3AF"))
            if elem in self.lbls_res_pct:
                self.lbls_res_pct[elem].configure(text=f"{pct_val}%", text_color=color)
            if elem in self.lbls_res_fixa:
                self.lbls_res_fixa[elem].configure(text=str(fix_val))
            if elem in self.lbls_danos:
                self.lbls_danos[elem].configure(text=str(dano_val))

        # Atualiza Lista de Panóplias Ativas
        for w in self.sets_scroll.winfo_children():
            w.destroy()

        set_bonuses: List[SetBonusInfo] = stats.get("set_bonuses", [])
        if not set_bonuses:
            lbl = ctk.CTkLabel(self.sets_scroll, text="Nenhum conjunto ativo (equipe 2+ itens do mesmo set).", text_color="gray", font=ctk.CTkFont(size=11))
            lbl.pack(pady=20)
            return

        for sb in set_bonuses:
            f = ctk.CTkFrame(self.sets_scroll, fg_color=("#E5E7EB", "#282A36"), corner_radius=6)
            f.pack(fill="x", pady=2, padx=2)

            top_row = ctk.CTkFrame(f, fg_color="transparent")
            top_row.pack(fill="x", padx=6, pady=(4, 2))

            ctk.CTkLabel(
                top_row,
                text=f"{sb.set_name}",
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=("#4F46E5", "#BD93F9")
            ).pack(side="left")

            ctk.CTkLabel(
                top_row,
                text=f"{sb.equipped_count}/{sb.total_items_in_set} itens",
                font=ctk.CTkFont(size=10),
                text_color="gray"
            ).pack(side="right")

            # Lista resumida de bônus
            bonus_texts = [st.display_text for st in sb.bonus_stats]
            ctk.CTkLabel(
                f,
                text=" • ".join(bonus_texts) if bonus_texts else "Sem bônus para esta contagem",
                font=ctk.CTkFont(size=10),
                wraplength=220,
                justify="left",
                text_color="#10B981"
            ).pack(anchor="w", padx=6, pady=(0, 4))
