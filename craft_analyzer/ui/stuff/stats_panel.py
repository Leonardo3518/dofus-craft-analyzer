"""
craft_analyzer/ui/stuff/stats_panel.py
Painel de atributos completos do personagem (Primários, Características Base/Scroll, Secundários, Resistências e Danos).
"""

from typing import Callable, Dict, Any
import customtkinter as ctk

from craft_analyzer.stuff.models import CharacterBuild


class StatsPanel(ctk.CTkFrame):
    def __init__(
        self,
        master,
        on_build_change: Callable[[], None],
        **kwargs
    ):
        super().__init__(master, **kwargs)
        self.on_build_change = on_build_change
        self.build = CharacterBuild(level=200)

        # Entradas de Base e Pergaminho
        self.entries_base: Dict[str, ctk.CTkEntry] = {}
        self.entries_parch: Dict[str, ctk.CTkEntry] = {}
        self.lbls_total_elem: Dict[str, ctk.CTkLabel] = {}

        # Labels de Métricas Primárias
        self.lbl_pv_val: Optional[ctk.CTkLabel] = None
        self.lbl_pa_val: Optional[ctk.CTkLabel] = None
        self.lbl_pm_val: Optional[ctk.CTkLabel] = None
        self.lbl_alcance_val: Optional[ctk.CTkLabel] = None
        self.lbl_ini_val: Optional[ctk.CTkLabel] = None
        self.lbl_invoc_val: Optional[ctk.CTkLabel] = None

        # Labels Secundárias
        self.lbls_secondary: Dict[str, ctk.CTkLabel] = {}

        self._build_ui()

    def _build_ui(self):
        # 1. Badges Principais no Topo (Estilo DofusBook: Coração, Estrela, Diamante, Olho, Mascote)
        top_badges_frame = ctk.CTkFrame(self, fg_color=("#E5E7EB", "#181825"), corner_radius=8)
        top_badges_frame.pack(fill="x", padx=8, pady=(8, 6))

        badges_bar = ctk.CTkFrame(top_badges_frame, fg_color="transparent")
        badges_bar.pack(padx=4, pady=6)

        # Badges Visuais Oficiais
        from craft_analyzer.ui.components.dofus_badges import get_badge_image

        self.lbl_badge_pv = ctk.CTkLabel(badges_bar, text="", image=get_badge_image("pv", 1050))
        self.lbl_badge_pv.pack(side="left", padx=2)

        self.lbl_badge_pa = ctk.CTkLabel(badges_bar, text="", image=get_badge_image("pa", 7))
        self.lbl_badge_pa.pack(side="left", padx=2)

        self.lbl_badge_pm = ctk.CTkLabel(badges_bar, text="", image=get_badge_image("pm", 3))
        self.lbl_badge_pm.pack(side="left", padx=2)

        self.lbl_badge_al = ctk.CTkLabel(badges_bar, text="", image=get_badge_image("al", 0))
        self.lbl_badge_al.pack(side="left", padx=2)

        self.lbl_badge_inv = ctk.CTkLabel(badges_bar, text="", image=get_badge_image("inv", 1))
        self.lbl_badge_inv.pack(side="left", padx=2)

        # 2. Tabela de Características Base & Pergaminho (Scroll)
        charac_frame = ctk.CTkFrame(self, fg_color=("#F3F4F6", "#21222C"), corner_radius=8)
        charac_frame.pack(fill="x", padx=8, pady=4)

        lbl_sec_title = ctk.CTkLabel(
            charac_frame,
            text="📊 Atributos & Pergaminhos (Base / Scroll)",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        lbl_sec_title.pack(anchor="w", padx=10, pady=(6, 4))

        # Cabeçalho da tabela
        h_frame = ctk.CTkFrame(charac_frame, fg_color="transparent")
        h_frame.pack(fill="x", padx=8, pady=(0, 2))

        ctk.CTkLabel(h_frame, text="Elemento", width=85, anchor="w", font=ctk.CTkFont(size=10, weight="bold")).pack(side="left")
        ctk.CTkLabel(h_frame, text="Base", width=50, anchor="center", font=ctk.CTkFont(size=10, weight="bold")).pack(side="left", padx=2)
        ctk.CTkLabel(h_frame, text="Scroll", width=50, anchor="center", font=ctk.CTkFont(size=10, weight="bold")).pack(side="left", padx=2)
        ctk.CTkLabel(h_frame, text="Total", width=60, anchor="center", font=ctk.CTkFont(size=10, weight="bold")).pack(side="left", padx=2)

        elements = [
            ("vitalidade", "❤️ Vitalidade", "base_vitality", "parchment_vitality"),
            ("forca", "🪨 Força", "base_strength", "parchment_strength"),
            ("inteligencia", "🔥 Inteligência", "base_intelligence", "parchment_intelligence"),
            ("sorte", "💧 Sorte", "base_chance", "parchment_chance"),
            ("agilidade", "🌿 Agilidade", "base_agility", "parchment_agility"),
            ("sabedoria", "🔮 Sabedoria", "base_wisdom", "parchment_wisdom"),
        ]

        for key, name, base_attr, parch_attr in elements:
            row = ctk.CTkFrame(charac_frame, fg_color="transparent", height=26)
            row.pack(fill="x", padx=8, pady=1)

            lbl_elem = ctk.CTkLabel(row, text=name, width=85, anchor="w", font=ctk.CTkFont(size=11))
            lbl_elem.pack(side="left")

            entry_b = ctk.CTkEntry(row, width=50, height=22, font=ctk.CTkFont(size=11))
            entry_b.insert(0, str(getattr(self.build, base_attr)))
            entry_b.pack(side="left", padx=2)
            entry_b.bind("<FocusOut>", lambda e, a=base_attr, ent=entry_b: self._handle_input(a, ent))
            entry_b.bind("<Return>", lambda e, a=base_attr, ent=entry_b: self._handle_input(a, ent))
            self.entries_base[key] = entry_b

            entry_p = ctk.CTkEntry(row, width=50, height=22, font=ctk.CTkFont(size=11))
            entry_p.insert(0, str(getattr(self.build, parch_attr)))
            entry_p.pack(side="left", padx=2)
            entry_p.bind("<FocusOut>", lambda e, a=parch_attr, ent=entry_p: self._handle_input(a, ent))
            entry_p.bind("<Return>", lambda e, a=parch_attr, ent=entry_p: self._handle_input(a, ent))
            self.entries_parch[key] = entry_p

            lbl_tot = ctk.CTkLabel(row, text="0", width=60, font=ctk.CTkFont(size=11, weight="bold"), text_color="#10B981")
            lbl_tot.pack(side="left", padx=2)
            self.lbls_total_elem[key] = lbl_tot

        # 3. Características Secundárias
        sec_frame = ctk.CTkFrame(self, fg_color=("#F3F4F6", "#21222C"), corner_radius=8)
        sec_frame.pack(fill="x", padx=8, pady=4)

        ctk.CTkLabel(
            sec_frame,
            text="⚡ Estatísticas Secundárias & Combate",
            font=ctk.CTkFont(size=12, weight="bold")
        ).pack(anchor="w", padx=10, pady=(6, 4))

        sec_grid = ctk.CTkFrame(sec_frame, fg_color="transparent")
        sec_grid.pack(fill="x", padx=8, pady=(0, 6))

        sec_fields = [
            ("critico", "🎯 % Crítico", "0%"),
            ("potencia", "⚡ Potência", "0"),
            ("prospeccao", "🔍 Prospecção", "100"),
            ("cura", "💚 Cura", "0"),
            ("iniciativa", "⚔️ Iniciativa", "0"),
            ("trava", "🧲 Trava", "0"),
            ("fuga", "💨 Fuga", "0"),
            ("esquiva_pa", "🛡️ Esquiva PA", "0"),
            ("esquiva_pm", "🛡️ Esquiva PM", "0"),
            ("retirada_pa", "🏹 Retirada PA", "0"),
            ("retirada_pm", "🏹 Retirada PM", "0"),
        ]

        for i, (k, label, default) in enumerate(sec_fields):
            r = i // 2
            c = i % 2
            f = ctk.CTkFrame(sec_grid, fg_color="transparent")
            f.grid(row=r, column=c, sticky="w", padx=4, pady=1)

            ctk.CTkLabel(f, text=label, width=95, anchor="w", font=ctk.CTkFont(size=10)).pack(side="left")
            val_lbl = ctk.CTkLabel(f, text=default, width=35, anchor="e", font=ctk.CTkFont(size=10, weight="bold"))
            val_lbl.pack(side="left")
            self.lbls_secondary[k] = val_lbl

    def _create_badge(self, parent, label: str, value: str, color: str, col: int) -> ctk.CTkLabel:
        b_frame = ctk.CTkFrame(parent, fg_color=color, corner_radius=6, height=44, width=54)
        b_frame.grid(row=0, column=col, padx=3, pady=2)
        b_frame.pack_propagate(False)

        ctk.CTkLabel(b_frame, text=label, font=ctk.CTkFont(size=9, weight="bold"), text_color="#FFFFFF").pack(pady=(2, 0))
        val_lbl = ctk.CTkLabel(b_frame, text=value, font=ctk.CTkFont(size=13, weight="bold"), text_color="#FFFFFF")
        val_lbl.pack()
        return val_lbl

    def _handle_input(self, attr_name: str, entry: ctk.CTkEntry):
        val = entry.get().strip()
        num = int(val) if val.isdigit() else 0
        setattr(self.build, attr_name, num)
        self.on_build_change()

    def update_stats(self, stats: Dict[str, Any]):
        # Atualiza Badges Visuais Oficiais
        from craft_analyzer.ui.components.dofus_badges import get_badge_image

        if hasattr(self, "lbl_badge_pv") and self.lbl_badge_pv:
            self.lbl_badge_pv.configure(image=get_badge_image("pv", stats.get("pv", 0)))
        if hasattr(self, "lbl_badge_pa") and self.lbl_badge_pa:
            self.lbl_badge_pa.configure(image=get_badge_image("pa", stats.get("pa", 0)))
        if hasattr(self, "lbl_badge_pm") and self.lbl_badge_pm:
            self.lbl_badge_pm.configure(image=get_badge_image("pm", stats.get("pm", 0)))
        if hasattr(self, "lbl_badge_al") and self.lbl_badge_al:
            self.lbl_badge_al.configure(image=get_badge_image("al", stats.get("alcance", 0)))
        if hasattr(self, "lbl_badge_inv") and self.lbl_badge_inv:
            self.lbl_badge_inv.configure(image=get_badge_image("inv", stats.get("invocacao", 0)))

        # Atualiza Totais das Características
        for key in ["vitalidade", "forca", "inteligencia", "sorte", "agilidade", "sabedoria"]:
            if key in self.lbls_total_elem:
                self.lbls_total_elem[key].configure(text=str(stats.get(key, 0)))

        # Atualiza Secundárias
        for key, lbl in self.lbls_secondary.items():
            if key == "critico":
                lbl.configure(text=f"{stats.get('critico', 0)}%")
            else:
                lbl.configure(text=str(stats.get(key, 0)))

    def sync_inputs_from_build(self):
        """Sincroniza os campos de texto com os valores atuais de self.build."""
        attr_map = [
            ("vitalidade", "base_vitality", "parchment_vitality"),
            ("forca", "base_strength", "parchment_strength"),
            ("inteligencia", "base_intelligence", "parchment_intelligence"),
            ("sorte", "base_chance", "parchment_chance"),
            ("agilidade", "base_agility", "parchment_agility"),
            ("sabedoria", "base_wisdom", "parchment_wisdom"),
        ]
        for key, base_attr, parch_attr in attr_map:
            if key in self.entries_base:
                self.entries_base[key].delete(0, "end")
                self.entries_base[key].insert(0, str(getattr(self.build, base_attr, 0)))
            if key in self.entries_parch:
                self.entries_parch[key].delete(0, "end")
                self.entries_parch[key].insert(0, str(getattr(self.build, parch_attr, 0)))
