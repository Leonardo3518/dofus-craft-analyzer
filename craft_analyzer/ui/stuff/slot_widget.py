"""
craft_analyzer/ui/stuff/slot_widget.py
Slot interativo quadrado para equipamentos do personagem com ícone, botões de exclusão (X),
martelinho de Forjamagia/Exo (🔨) e card flutuante de atributos (hover tooltip).
"""

from typing import Callable, Optional
import customtkinter as ctk

from craft_analyzer.stuff.models import SlotId, SLOT_DEFINITIONS, EquippedItem
from craft_analyzer.ui.image_manager import ImageManager
from craft_analyzer.ui.components.item_tooltip import ItemTooltip


class SlotWidget(ctk.CTkFrame):
    def __init__(
        self,
        master,
        slot_id: SlotId,
        on_click: Callable[[SlotId], None],
        on_unequip: Callable[[SlotId], None],
        on_smithmagic: Optional[Callable[[SlotId], None]] = None,
        size: int = 58,
        **kwargs
    ):
        super().__init__(
            master,
            width=size,
            height=size,
            corner_radius=8,
            border_width=1,
            border_color=("#D1D5DB", "#3D405B"),
            fg_color=("#F3F4F6", "#1E1E2E"),
            **kwargs
        )
        self.pack_propagate(False)
        self.slot_id = slot_id
        self.on_click = on_click
        self.on_unequip = on_unequip
        self.on_smithmagic = on_smithmagic
        self.size = size
        self.image_manager = ImageManager.get_instance()
        self.tooltip = ItemTooltip.get_instance()
        self.item: Optional[EquippedItem] = None

        self._build_ui()

    def _build_ui(self):
        slot_def = SLOT_DEFINITIONS[self.slot_id]

        # Label central para imagem do item ou marca d'água do slot
        self.lbl_icon = ctk.CTkLabel(
            self,
            text=slot_def["icon_symbol"],
            font=ctk.CTkFont(size=22),
            text_color=("#9CA3AF", "#6272A4")
        )
        self.lbl_icon.place(relx=0.5, rely=0.5, anchor="center")

        # Botão 'X' no canto superior direito para exclusão/desequipamento rápido (Estilo DofusBook)
        self.btn_delete = ctk.CTkButton(
            self,
            text="✖",
            font=ctk.CTkFont(size=9, weight="bold"),
            text_color="#FEF08A",
            fg_color="#854D0E",
            hover_color="#DC2626",
            width=16,
            height=16,
            corner_radius=4,
            command=lambda: self.on_unequip(self.slot_id)
        )

        # Botão Martelinho '🔨' no canto inferior direito para Forjamagia / Exo (Estilo DofusBook)
        self.btn_hammer = ctk.CTkButton(
            self,
            text="🔨",
            font=ctk.CTkFont(size=10),
            text_color="#F8FAFC",
            fg_color="#334155",
            hover_color="#0284C7",
            width=18,
            height=18,
            corner_radius=4,
            command=self._handle_hammer_click
        )

        # Eventos no slot e ícone
        for w in [self, self.lbl_icon]:
            w.bind("<Button-1>", lambda e: (self.tooltip.hide(), self.on_click(self.slot_id)))
            w.bind("<Button-3>", lambda e: (self.tooltip.hide(), self.on_unequip(self.slot_id)))
            w.bind("<Enter>", lambda e: self._on_enter())
            w.bind("<Leave>", lambda e: self._on_leave())

    def _handle_hammer_click(self):
        if self.on_smithmagic and self.item:
            self.on_smithmagic(self.slot_id)

    def _on_enter(self):
        self.configure(border_color="#3B82F6", border_width=2)
        if self.item:
            self.tooltip.schedule_show(None, self, self.item, self.item.description)

    def _on_leave(self):
        self.tooltip.hide()
        if self.item:
            has_exo = (getattr(self.item, "exo_pa", 0) > 0 or 
                       getattr(self.item, "exo_pm", 0) > 0 or 
                       getattr(self.item, "exo_alcance", 0) > 0)
            b_col = "#38BDF8" if has_exo else ("#4F46E5", "#BD93F9")
            self.configure(border_color=b_col, border_width=2)
        else:
            self.configure(border_color=("#D1D5DB", "#3D405B"), border_width=1)

    def set_item(self, item: Optional[EquippedItem]):
        self.item = item
        slot_def = SLOT_DEFINITIONS[self.slot_id]

        if item:
            # Carrega ícone oficial do item
            icon = self.image_manager.get_image(item.item_id, size=(self.size - 14, self.size - 14), item_name=item.name)
            self.lbl_icon.configure(image=icon, text="")

            has_exo = (getattr(item, "exo_pa", 0) > 0 or 
                       getattr(item, "exo_pm", 0) > 0 or 
                       getattr(item, "exo_alcance", 0) > 0)
            border_col = "#38BDF8" if has_exo else ("#4F46E5", "#BD93F9")

            self.configure(
                border_color=border_col,
                border_width=2,
                fg_color=("#E5E7EB", "#282A36")
            )

            # Exibe botão 'X' de excluir e botão martelinho
            self.btn_delete.place(relx=0.96, rely=0.04, anchor="ne")

            # Se tiver exo, o martelo fica destacado
            hammer_fg = "#0284C7" if has_exo else "#334155"
            self.btn_hammer.configure(fg_color=hammer_fg)
            self.btn_hammer.place(relx=0.96, rely=0.96, anchor="se")
        else:
            self.lbl_icon.configure(image="", text=slot_def["icon_symbol"])
            self.configure(
                border_color=("#D1D5DB", "#3D405B"),
                border_width=1,
                fg_color=("#F3F4F6", "#1E1E2E")
            )
            self.btn_delete.place_forget()
            self.btn_hammer.place_forget()
