"""
craft_analyzer/ui/components/search_view.py
Componente de pesquisa de itens por Nome com filtros, exibição garantida de ícones e seleção suave sem piscar.
"""

from typing import Callable, List, Dict, Any, Optional
import customtkinter as ctk

from craft_analyzer.database.repository import CraftRepository
from craft_analyzer.ui.image_manager import ImageManager
from craft_analyzer.ui.components.item_tooltip import ItemTooltip


class SearchView(ctk.CTkFrame):
    def __init__(
        self,
        master,
        repository: CraftRepository,
        on_select_item: Callable[[int], None],
        **kwargs
    ):
        super().__init__(master, **kwargs)
        self.repository = repository
        self.on_select_item = on_select_item
        self.image_manager = ImageManager.get_instance()
        self._search_timer = None
        self._selected_item_id: Optional[int] = None
        self._cards_by_id: Dict[int, ctk.CTkFrame] = {}

        self._build_ui()

    def _build_ui(self):
        # Título da seção
        self.label_title = ctk.CTkLabel(
            self,
            text="🔍 Pesquisa de Equipamentos e Itens",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.label_title.pack(anchor="w", padx=10, pady=(10, 5))

        # Campo de entrada de busca
        self.entry_search = ctk.CTkEntry(
            self,
            placeholder_text="Digite o nome do item (ex: Chapéu, Botas, Espada)...",
            height=35
        )
        self.entry_search.pack(fill="x", padx=10, pady=(0, 5))
        self.entry_search.bind("<KeyRelease>", self._on_key_release)

        # Filtro: apenas itens com receita
        self.var_only_craft = ctk.BooleanVar(value=True)
        self.chk_craft = ctk.CTkCheckBox(
            self,
            text="Apenas com Receita de Artesanato",
            variable=self.var_only_craft,
            command=self._trigger_search
        )
        self.chk_craft.pack(anchor="w", padx=10, pady=(0, 10))

        # Lista de resultados com rolagem
        self.results_frame = ctk.CTkScrollableFrame(self)
        self.results_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Status inicial
        self.lbl_status = ctk.CTkLabel(
            self.results_frame,
            text="Digite ao menos 2 caracteres para pesquisar...",
            text_color="gray"
        )
        self.lbl_status.pack(pady=30)

    def _on_key_release(self, event):
        # Debounce de 250ms
        if self._search_timer:
            self.after_cancel(self._search_timer)
        self._search_timer = self.after(250, self._trigger_search)

    def _trigger_search(self):
        query = self.entry_search.get().strip()
        if len(query) < 2 and not query.isdigit():
            self._clear_results("Digite ao menos 2 caracteres para pesquisar...")
            return

        items = self.repository.search_items(
            query_str=query,
            only_craftable=self.var_only_craft.get(),
            limit=50
        )
        self._render_results(items)

    def _clear_results(self, message: str = ""):
        self._cards_by_id.clear()
        for widget in self.results_frame.winfo_children():
            widget.destroy()
        if message:
            lbl = ctk.CTkLabel(self.results_frame, text=message, text_color="gray")
            lbl.pack(pady=30)

    def _render_results(self, items: List[Dict[str, Any]]):
        self._clear_results()
        if not items:
            self._clear_results("Nenhum item encontrado com os critérios atuais.")
            return

        for item in items:
            item_id = item["id"]
            nome = item["nome"]
            nivel = item["nivel"]
            tipo = item["tipo_nome"] or ""

            # Card horizontal estável com altura ideal para evitar corte de texto
            card = ctk.CTkFrame(
                self.results_frame,
                fg_color=("#F3F4F6", "#21222C"),
                corner_radius=6,
                height=48,
                border_width=1,
                border_color=("#E5E7EB", "#2B2D42")
            )
            card.pack(fill="x", pady=2, padx=2)
            card.pack_propagate(False)

            self._cards_by_id[item_id] = card

            # Ícone fixo 30x30 centralizado
            icon = self.image_manager.get_image(item_id, size=(30, 30), item_name=nome)
            lbl_icon = ctk.CTkLabel(
                card,
                text="",
                image=icon,
                width=32,
                height=32
            )
            lbl_icon.pack(side="left", padx=(6, 8))

            # Texto do Item (Nome + Nível) com enquadramento perfeito
            text_container = ctk.CTkFrame(card, fg_color="transparent")
            text_container.pack(side="left", fill="both", expand=True, pady=4)

            lbl_name = ctk.CTkLabel(
                text_container,
                text=f"{nome}",
                font=ctk.CTkFont(size=12, weight="bold"),
                anchor="w",
                text_color=("#111827", "#F8F8F2"),
                height=18
            )
            lbl_name.pack(fill="x", pady=(0, 1))

            lbl_sub = ctk.CTkLabel(
                text_container,
                text=f"Nv. {nivel} • {tipo}",
                font=ctk.CTkFont(size=10),
                anchor="w",
                text_color="#9CA3AF",
                height=14
            )
            lbl_sub.pack(fill="x", pady=(0, 0))

            # Handlers de clique e hover para todos os elementos do card
            elements = [card, lbl_icon, text_container, lbl_name, lbl_sub]
            for elem in elements:
                elem.bind("<Button-1>", lambda e, i=item_id: self._handle_click(i))
                elem.bind("<Enter>", lambda e, c=card, i=item_id: self._on_enter(c, i))
                elem.bind("<Leave>", lambda e, c=card, i=item_id: self._on_leave(c, i))

        # Restaura destaque se o item previamente selecionado estiver na lista
        if self._selected_item_id and self._selected_item_id in self._cards_by_id:
            self._set_card_highlight(self._cards_by_id[self._selected_item_id], True)

    def _handle_click(self, item_id: int):
        ItemTooltip.get_instance().hide()
        # Atualiza apenas a borda/destaque visual dos cards sem recriar ou piscar a lista
        if self._selected_item_id and self._selected_item_id in self._cards_by_id:
            self._set_card_highlight(self._cards_by_id[self._selected_item_id], False)

        self._selected_item_id = item_id
        if item_id in self._cards_by_id:
            self._set_card_highlight(self._cards_by_id[item_id], True)

        self.on_select_item(item_id)

    def _set_card_highlight(self, card: ctk.CTkFrame, selected: bool):
        if selected:
            card.configure(
                fg_color=("#DBEAFE", "#2E3440"),
                border_color="#3B82F6",
                border_width=2
            )
        else:
            card.configure(
                fg_color=("#F3F4F6", "#21222C"),
                border_color=("#E5E7EB", "#2B2D42"),
                border_width=1
            )

    def _on_enter(self, card: ctk.CTkFrame, item_id: int):
        if item_id != self._selected_item_id:
            card.configure(fg_color=("#E5E7EB", "#282A36"))
        ItemTooltip.get_instance().schedule_show(None, card, item_id)

    def _on_leave(self, card: ctk.CTkFrame, item_id: int):
        if item_id != self._selected_item_id:
            card.configure(fg_color=("#F3F4F6", "#21222C"))
        ItemTooltip.get_instance().hide()
