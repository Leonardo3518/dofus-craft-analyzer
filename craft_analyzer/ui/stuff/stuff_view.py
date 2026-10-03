"""
craft_analyzer/ui/stuff/stuff_view.py
Visualização principal do Stuff Creator: disposição de slots ao redor do personagem,
badges de PA/PM/PV/AL/Inv no topo do avatar (estilo DofusBook), seleção de classe clicável,
botões de exclusão rápida (X) e martelo de Forjamagia/Exomagia (🔨).
"""

from pathlib import Path
from tkinter import messagebox, simpledialog
from typing import Dict, Optional, Any
from PIL import Image
import customtkinter as ctk

from craft_analyzer.config import DATA_DIR
from craft_analyzer.stuff.engine import StuffEngine
from craft_analyzer.stuff.models import SlotId, CharacterBuild, EquippedItem, SLOT_DEFINITIONS
from craft_analyzer.ui.stuff.slot_widget import SlotWidget
from craft_analyzer.ui.stuff.stats_panel import StatsPanel
from craft_analyzer.ui.stuff.resistances_panel import ResistancesPanel
from craft_analyzer.ui.stuff.item_picker_modal import ItemPickerModal
from craft_analyzer.ui.stuff.smithmagic_modal import SmithmagicModal
from craft_analyzer.ui.stuff.class_picker_modal import ClassPickerModal, CLASSES_DOFUS
from craft_analyzer.ui.image_manager import ImageManager


