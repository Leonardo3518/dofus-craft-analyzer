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

            # Linha 1: Nome da categoria na esquerda e Custo Total completo na direita
            line1 = ctk.CTkFrame(card, fg_color="transparent")
            line1.pack(fill="x", padx=8, pady=(4, 1))

            lbl_name = ctk.CTkLabel(
                line1,
                text=f"📦 {cat_name}",
                font=ctk.CTkFont(size=11, weight="bold"),
                anchor="w"
            )
            lbl_name.pack(side="left")

            lbl_val = ctk.CTkLabel(
                line1,
                text=f"{sub.subtotal:,.0f} K",
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=("#4F46E5", "#A78BFA"),
                anchor="e"
            )
            lbl_val.pack(side="right")

            # Linha 2: Quantidade de itens e percentual da categoria
            line2 = ctk.CTkFrame(card, fg_color="transparent")
            line2.pack(fill="x", padx=8, pady=(0, 2))

            lbl_count = ctk.CTkLabel(
                line2,
                text=f"{sub.qtd_itens} item(ns)",
                font=ctk.CTkFont(size=10),
                text_color="#9CA3AF",
                anchor="w"
            )
            lbl_count.pack(side="left")

            lbl_pct = ctk.CTkLabel(
                line2,
                text=f"{sub.percentual:.1f}% do total",
                font=ctk.CTkFont(size=10, weight="bold"),
                text_color="#38BDF8",
                anchor="e"
            )
            lbl_pct.pack(side="right")

            # Barra de progresso visual correspondente ao percentual do custo
            progress_val = max(0.0, min(1.0, sub.percentual / 100.0))
            prog_bar = ctk.CTkProgressBar(card, height=5)
            prog_bar.set(progress_val)
            prog_bar.pack(fill="x", padx=8, pady=(0, 5))
