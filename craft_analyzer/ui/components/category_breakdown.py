"""
craft_analyzer/ui/components/category_breakdown.py
Visualização agregada de custos por categoria de insumo (Madeiras, Minérios, Drops, etc.).
Layout de altura estável que não redimensiona o painel lateral ao trocar de receitas.
"""

from typing import Dict, Optional
import customtkinter as ctk

from craft_analyzer.engine.models import CategorySubtotal


class CategoryBreakdown(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self._build_ui()

    def _build_ui(self):
        self.lbl_title = ctk.CTkLabel(
            self,
            text="📊 Distribuição por Categoria de Recursos",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.lbl_title.pack(anchor="w", padx=10, pady=(8, 4))

        self.container = ctk.CTkScrollableFrame(self, height=180, fg_color="transparent")
        self.container.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self._show_empty()

    def _show_empty(self):
        for widget in self.container.winfo_children():
            widget.destroy()
        lbl = ctk.CTkLabel(self.container, text="Nenhuma receita ativa.", text_color="gray")
        lbl.pack(pady=20)

    def render_subtotals(self, subtotais: Optional[Dict[str, CategorySubtotal]], total_cost: float):
        for widget in self.container.winfo_children():
            widget.destroy()

        if not subtotais:
            self._show_empty()
            return

        for cat_name, sub in subtotais.items():
            card = ctk.CTkFrame(self.container, fg_color=("#F3F4F6", "#21222C"), corner_radius=6)
            card.pack(fill="x", pady=2, padx=2)

            # Linha superior: Nome da categoria e subtotal
            top_line = ctk.CTkFrame(card, fg_color="transparent")
            top_line.pack(fill="x", padx=8, pady=(4, 2))

            lbl_name = ctk.CTkLabel(
                top_line,
                text=f"{cat_name} ({sub.qtd_itens} itens)",
                font=ctk.CTkFont(size=11, weight="bold")
            )
            lbl_name.pack(side="left")

            lbl_val = ctk.CTkLabel(
                top_line,
                text=f"{sub.subtotal:,.0f} K ({sub.percentual:.1f}%)",
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=("#4F46E5", "#BD93F9")
            )
            lbl_val.pack(side="right")

            # Barra de progresso visual correspondente ao percentual do custo
            progress_val = max(0.0, min(1.0, sub.percentual / 100.0))
            prog_bar = ctk.CTkProgressBar(card, height=6)
            prog_bar.set(progress_val)
            prog_bar.pack(fill="x", padx=8, pady=(0, 6))
