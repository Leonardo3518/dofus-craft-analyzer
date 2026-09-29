"""
craft_analyzer/ui/stuff/item_picker_modal.py
Janela modal flutuante para busca e seleção de itens filtrados por slot de equipamento.
"""

from typing import Callable, Optional, Dict, Any, List
import customtkinter as ctk

from craft_analyzer.stuff.engine import StuffEngine
from craft_analyzer.stuff.models import SlotId, SLOT_DEFINITIONS
from craft_analyzer.ui.image_manager import ImageManager
from craft_analyzer.ui.components.item_tooltip import ItemTooltip


class ItemPickerModal(ctk.CTkToplevel):
    def __init__(
        self,
        master,
        slot_id: SlotId,
        engine: StuffEngine,
        on_select: Callable[[SlotId, Optional[int]], None],
        current_item_id: Optional[int] = None,
        servidor: str = "Draconiros"
    ):
        super().__init__(master)
        self.slot_id = slot_id
        self.engine = engine
        self.on_select = on_select
        self.current_item_id = current_item_id
        self.servidor = servidor
        self.image_manager = ImageManager.get_instance()
        self._search_timer = None

        slot_name = SLOT_DEFINITIONS[slot_id]["name"]
        self.title(f"Selecionar Equipamento - {slot_name}")
        self.geometry("640x700")
        self.minsize(580, 500)
        self.transient(master)
        self.grab_set()

        self._last_search_query = None
        self._build_ui()
        self._load_items()

    def _build_ui(self):
        slot_def = SLOT_DEFINITIONS[self.slot_id]

        # Cabeçalho
        top_frame = ctk.CTkFrame(self, fg_color=("#E5E7EB", "#181825"), height=60, corner_radius=0)
        top_frame.pack(fill="x", side="top")

        lbl_title = ctk.CTkLabel(
            top_frame,
            text=f"{slot_def['icon_symbol']} Equipar: {slot_def['name']}",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        lbl_title.pack(side="left", padx=16, pady=12)

        # Botão de Desequipar
        btn_unequip = ctk.CTkButton(
            top_frame,
            text="❌ Desequipar Slot",
            fg_color="#EF4444",
            hover_color="#DC2626",
            width=130,
            height=30,
            command=self._handle_unequip
        )
        btn_unequip.pack(side="right", padx=16, pady=12)

        # Barra de Pesquisa e Filtros
        filter_bar = ctk.CTkFrame(self, fg_color="transparent")
        filter_bar.pack(fill="x", padx=16, pady=(12, 6))

        self.entry_search = ctk.CTkEntry(
            filter_bar,
            placeholder_text=f"Pesquisar {slot_def['name'].lower()} por nome...",
            height=36
        )
        self.entry_search.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.entry_search.bind("<KeyRelease>", self._on_search_key)

        # Filtro de Nível
        lbl_lvl = ctk.CTkLabel(filter_bar, text="Nível Máx:", font=ctk.CTkFont(size=12))
        lbl_lvl.pack(side="left", padx=(0, 5))

        self.combo_lvl = ctk.CTkOptionMenu(
            filter_bar,
            values=["200", "190", "150", "100", "50", "Todos"],
            width=90,
            height=36,
            command=lambda v: self._load_items()
        )
        self.combo_lvl.set("200")
        self.combo_lvl.pack(side="left")

        # Container scrollável com resultados
        self.scroll_results = ctk.CTkScrollableFrame(self)
        self.scroll_results.pack(fill="both", expand=True, padx=16, pady=(6, 16))

    def _on_search_key(self, event):
        if self._search_timer:
            self.after_cancel(self._search_timer)
        self._search_timer = self.after(160, self._load_items)

    def _load_items(self):
        query = self.entry_search.get().strip()
        lvl_choice = self.combo_lvl.get()
        cache_key = (query, lvl_choice)
        if cache_key == self._last_search_query:
            return
        self._last_search_query = cache_key

        for w in self.scroll_results.winfo_children():
            w.destroy()

        max_lvl = 200 if lvl_choice == "Todos" else int(lvl_choice)

        items = self.engine.get_items_for_slot(
            slot_id=self.slot_id,
            query=query,
            min_lvl=1,
            max_lvl=max_lvl,
            limit=25
        )

        if not items:
            lbl_empty = ctk.CTkLabel(
                self.scroll_results,
                text="Nenhum equipamento encontrado para este slot.",
                text_color="gray",
                font=ctk.CTkFont(size=13)
            )
            lbl_empty.pack(pady=40)
            return

        item_ids = [it["id"] for it in items]
        hdv_prices = self.engine.repository.get_items_hdv_prices(item_ids, servidor=self.servidor)

        for it in items:
            shop_price = hdv_prices.get(it["id"], 0.0)
            self._render_item_card(it, shop_price)

    def _render_item_card(self, it: Dict[str, Any], shop_price: float = 0.0):
        item_id = it["id"]
        nome = it["nome"]
        nivel = it["nivel"]
        tipo_nome = it["tipo_nome"]

        # Prévia rápida de atributos pré-computada em memória
        stats_preview = it.get("stats_preview", "")
        if not stats_preview:
            details = self.engine.load_item(item_id)
            if details and details.stats:
                top_stats = [st.display_text for st in details.stats[:4]]
                stats_preview = " • ".join(top_stats)
        else:
            details = None

        is_current = (item_id == self.current_item_id)
        bg_col = ("#DBEAFE", "#2E3440") if is_current else ("#F3F4F6", "#21222C")
        border_col = "#3B82F6" if is_current else ("#E5E7EB", "#2B2D42")

        card = ctk.CTkFrame(
            self.scroll_results,
            fg_color=bg_col,
            corner_radius=8,
            border_width=1,
            border_color=border_col,
            height=54
        )
        card.pack(fill="x", pady=3, padx=2)
        card.pack_propagate(False)

        # Ícone fixo 36x36
        icon = self.image_manager.get_image(item_id, size=(36, 36), item_name=nome)
        lbl_icon = ctk.CTkLabel(card, text="", image=icon, width=44, height=44)
        lbl_icon.pack(side="left", padx=8)

        # Informações de texto
        text_frame = ctk.CTkFrame(card, fg_color="transparent")
        text_frame.pack(side="left", fill="both", expand=True, pady=4)

        top_line = ctk.CTkFrame(text_frame, fg_color="transparent")
        top_line.pack(fill="x")

        lbl_name = ctk.CTkLabel(
            top_line,
            text=nome,
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w"
        )
        lbl_name.pack(side="left")

        price_tag = f" • 🏷️ {shop_price:,.0f} K" if shop_price > 0 else ""
        lbl_lvl = ctk.CTkLabel(
            top_line,
            text=f"Nv. {nivel} • {tipo_nome}{price_tag}",
            font=ctk.CTkFont(size=11),
            text_color="#60A5FA" if shop_price > 0 else "#9CA3AF"
        )
        lbl_lvl.pack(side="right", padx=10)

        # Linha de prévia de atributos
        lbl_stats = ctk.CTkLabel(
            text_frame,
            text=stats_preview or "Sem atributos mapeados",
            font=ctk.CTkFont(size=11),
            text_color="#10B981" if stats_preview else "gray",
            anchor="w"
        )
        lbl_stats.pack(fill="x")

        # Handlers de clique para equipar e hover tooltip
        def on_click(e=None):
            ItemTooltip.get_instance().hide()
            self.on_select(self.slot_id, item_id)
            self.destroy()

        def on_enter(e, c=card):
            c.configure(fg_color=("#E5E7EB", "#3D405B"))
            ItemTooltip.get_instance(self.engine).schedule_show(e, c, details or item_id)

        def on_leave(e, c=card, b=bg_col):
            c.configure(fg_color=b)
            ItemTooltip.get_instance().hide()

        for widget in [card, lbl_icon, text_frame, top_line, lbl_name, lbl_lvl, lbl_stats]:
            widget.bind("<Button-1>", on_click)
            widget.bind("<Enter>", on_enter)
            widget.bind("<Leave>", on_leave)

    def _handle_unequip(self):
        ItemTooltip.get_instance().hide()
        self.on_select(self.slot_id, None)
        self.destroy()

    def destroy(self):
        ItemTooltip.get_instance().hide()
        super().destroy()
