"""
craft_analyzer/ui/components/recipe_view.py
Visualização detalhada da árvore de ingredientes com ícones, cotações e decomposição de lotes.
Design sem piscar (cabeçalho fixo estável) e valores alimentados exclusivamente pela planilha online/banco.
"""

from typing import Optional
import customtkinter as ctk

from craft_analyzer.engine.models import CraftAnalysis, IngredientAnalysis
from craft_analyzer.ui.image_manager import ImageManager
from craft_analyzer.ui.components.item_tooltip import ItemTooltip


class RecipeView(ctk.CTkFrame):
    def __init__(
        self,
        master,
        **kwargs
    ):
        super().__init__(master, **kwargs)
        self.image_manager = ImageManager.get_instance()
        self._build_ui()

    def _build_ui(self):
        # Cabeçalho da seção
        header_title_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_title_frame.pack(fill="x", padx=10, pady=(10, 5))

        self.lbl_title = ctk.CTkLabel(
            header_title_frame,
            text="📋 Ingredientes, Cotações e Decomposição em Lotes (HDV)",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.lbl_title.pack(side="left")

        # Cabeçalho Fixo da Tabela (Construído UMA ÚNICA VEZ para evitar piscar na tela)
        self.head_frame = ctk.CTkFrame(self, fg_color=("#D1D5DB", "#1E1E2E"), height=36, corner_radius=6)
        self.head_frame.pack(fill="x", padx=10, pady=(0, 4))

        headers = [
            ("Ícone", 40, "center"),
            ("Ingrediente", 220, "w"),
            ("Categoria", 120, "center"),
            ("Qtd", 55, "center"),
            ("Decomposição (Lotes 1000/100/10/1)", 260, "w"),
            ("Unit. Médio", 95, "center"),
            ("Custo Total", 110, "center"),
            ("Status", 110, "center")
        ]

        for title, width, anchor in headers:
            lbl = ctk.CTkLabel(
                self.head_frame,
                text=title,
                font=ctk.CTkFont(size=11, weight="bold"),
                width=width,
                anchor=anchor
            )
            lbl.pack(side="left", padx=3)

        # Container scrollável exclusivo para as linhas de ingredientes
        self.scroll_table = ctk.CTkScrollableFrame(self)
        self.scroll_table.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self._show_empty_message("Selecione um item no painel de pesquisa para exibir sua receita.")

    def _show_empty_message(self, text: str):
        for widget in self.scroll_table.winfo_children():
            widget.destroy()
        lbl = ctk.CTkLabel(self.scroll_table, text=text, text_color="gray", font=ctk.CTkFont(size=13))
        lbl.pack(pady=40)

    def render_recipe(self, analysis: Optional[CraftAnalysis]):
        # Limpa somente as linhas do corpo da tabela
        for widget in self.scroll_table.winfo_children():
            widget.destroy()

        if not analysis:
            self._show_empty_message("Selecione um item no painel de pesquisa.")
            return

        if not analysis.ingredientes:
            self._show_empty_message(
                f"O item '{analysis.nome_item}' não possui receita de artesanato cadastrada."
            )
            return

        # Renderiza cada linha de ingrediente sem tocar no cabeçalho
        for ing in analysis.ingredientes:
            self._render_ingredient_row(ing)

    def _render_ingredient_row(self, ing: IngredientAnalysis):
        row_color = ("#F9FAFB", "#282A36") if ing.status != "SEM COTAÇÃO" else ("#FEE2E2", "#3D2428")
        row_frame = ctk.CTkFrame(self.scroll_table, fg_color=row_color, corner_radius=6, height=36)
        row_frame.pack(fill="x", pady=2, padx=2)
        row_frame.pack_propagate(False)

        # 1. Ícone
        icon = self.image_manager.get_image(ing.ingrediente_id, size=(26, 26), item_name=ing.nome)
        lbl_icon = ctk.CTkLabel(row_frame, text="", image=icon, width=40)
        lbl_icon.pack(side="left", padx=3)

        # 2. Nome do Ingrediente
        lbl_nome = ctk.CTkLabel(
            row_frame,
            text=ing.nome,
            width=220,
            anchor="w",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        lbl_nome.pack(side="left", padx=3)

        # 3. Categoria
        lbl_cat = ctk.CTkLabel(
            row_frame,
            text=ing.categoria_analitica[:18],
            width=120,
            text_color="#6B7280",
            font=ctk.CTkFont(size=11)
        )
        lbl_cat.pack(side="left", padx=3)

        # 4. Quantidade
        lbl_qtd = ctk.CTkLabel(
            row_frame,
            text=f"x{ing.quantidade:,}",
            width=55,
            font=ctk.CTkFont(size=12, weight="bold")
        )
        lbl_qtd.pack(side="left", padx=3)

        # 5. Decomposição de Lotes
        decomp_str = ing.decomposicao_lotes or "-"
        lbl_decomp = ctk.CTkLabel(
            row_frame,
            text=decomp_str,
            width=260,
            anchor="w",
            font=ctk.CTkFont(size=11)
        )
        lbl_decomp.pack(side="left", padx=3)

        # 6. Preço Unitário Médio
        lbl_unit = ctk.CTkLabel(
            row_frame,
            text=f"{ing.preco_unitario:,.1f}",
            width=95,
            font=ctk.CTkFont(size=11)
        )
        lbl_unit.pack(side="left", padx=3)

        # 7. Custo Total
        total_str = f"{ing.custo_total:,.0f} K"
        lbl_total = ctk.CTkLabel(
            row_frame,
            text=total_str,
            width=110,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#10B981" if ing.custo_total > 0 else "gray"
        )
        lbl_total.pack(side="left", padx=3)

        # 8. Status de Estoque
        status_colors = {
            "EM ESTOQUE": "#10B981",
            "ESTOQUE PARCIAL": "#F59E0B",
            "SEM COTAÇÃO": "#EF4444",
            "MANUAL": "#3B82F6"
        }
        color = status_colors.get(ing.status, "gray")
        lbl_status = ctk.CTkLabel(
            row_frame,
            text=ing.status,
            width=110,
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=color
        )
        lbl_status.pack(side="left", padx=3)

        # Tooltip com informações e lore do recurso ao passar o mouse
        tooltip = ItemTooltip.get_instance()
        for w in [row_frame, lbl_icon, lbl_nome, lbl_cat, lbl_qtd, lbl_decomp, lbl_unit, lbl_total, lbl_status]:
            tooltip.bind_item(w, ing.ingrediente_id)
