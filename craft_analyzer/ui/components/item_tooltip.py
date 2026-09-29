"""
craft_analyzer/ui/components/item_tooltip.py
Card flutuante de visualização detalhada de atributos ao passar o mouse sobre itens (Estilo DofusBook).
Compatível com todos os componentes da interface (Equipamentos, Slots, Recursos e Ingredientes).
"""

from typing import Optional, Union, Dict, Any
import tkinter as tk
import customtkinter as ctk

from craft_analyzer.stuff.models import EquippedItem
from craft_analyzer.ui.image_manager import ImageManager


class ItemTooltip:
    _instance: Optional["ItemTooltip"] = None

    def __init__(self, engine=None):
        self.tip_window: Optional[tk.Toplevel] = None
        self.image_manager = ImageManager.get_instance()
        self.engine = engine
        self._current_widget = None
        self._schedule_id = None

    @classmethod
    def get_instance(cls, engine=None) -> "ItemTooltip":
        if cls._instance is None:
            cls._instance = ItemTooltip(engine=engine)
        elif engine and not cls._instance.engine:
            cls._instance.engine = engine
        return cls._instance

    def _ensure_engine(self):
        if self.engine is None:
            try:
                from craft_analyzer.database import CraftRepository
                from craft_analyzer.stuff.engine import StuffEngine
                self.engine = StuffEngine(CraftRepository())
            except Exception:
                pass

    def bind_item(self, widget, item_or_id: Union[EquippedItem, int, Dict[str, Any]], description: str = ""):
        """Vincula os eventos de hover ao widget e opcionalmente aos seus filhos."""
        def on_enter(e):
            self.schedule_show(e, widget, item_or_id, description)

        def on_leave(e):
            self.hide()

        def on_click(e):
            self.hide()

        try:
            widget.bind("<Enter>", on_enter, add="+")
            widget.bind("<Leave>", on_leave, add="+")
            widget.bind("<Button-1>", on_click, add="+")
        except Exception:
            pass

    def schedule_show(self, event, widget, item_or_id: Union[EquippedItem, int, Dict[str, Any]], description: str = ""):
        self.hide()
        self._current_widget = widget
        # 100ms de delay para evitar piscar em passagens rápidas do cursor
        try:
            self._schedule_id = widget.after(100, lambda: self._show(widget, item_or_id, description))
        except Exception:
            pass

    def hide(self):
        if self._schedule_id and self._current_widget:
            try:
                self._current_widget.after_cancel(self._schedule_id)
            except Exception:
                pass
            self._schedule_id = None

        if self.tip_window:
            try:
                self.tip_window.destroy()
            except Exception:
                pass
            self.tip_window = None

    def _resolve_item(self, item_or_id) -> Optional[EquippedItem]:
        if isinstance(item_or_id, EquippedItem):
            return item_or_id

        item_id = None
        if isinstance(item_or_id, int):
            item_id = item_or_id
        elif isinstance(item_or_id, dict):
            item_id = item_or_id.get("id") or item_or_id.get("item_id")

        if item_id:
            self._ensure_engine()
            if self.engine:
                try:
                    return self.engine.load_item(item_id)
                except Exception:
                    pass
        return None

    def _show(self, widget, item_or_id, description: str = ""):
        try:
            if not widget.winfo_exists():
                return
        except Exception:
            return

        item = self._resolve_item(item_or_id)
        if not item:
            return

        # Cria janela de tooltip independente e sem bordas do SO
        self.tip_window = tk.Toplevel(widget)
        self.tip_window.overrideredirect(True)
        self.tip_window.attributes("-topmost", True)

        try:
            widget_x = widget.winfo_rootx()
            widget_y = widget.winfo_rooty()
            widget_w = widget.winfo_width()
            screen_w = widget.winfo_screenwidth()
            screen_h = widget.winfo_screenheight()
        except Exception:
            self.hide()
            return

        card_width = 320
        # Tenta posicionar à direita do widget
        x = widget_x + widget_w + 10
        if x + card_width > screen_w - 15:
            # Se estourar a tela à direita, posiciona à esquerda
            x = max(10, widget_x - card_width - 10)

        # Alinha verticalmente com o widget
        y = max(15, min(widget_y - 6, screen_h - 480))
        self.tip_window.geometry(f"+{x}+{y}")

        # Card Principal com estilo DofusBook escuro
        container = ctk.CTkFrame(
            self.tip_window,
            fg_color="#181825",
            border_width=1,
            border_color="#4F46E5",
            corner_radius=8
        )
        container.pack(fill="both", expand=True)

        # 1. Topo: Nome, Nível, Tipo, Pods e Ícone
        top_frame = ctk.CTkFrame(container, fg_color="transparent")
        top_frame.pack(fill="x", padx=10, pady=(8, 4))

        title_frame = ctk.CTkFrame(top_frame, fg_color="transparent")
        title_frame.pack(side="left", fill="both", expand=True)

        lbl_name = ctk.CTkLabel(
            title_frame,
            text=item.name,
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#FFFFFF",
            anchor="w"
        )
        lbl_name.pack(fill="x")

        sub_parts = [f"Nível {item.level}", item.type_name]
        if getattr(item, "pods", 0) > 0:
            sub_parts.append(f"⚖️ {item.pods} pods")

        lbl_sub = ctk.CTkLabel(
            title_frame,
            text=" • ".join(sub_parts),
            font=ctk.CTkFont(size=11),
            text_color="#9CA3AF",
            anchor="w"
        )
        lbl_sub.pack(fill="x")

        # Ícone do Item
        icon = self.image_manager.get_image(item.item_id, size=(44, 44), item_name=item.name)
        lbl_icon = ctk.CTkLabel(top_frame, text="", image=icon, width=46, height=46)
        lbl_icon.pack(side="right", padx=(6, 0))

        # 2. Informações de Conjunto / Panóplia (se houver)
        set_name = getattr(item, "set_name", "")
        if set_name:
            lbl_set = ctk.CTkLabel(
                container,
                text=f"👑 {set_name}",
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color="#FBBF24",
                anchor="w"
            )
            lbl_set.pack(fill="x", padx=10, pady=(2, 2))

        # 3. Seção de Efeitos (apenas se tiver stats ou exos)
        has_exos = (getattr(item, "exo_pa", 0) > 0 or 
                    getattr(item, "exo_pm", 0) > 0 or 
                    getattr(item, "exo_alcance", 0) > 0)

        if item.stats or has_exos:
            effects_frame = ctk.CTkFrame(container, fg_color="#1E1E2E", corner_radius=6)
            effects_frame.pack(fill="x", padx=8, pady=4)

            lbl_eff_title = ctk.CTkLabel(
                effects_frame,
                text="Efeitos",
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color="#E2E8F0"
            )
            lbl_eff_title.pack(anchor="w", padx=8, pady=(4, 2))

            # Exos
            if getattr(item, "exo_pa", 0) > 0:
                ctk.CTkLabel(
                    effects_frame,
                    text="⭐ +1 PA (Exomagia)",
                    font=ctk.CTkFont(size=11, weight="bold"),
                    text_color="#38BDF8",
                    anchor="w"
                ).pack(fill="x", padx=8, pady=1)

            if getattr(item, "exo_pm", 0) > 0:
                ctk.CTkLabel(
                    effects_frame,
                    text="👟 +1 PM (Exomagia)",
                    font=ctk.CTkFont(size=11, weight="bold"),
                    text_color="#34D399",
                    anchor="w"
                ).pack(fill="x", padx=8, pady=1)

            if getattr(item, "exo_alcance", 0) > 0:
                ctk.CTkLabel(
                    effects_frame,
                    text="👁️ +1 Alcance (Exomagia)",
                    font=ctk.CTkFont(size=11, weight="bold"),
                    text_color="#818CF8",
                    anchor="w"
                ).pack(fill="x", padx=8, pady=1)

            # Efeitos normais
            for st in item.stats:
                val_text = st.display_text
                col = "#EF4444" if st.is_negative else ("#F59E0B" if st.is_damage_line else "#10B981")
                lbl_s = ctk.CTkLabel(
                    effects_frame,
                    text=val_text,
                    font=ctk.CTkFont(size=11),
                    text_color=col,
                    anchor="w"
                )
                lbl_s.pack(fill="x", padx=8, pady=1)

        # 4. Descrição / Lore do Item
        desc = description or getattr(item, "description", "")
        if desc:
            lbl_desc = ctk.CTkLabel(
                container,
                text=desc,
                font=ctk.CTkFont(size=10, slant="italic"),
                text_color="#9CA3AF",
                wraplength=card_width - 24,
                justify="left"
            )
            lbl_desc.pack(anchor="w", padx=10, pady=(4, 8))

        # Levanta janela de tooltip para ficar acima de tudo
        try:
            self.tip_window.lift()
        except Exception:
            pass
