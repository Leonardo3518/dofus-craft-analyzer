"""
craft_analyzer/ui/components/summary_panel.py
Painel de resumo financeiro com imagem do item, Custo Total, Margem Líquida, ROI e Controles.
"""

from typing import Callable, Optional
import customtkinter as ctk

from craft_analyzer.engine.models import CraftAnalysis
from craft_analyzer.market.pricing_strategy import PricingMode
from craft_analyzer.ui.image_manager import ImageManager


class SummaryPanel(ctk.CTkFrame):
    def __init__(
        self,
        master,
        on_quantity_change: Callable[[int], None],
        on_mode_change: Callable[[PricingMode], None],
        on_sale_price_change: Callable[[float], None],
        **kwargs
    ):
        super().__init__(master, **kwargs)
        self.on_quantity_change = on_quantity_change
        self.on_mode_change = on_mode_change
        self.on_sale_price_change = on_sale_price_change
        self.image_manager = ImageManager.get_instance()

        self._build_ui()

    def _build_ui(self):
        # 1. Card com Imagem e Informações do Item Selecionado
        self.item_info_card = ctk.CTkFrame(self, fg_color=("#E5E7EB", "#21222C"), corner_radius=8)
        self.item_info_card.pack(fill="x", padx=10, pady=(10, 5))

        top_info_row = ctk.CTkFrame(self.item_info_card, fg_color="transparent")
        top_info_row.pack(fill="x", padx=10, pady=8)

        # Imagem do Item
        self.lbl_item_icon = ctk.CTkLabel(top_info_row, text="", width=48, height=48)
        self.lbl_item_icon.pack(side="left", padx=(0, 10))

        text_subframe = ctk.CTkFrame(top_info_row, fg_color="transparent")
        text_subframe.pack(side="left", fill="both", expand=True)

        self.lbl_item_name = ctk.CTkLabel(
            text_subframe,
            text="Selecione um Equipamento",
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w"
        )
        self.lbl_item_name.pack(fill="x")

        self.lbl_item_details = ctk.CTkLabel(
            text_subframe,
            text="Nível: - | Tipo: - | Pods: -",
            font=ctk.CTkFont(size=11),
            text_color="gray",
            anchor="w"
        )
        self.lbl_item_details.pack(fill="x")

        # 2. Configurações de Simulação (Qtd e Modo de Lote)
        sim_frame = ctk.CTkFrame(self, fg_color="transparent")
        sim_frame.pack(fill="x", padx=10, pady=5)

        lbl_qtd = ctk.CTkLabel(sim_frame, text="Qtd a Fabricar:", font=ctk.CTkFont(size=12, weight="bold"))
        lbl_qtd.pack(side="left")

        self.entry_qtd = ctk.CTkEntry(sim_frame, width=50, height=28)
        self.entry_qtd.insert(0, "1")
        self.entry_qtd.pack(side="left", padx=(5, 10))
        self.entry_qtd.bind("<Return>", self._handle_qtd_change)
        self.entry_qtd.bind("<FocusOut>", self._handle_qtd_change)

        self.combo_mode = ctk.CTkOptionMenu(
            sim_frame,
            values=[m.value for m in PricingMode],
            height=28,
            command=self._handle_mode_change
        )
        self.combo_mode.set(PricingMode.DECOMPOSITION.value)
        self.combo_mode.pack(side="left", fill="x", expand=True)

        # 3. Métricas Financeiras Principais
        metrics_frame = ctk.CTkFrame(self, fg_color=("#F3F4F6", "#1E1E2E"), corner_radius=8)
        metrics_frame.pack(fill="x", padx=10, pady=5)

        # Custo Total
        row_cost = ctk.CTkFrame(metrics_frame, fg_color="transparent")
        row_cost.pack(fill="x", padx=10, pady=4)
        ctk.CTkLabel(row_cost, text="Custo Total Estimado:", font=ctk.CTkFont(size=12)).pack(side="left")
        self.lbl_total_cost = ctk.CTkLabel(row_cost, text="0 K", font=ctk.CTkFont(size=14, weight="bold"))
        self.lbl_total_cost.pack(side="right")

        # Preço de Venda (HDV)
        row_sale = ctk.CTkFrame(metrics_frame, fg_color="transparent")
        row_sale.pack(fill="x", padx=10, pady=4)
        ctk.CTkLabel(row_sale, text="Preço de Venda (HDV):", font=ctk.CTkFont(size=12)).pack(side="left")

        self.entry_sale_price = ctk.CTkEntry(row_sale, width=100, height=26, placeholder_text="0 K")
        self.entry_sale_price.pack(side="right")
        self.entry_sale_price.bind("<Return>", self._handle_sale_change)
        self.entry_sale_price.bind("<FocusOut>", self._handle_sale_change)

        # Margem Líquida
        row_margin = ctk.CTkFrame(metrics_frame, fg_color="transparent")
        row_margin.pack(fill="x", padx=10, pady=4)
        ctk.CTkLabel(row_margin, text="Margem Líquida:", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
        self.lbl_margin = ctk.CTkLabel(row_margin, text="0 K", font=ctk.CTkFont(size=15, weight="bold"))
        self.lbl_margin.pack(side="right")

        # Retorno (ROI %)
        row_roi = ctk.CTkFrame(metrics_frame, fg_color="transparent")
        row_roi.pack(fill="x", padx=10, pady=4)
        ctk.CTkLabel(row_roi, text="Retorno / ROI:", font=ctk.CTkFont(size=12)).pack(side="left")
        self.lbl_roi = ctk.CTkLabel(row_roi, text="0.0%", font=ctk.CTkFont(size=13, weight="bold"))
        self.lbl_roi.pack(side="right")

        # 4. Botão Copiar Lista de Compras
        self.btn_copy_list = ctk.CTkButton(
            self,
            text="📋 Copiar Lista de Compras",
            height=32,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#3B82F6",
            hover_color="#2563EB",
            command=self._handle_copy_shopping_list
        )
        self.btn_copy_list.pack(fill="x", padx=10, pady=(6, 4))

        # 5. Alertas e Avisos
        self.lbl_alerts = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=11),
            text_color="#F59E0B",
            wraplength=280,
            justify="left"
        )
        self.lbl_alerts.pack(anchor="w", padx=12, pady=4)

    def _handle_qtd_change(self, event=None):
        val = self.entry_qtd.get().strip()
        if val.isdigit() and int(val) > 0:
            self.on_quantity_change(int(val))
        else:
            self.entry_qtd.delete(0, "end")
            self.entry_qtd.insert(0, "1")
            self.on_quantity_change(1)

    def _handle_mode_change(self, choice_str: str):
        for mode in PricingMode:
            if mode.value == choice_str:
                self.on_mode_change(mode)
                break

    def _handle_sale_change(self, event=None):
        val = self.entry_sale_price.get().strip().replace(" ", "").replace(".", "").replace(",", ".")
        try:
            num = float(val) if val else 0.0
            self.on_sale_price_change(num)
        except ValueError:
            pass

    def _handle_copy_shopping_list(self):
        if not hasattr(self, "_last_analysis") or not self._last_analysis:
            return
        analysis = self._last_analysis
        lines = [
            f"=== 📋 LISTA DE COMPRAS: {analysis.nome_item} x{analysis.quantidade_alvo} ===",
            f"Nível: {analysis.nivel} | Tipo: {analysis.tipo_nome}",
            "---------------------------------------"
        ]
        for ing in analysis.ingredientes:
            lines.append(f"• {ing.quantidade}x {ing.nome} ({ing.categoria})")
        lines.append("---------------------------------------")
        lines.append(f"💰 Custo Total Estimado: {analysis.custo_total_craft:,.0f} Kamas")
        if analysis.margem_liquida > 0:
            lines.append(f"📈 Lucro Estimado: +{analysis.margem_liquida:,.0f} Kamas ({analysis.roi_percentual:+.1f}%)")

        text = "\n".join(lines)
        self.clipboard_clear()
        self.clipboard_append(text)

        orig_text = self.btn_copy_list.cget("text")
        self.btn_copy_list.configure(text="✅ Lista Copiada!", fg_color="#10B981")
        self.after(2000, lambda: self.btn_copy_list.configure(text=orig_text, fg_color="#3B82F6"))

    def render_summary(self, analysis: Optional[CraftAnalysis]):
        self._last_analysis = analysis
        if not analysis:
            self.lbl_item_name.configure(text="Selecione um Equipamento")
            self.lbl_item_details.configure(text="Nível: - | Tipo: - | Pods: -")
            self.lbl_total_cost.configure(text="0 K")
            self.lbl_margin.configure(text="0 K", text_color="gray")
            self.lbl_roi.configure(text="0.0%", text_color="gray")
            self.lbl_alerts.configure(text="")
            self.lbl_item_icon.configure(image=self.image_manager.get_image(0, size=(48, 48)))
            return

        icon = self.image_manager.get_image(analysis.item_id, size=(48, 48), item_name=analysis.nome_item)
        self.lbl_item_icon.configure(image=icon)

        # Exibe apenas o nome oficial sem o ID numérico
        self.lbl_item_name.configure(text=analysis.nome_item)
        self.lbl_item_details.configure(
            text=f"Nível: {analysis.nivel} | Tipo: {analysis.tipo_nome} | Pods: {analysis.peso_pods}"
        )
        self.lbl_total_cost.configure(text=f"{analysis.custo_total_craft:,.0f} K")

        # Sempre que o item selecionado mudar, atualiza o campo com a cotação real de HDV do novo item
        if getattr(self, "_current_item_id", None) != analysis.item_id:
            self._current_item_id = analysis.item_id
            self.entry_sale_price.delete(0, "end")
            if analysis.preco_venda_hdv > 0:
                self.entry_sale_price.insert(0, str(int(analysis.preco_venda_hdv)))
        else:
            current_sale = self.entry_sale_price.get().strip()
            if not current_sale and analysis.preco_venda_hdv > 0:
                self.entry_sale_price.insert(0, str(int(analysis.preco_venda_hdv)))

        # Margem Líquida
        margin = analysis.margem_liquida
        margin_color = "#10B981" if margin > 0 else ("#EF4444" if margin < 0 else "gray")
        sign = "+" if margin > 0 else ""
        self.lbl_margin.configure(text=f"{sign}{margin:,.0f} K", text_color=margin_color)

        # ROI %
        roi_color = "#10B981" if analysis.roi_percentual > 0 else ("#EF4444" if analysis.roi_percentual < 0 else "gray")
        self.lbl_roi.configure(text=f"{analysis.roi_percentual:+.1f}%", text_color=roi_color)

        # Avisos
        if analysis.avisos:
            self.lbl_alerts.configure(text="⚠️ " + "\n⚠️ ".join(analysis.avisos))
        else:
            self.lbl_alerts.configure(text="")