class StuffView(ctk.CTkFrame):
    def __init__(
        self,
        master,
        engine: StuffEngine,
        current_server: str = "Draconiros",
        **kwargs
    ):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.engine = engine
        self.current_server = current_server
        self.image_manager = ImageManager.get_instance()
        self.classes_dir = DATA_DIR / "dofusdb-export-20260915-210900" / "16-media" / "classes"

        self.current_class_id: int = 9  # Padrão: Crâ (conforme referência)
        self.current_class_name: str = "Crâ"
        self._class_img_ref: Optional[ctk.CTkImage] = None

        self.build = CharacterBuild(level=200)
        self.slot_widgets: Dict[SlotId, SlotWidget] = {}
        self.active_item_detail: Optional[EquippedItem] = None

        self._build_ui()
        self._update_class_avatar()
        self._refresh_saved_builds_menu()
        self.recalculate()

    def set_server(self, server_name: str):
        self.current_server = server_name
        self.recalculate()

    def _build_ui(self):
        # 1. Coluna Esquerda: Estatísticas e Atributos Base/Scroll (320px)
        self.stats_panel = StatsPanel(
            self,
            on_build_change=self.recalculate,
            width=320
        )
        self.stats_panel.pack(side="left", fill="y", padx=(0, 8))
        self.stats_panel.pack_propagate(False)

        # 2. Coluna Direita: Resistências, Danos e Bônus de Conjunto Ativo (310px) - PACK ANTES DO CENTRO!
        self.resistances_panel = ResistancesPanel(self, width=310)
        self.resistances_panel.pack(side="right", fill="y")
        self.resistances_panel.pack_propagate(False)

        # 3. Coluna Central: Boneco do Personagem e Slots (Expansível) - PACK DEPOIS!
        center_col = ctk.CTkFrame(self, fg_color="transparent")
        center_col.pack(side="left", fill="both", expand=True, padx=(0, 8))

        # Barra Superior do Centro: Nível e Ações
        top_actions = ctk.CTkFrame(center_col, fg_color=("#E5E7EB", "#181825"), height=42, corner_radius=8)
        top_actions.pack(fill="x", pady=(0, 6))

        lbl_lvl = ctk.CTkLabel(top_actions, text="🎖️ Nível:", font=ctk.CTkFont(size=12, weight="bold"))
        lbl_lvl.pack(side="left", padx=(12, 6), pady=6)

        self.entry_level = ctk.CTkEntry(top_actions, width=55, height=28)
        self.entry_level.insert(0, "200")
        self.entry_level.pack(side="left", pady=6)
        self.entry_level.bind("<Return>", self._handle_level_change)
        self.entry_level.bind("<FocusOut>", self._handle_level_change)

        # Botão Copiar Lista de Compras do Set Completo
        self.btn_copy_build_list = ctk.CTkButton(
            top_actions,
            text="📋 Copiar Lista do Set",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#3B82F6",
            hover_color="#2563EB",
            height=28,
            command=self._handle_copy_build_list
        )
        self.btn_copy_build_list.pack(side="left", padx=(10, 4), pady=6)

        # Salvar Build
        self.btn_save_build = ctk.CTkButton(
            top_actions,
            text="💾 Salvar",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#059669",
            hover_color="#047857",
            width=70,
            height=28,
            command=self._handle_save_build
        )
        self.btn_save_build.pack(side="left", padx=4, pady=6)

        # Menu de Builds Salvas (Carregar)
        self.combo_saved_builds = ctk.CTkOptionMenu(
            top_actions,
            values=["Minhas Builds..."],
            height=28,
            width=140,
            command=self._handle_load_build
        )
        self.combo_saved_builds.set("Minhas Builds...")
        self.combo_saved_builds.pack(side="left", padx=4, pady=6)

        btn_clear = ctk.CTkButton(
            top_actions,
            text="🗑️ Limpar Build",
            fg_color="#EF4444",
            hover_color="#DC2626",
            width=110,
            height=28,
            command=self._handle_clear_build
        )
        btn_clear.pack(side="right", padx=12, pady=6)

        # Card de Equipamentos com o Avatar ao Centro
        doll_card = ctk.CTkFrame(center_col, fg_color=("#F3F4F6", "#21222C"), corner_radius=8)
        doll_card.pack(fill="x", pady=(0, 6))

        # Container interno para os slots e avatar
        doll_inner = ctk.CTkFrame(doll_card, fg_color="transparent")
        doll_inner.pack(padx=12, pady=(12, 10))

        # Coluna Esquerda de Slots (Amuleto, Anel 1, Anel 2, Arma, Escudo)
        left_slots_frame = ctk.CTkFrame(doll_inner, fg_color="transparent")
        left_slots_frame.grid(row=0, column=0, padx=6, pady=2)

        left_slots = [
            SlotId.AMULET,
            SlotId.RING_1,
            SlotId.RING_2,
            SlotId.WEAPON,
            SlotId.SHIELD,
        ]
        for s_id in left_slots:
            sw = SlotWidget(
                left_slots_frame,
                slot_id=s_id,
                on_click=self._on_slot_click,
                on_unequip=self._on_slot_unequip,
                on_smithmagic=self._on_slot_smithmagic
            )
            sw.pack(pady=3)
            self.slot_widgets[s_id] = sw

        # Centro: Avatar da Classe (CLICÁVEL para trocar de classe!)
        self.avatar_frame = ctk.CTkFrame(
            doll_inner,
            fg_color=("#E5E7EB", "#181825"),
            corner_radius=12,
            width=180,
            height=320,
            border_width=1,
            border_color=("#D1D5DB", "#3D405B")
        )
        self.avatar_frame.grid(row=0, column=1, padx=10, pady=2)
        self.avatar_frame.pack_propagate(False)

        self.lbl_avatar_img = ctk.CTkLabel(self.avatar_frame, text="", width=150, height=150)
        self.lbl_avatar_img.place(relx=0.5, rely=0.42, anchor="center")

        self.lbl_char_title = ctk.CTkLabel(
            self.avatar_frame,
            text=f"{self.current_class_name} (Nv. 200)",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=("#111827", "#F8F8F2")
        )
        self.lbl_char_title.place(relx=0.5, rely=0.76, anchor="center")

        lbl_click_hint = ctk.CTkLabel(
            self.avatar_frame,
            text="Clique para trocar classe 🔄",
            font=ctk.CTkFont(size=10),
            text_color="#9CA3AF"
        )
        lbl_click_hint.place(relx=0.5, rely=0.88, anchor="center")

        # Torna o frame do avatar e seus labels clicáveis
        for w in [self.avatar_frame, self.lbl_avatar_img, self.lbl_char_title, lbl_click_hint]:
            w.bind("<Button-1>", lambda e: self._open_class_picker())
            w.bind("<Enter>", lambda e: self.avatar_frame.configure(border_color="#3B82F6", border_width=2))
            w.bind("<Leave>", lambda e: self.avatar_frame.configure(border_color=("#D1D5DB", "#3D405B"), border_width=1))

        # Coluna Direita de Slots (Chapéu, Capa, Cinto, Botas, Mascote)
        right_slots_frame = ctk.CTkFrame(doll_inner, fg_color="transparent")
        right_slots_frame.grid(row=0, column=2, padx=6, pady=2)

        right_slots = [
            SlotId.HAT,
            SlotId.CLOAK,
            SlotId.BELT,
            SlotId.BOOTS,
            SlotId.PET,
        ]
        for s_id in right_slots:
            sw = SlotWidget(
                right_slots_frame,
                slot_id=s_id,
                on_click=self._on_slot_click,
                on_unequip=self._on_slot_unequip,
                on_smithmagic=self._on_slot_smithmagic
            )
            sw.pack(pady=3)
            self.slot_widgets[s_id] = sw

        # Linha Inferior: 6 Slots de Dofus / Troféus
        dofus_row_frame = ctk.CTkFrame(doll_card, fg_color="transparent")
        dofus_row_frame.pack(pady=(2, 8))

        dofus_slots = [
            SlotId.DOFUS_1,
            SlotId.DOFUS_2,
            SlotId.DOFUS_3,
            SlotId.DOFUS_4,
            SlotId.DOFUS_5,
            SlotId.DOFUS_6,
        ]
        for s_id in dofus_slots:
            sw = SlotWidget(
                dofus_row_frame,
                slot_id=s_id,
                on_click=self._on_slot_click,
                on_unequip=self._on_slot_unequip,
                on_smithmagic=self._on_slot_smithmagic,
                size=52
            )
            sw.pack(side="left", padx=3)
            self.slot_widgets[s_id] = sw

        # Detalhe do Equipamento Selecionado (Inferior Central)
        self.item_detail_card = ctk.CTkFrame(center_col, fg_color=("#F3F4F6", "#21222C"), corner_radius=8, height=120)
        self.item_detail_card.pack(fill="both", expand=True)
        self._build_item_detail_ui()

    def _build_item_detail_ui(self):
        self.detail_top = ctk.CTkFrame(self.item_detail_card, fg_color="transparent")
        self.detail_top.pack(fill="x", padx=10, pady=(6, 2))

        self.lbl_det_icon = ctk.CTkLabel(self.detail_top, text="", width=36, height=36)
        self.lbl_det_icon.pack(side="left", padx=(0, 8))

        self.lbl_det_name = ctk.CTkLabel(
            self.detail_top,
            text="Selecione um slot equipado para ver seus efeitos",
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w"
        )
        self.lbl_det_name.pack(side="left", fill="x", expand=True)

        self.lbl_det_extra = ctk.CTkLabel(
            self.detail_top,
            text="",
            font=ctk.CTkFont(size=11),
            text_color="#9CA3AF"
        )
        self.lbl_det_extra.pack(side="right")

        self.det_scroll = ctk.CTkScrollableFrame(self.item_detail_card, height=65, fg_color="transparent")
        self.det_scroll.pack(fill="both", expand=True, padx=8, pady=(0, 6))

    def _open_class_picker(self):
        ClassPickerModal(
            master=self.winfo_toplevel(),
            current_class_id=self.current_class_id,
            on_select=self._handle_class_selected
        )

    def _handle_class_selected(self, class_id: int, class_name: str):
        self.current_class_id = class_id
        self.current_class_name = class_name
        self.lbl_char_title.configure(text=f"{class_name} (Nv. {self.build.level})")
        self._update_class_avatar()

    def _update_class_avatar(self):
        # Carregar símbolo oficial colorido e nítido (symbol.png)
        img_path = self.classes_dir / str(self.current_class_id) / "symbol.png"
        if not img_path.exists():
            img_path = self.classes_dir / str(self.current_class_id) / "logo.png"

        if img_path.exists():
            try:
                pil_img = Image.open(img_path).convert("RGBA")
                if img_path.name == "logo.png":
                    r_ch, g_ch, b_ch, a_ch = pil_img.split()
                    a_ch = a_ch.point(lambda p: min(255, p * 3))
                    pil_img = Image.merge("RGBA", (r_ch, g_ch, b_ch, a_ch))

                pil_img.thumbnail((120, 120), Image.Resampling.LANCZOS)
                self._class_img_ref = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=pil_img.size)
                self.lbl_avatar_img.configure(image=self._class_img_ref, text="")
                return
            except Exception:
                pass

        # Fallback para banco SQLite compilado (offline para clientes)
        db_class_img = self.image_manager.get_class_image(self.current_class_id)
        if db_class_img:
            try:
                db_class_img.thumbnail((120, 120), Image.Resampling.LANCZOS)
                self._class_img_ref = ctk.CTkImage(light_image=db_class_img, dark_image=db_class_img, size=db_class_img.size)
                self.lbl_avatar_img.configure(image=self._class_img_ref, text="")
                return
            except Exception:
                pass

        self.lbl_avatar_img.configure(image="", text="👤", font=ctk.CTkFont(size=48))

    def _on_slot_click(self, slot_id: SlotId):
        current_it = self.build.equipped.get(slot_id)
        current_id = current_it.item_id if current_it else None

        modal = ItemPickerModal(
            master=self.winfo_toplevel(),
            slot_id=slot_id,
            engine=self.engine,
            on_select=self._handle_item_chosen,
            current_item_id=current_id,
            servidor=self.current_server
        )

        if current_it:
            self._display_item_detail(current_it)

    def _on_slot_unequip(self, slot_id: SlotId):
        self._handle_item_chosen(slot_id, None)

    def _on_slot_smithmagic(self, slot_id: SlotId):
        item = self.build.equipped.get(slot_id)
        if not item:
            return

        SmithmagicModal(
            master=self.winfo_toplevel(),
            item=item,
            on_save=lambda updated: self._on_smithmagic_saved(slot_id, updated)
        )

    def _on_smithmagic_saved(self, slot_id: SlotId, updated_item: EquippedItem):
        self.build.equipped[slot_id] = updated_item
        if slot_id in self.slot_widgets:
            self.slot_widgets[slot_id].set_item(updated_item)
        self._display_item_detail(updated_item)
        self.recalculate()

    def _handle_item_chosen(self, slot_id: SlotId, item_id: Optional[int]):
        if item_id is None:
            self.build.equipped[slot_id] = None
            if slot_id in self.slot_widgets:
                self.slot_widgets[slot_id].set_item(None)
        else:
            equipped = self.engine.load_item(item_id)
            self.build.equipped[slot_id] = equipped
            if slot_id in self.slot_widgets:
                self.slot_widgets[slot_id].set_item(equipped)
            if equipped:
                self._display_item_detail(equipped)

        self.recalculate()

    def _display_item_detail(self, it: EquippedItem):
        self.active_item_detail = it
        icon = self.image_manager.get_image(it.item_id, size=(36, 36), item_name=it.name)
        self.lbl_det_icon.configure(image=icon)
        self.lbl_det_name.configure(text=f"{it.name} (Nv. {it.level})")

        extra_text = it.type_name
        if it.ap_cost > 0:
            extra_text += f" | {it.ap_cost} PA • Alcance {it.range_str} • {it.critical_bonus}% Crítico"

        craft_str = f"{it.craft_cost:,.0f} K" if it.craft_cost > 0 else "N/A"
        shop_str = f"{it.shop_price:,.0f} K" if it.shop_price > 0 else "N/A"
        extra_text += f" | 🔨 Craft: {craft_str} • 🏷️ Loja: {shop_str}"

        self.lbl_det_extra.configure(text=extra_text)

        for w in self.det_scroll.winfo_children():
            w.destroy()

        if not it.stats and not it.exo_pa and not it.exo_pm and not it.exo_alcance:
            ctk.CTkLabel(self.det_scroll, text="Nenhum efeito registrado para este item.", text_color="gray", font=ctk.CTkFont(size=11)).pack(anchor="w")
            return

        grid = ctk.CTkFrame(self.det_scroll, fg_color="transparent")
        grid.pack(fill="x")

        # Exibe linhas de Exo se existirem
        row_idx = 0
        if it.exo_pa > 0:
            ctk.CTkLabel(grid, text="⭐ +1 PA (Exomagia)", font=ctk.CTkFont(size=11, weight="bold"), text_color="#38BDF8").grid(row=row_idx, column=0, sticky="w", padx=6, pady=1)
            row_idx += 1
        if it.exo_pm > 0:
            ctk.CTkLabel(grid, text="👟 +1 PM (Exomagia)", font=ctk.CTkFont(size=11, weight="bold"), text_color="#34D399").grid(row=row_idx, column=0, sticky="w", padx=6, pady=1)
            row_idx += 1
        if it.exo_alcance > 0:
            ctk.CTkLabel(grid, text="👁️ +1 Alcance (Exomagia)", font=ctk.CTkFont(size=11, weight="bold"), text_color="#818CF8").grid(row=row_idx, column=0, sticky="w", padx=6, pady=1)
            row_idx += 1

        for i, st in enumerate(it.stats):
            col = i % 2
            r = row_idx + (i // 2)
            color = "#EF4444" if st.is_negative else ("#F59E0B" if st.is_damage_line else "#10B981")
            val = it.custom_stats.get(st.stat_key, st.max_val)
            txt = f"{val} ({st.label})" if st.is_damage_line else f"{'+' if not st.is_negative else '-'}{val} {st.label}"
            lbl = ctk.CTkLabel(
                grid,
                text=txt,
                font=ctk.CTkFont(size=11),
                text_color=color,
                anchor="w"
            )
            lbl.grid(row=r, column=col, sticky="w", padx=6, pady=1)

    def _handle_level_change(self, event=None):
        val = self.entry_level.get().strip()
        lvl = int(val) if val.isdigit() and 1 <= int(val) <= 200 else 200
        self.build.level = lvl
        self.stats_panel.build.level = lvl
        self.lbl_char_title.configure(text=f"{self.current_class_name} (Nv. {lvl})")
        self.recalculate()

    def _handle_clear_build(self):
        for s_id in self.slot_widgets:
            self.build.equipped[s_id] = None
            self.slot_widgets[s_id].set_item(None)
        for w in self.det_scroll.winfo_children():
            w.destroy()
        self.lbl_det_icon.configure(image="")
        self.lbl_det_name.configure(text="Selecione um slot equipado para ver seus efeitos")
        self.lbl_det_extra.configure(text="")
        self.recalculate()

    def recalculate(self):
        # Sincroniza atributos da build
        self.build.base_vitality = self.stats_panel.build.base_vitality
        self.build.base_strength = self.stats_panel.build.base_strength
        self.build.base_intelligence = self.stats_panel.build.base_intelligence
        self.build.base_chance = self.stats_panel.build.base_chance
        self.build.base_agility = self.stats_panel.build.base_agility
        self.build.base_wisdom = self.stats_panel.build.base_wisdom

        self.build.parchment_vitality = self.stats_panel.build.parchment_vitality
        self.build.parchment_strength = self.stats_panel.build.parchment_strength
        self.build.parchment_intelligence = self.stats_panel.build.parchment_intelligence
        self.build.parchment_chance = self.stats_panel.build.parchment_chance
        self.build.parchment_agility = self.stats_panel.build.parchment_agility
        self.build.parchment_wisdom = self.stats_panel.build.parchment_wisdom

        # Calcula métricas gerais
        stats = self.engine.calculate_build_stats(self.build, servidor=self.current_server)

        # Atualiza painéis
        self.stats_panel.update_stats(stats)
        self.resistances_panel.update_stats(stats)

    def _refresh_saved_builds_menu(self):
        saved = self.engine.list_saved_builds()
        names = [b.get("name") for b in saved if b.get("name")]
        values = ["📁 Minhas Builds..."] + names if names else ["Minhas Builds..."]
        self.combo_saved_builds.configure(values=values)
        self.combo_saved_builds.set("📁 Minhas Builds...")

    def _handle_save_build(self):
        default_name = f"{self.current_class_name} Nv. {self.build.level}"
        name = simpledialog.askstring("Salvar Build", "Digite um nome para a sua build:", initialvalue=default_name, parent=self)
        if not name or not name.strip():
            return
        success = self.engine.save_build(name, self.build, class_name=self.current_class_name)
        if success:
            self._refresh_saved_builds_menu()
            self.combo_saved_builds.set(name.strip())
            messagebox.showinfo("Build Salva", f"✅ Build '{name.strip()}' salva com sucesso!", parent=self)
        else:
            messagebox.showerror("Erro", "Não foi possível salvar a build.", parent=self)

    def _handle_load_build(self, choice: str):
        if not choice or choice in ("📁 Minhas Builds...", "Minhas Builds...", "Nenhuma build salva"):
            return
        try:
            res = self.engine.load_build(choice)
            if not res:
                messagebox.showwarning("Aviso", f"Não foi possível carregar a build '{choice}'.", parent=self)
                return
            loaded_build, class_name = res
            self.build = loaded_build
            self.entry_level.delete(0, "end")
            self.entry_level.insert(0, str(self.build.level))

            # Atualiza classe se especificada
            if class_name:
                for c_id, c_name in CLASSES_DOFUS.items():
                    if c_name.lower() == class_name.lower():
                        self.current_class_id = c_id
                        self.current_class_name = c_name
                        self._update_class_avatar()
                        break

            # Atualiza widgets de slots
            for s_id, sw in self.slot_widgets.items():
                item = self.build.equipped.get(s_id)
                sw.set_item(item)

            # Atualiza painel de atributos
            self.stats_panel.build.level = self.build.level
            self.stats_panel.build.base_vitality = self.build.base_vitality
            self.stats_panel.build.base_strength = self.build.base_strength
            self.stats_panel.build.base_intelligence = self.build.base_intelligence
            self.stats_panel.build.base_chance = self.build.base_chance
            self.stats_panel.build.base_agility = self.build.base_agility
            self.stats_panel.build.base_wisdom = self.build.base_wisdom

            self.stats_panel.build.parchment_vitality = self.build.parchment_vitality
            self.stats_panel.build.parchment_strength = self.build.parchment_strength
            self.stats_panel.build.parchment_intelligence = self.build.parchment_intelligence
            self.stats_panel.build.parchment_chance = self.build.parchment_chance
            self.stats_panel.build.parchment_agility = self.build.parchment_agility
            self.stats_panel.build.parchment_wisdom = self.build.parchment_wisdom
            self.stats_panel.sync_inputs_from_build()

            self.lbl_char_title.configure(text=f"{self.current_class_name} (Nv. {self.build.level})")
            self.combo_saved_builds.set(choice)
            self.recalculate()
            messagebox.showinfo("Build Carregada", f"✅ Build '{choice}' carregada com sucesso!", parent=self)
        except Exception as e:
            import logging
            logging.exception(f"Erro ao carregar build '{choice}': {e}")
            messagebox.showerror("Erro", f"Erro ao carregar a build '{choice}':\n{e}", parent=self)

    def _handle_copy_build_list(self):
        data = self.engine.get_build_shopping_list(self.build, servidor=self.current_server)
        items = data.get("items", [])
        ingredients = data.get("ingredients", [])
        total_craft = data.get("total_craft_cost", 0.0)
        total_shop = data.get("total_shop_cost", 0.0)
        total_savings = data.get("total_savings", 0.0)
        savings_pct = data.get("savings_pct", 0.0)

        if not items:
            messagebox.showinfo("Aviso", "Equipe pelo menos um item na build para gerar a lista de compras.", parent=self)
            return

        lines = [
            f"=== 📋 LISTA DE COMPRAS DO SET: {self.current_class_name} (Nv. {self.build.level}) ===",
            f"Servidor: {self.current_server} | Itens Equipados: {len(items)}",
            "---------------------------------------",
            "EQUIPAMENTOS:"
        ]
        for it in items:
            craft_str = f"Craft: {it['craft_cost']:,.0f} K" if it.get("craft_cost", 0) > 0 else "Craft: N/A"
            shop_str = f"Loja: {it['shop_price']:,.0f} K" if it.get("shop_price", 0) > 0 else "Loja: N/A"
            lines.append(f"• {it['name']} (Nv. {it['level']} {it['type_name']}) [{craft_str} | {shop_str}]")

        lines.append("---------------------------------------")
        if ingredients:
            lines.append(f"TOTAL DE RECURSOS PARA O SET INTEIRO ({len(ingredients)} insumos):")
            curr_cat = None
            for ing in ingredients:
                if ing["categoria"] != curr_cat:
                    curr_cat = ing["categoria"]
                    lines.append(f"\n[{curr_cat}]")
                lines.append(f"• {ing['quantidade']}x {ing['nome']}")
        else:
            lines.append("Nenhuma receita encontrada para os itens equipados.")

        lines.append("---------------------------------------")
        lines.append(f"🔨 Custo Total de Fabricação: {total_craft:,.0f} Kamas")
        if total_shop > 0:
            lines.append(f"🏷️ Preço Total na Loja (HDV): {total_shop:,.0f} Kamas")
            lines.append(f"⚖️ Economia ao Fabricar: {total_savings:+,.0f} Kamas ({savings_pct:+.1f}%)")

        text = "\n".join(lines)
        self.clipboard_clear()
        self.clipboard_append(text)

        orig_text = self.btn_copy_build_list.cget("text")
        self.btn_copy_build_list.configure(text="✅ Lista Copiada!", fg_color="#10B981")
        self.after(2000, lambda: self.btn_copy_build_list.configure(text=orig_text, fg_color="#3B82F6"))
