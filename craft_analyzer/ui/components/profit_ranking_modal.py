"""
craft_analyzer/ui/components/profit_ranking_modal.py
Componente de Ranking de Lucratividade ("O que craftar hoje?").
Oferece Split View (Master-Detail) com tabela à esquerda e painel de inspeção de receita à direita,
permitindo analisar ingredientes, custos e copiar listas sem trocar de aba.
"""

import threading
from typing import Callable, List, Dict, Any, Optional
from collections import defaultdict
import customtkinter as ctk

from craft_analyzer.database.repository import CraftRepository
from craft_analyzer.engine.craft_engine import CraftEngine
from craft_analyzer.ui.image_manager import ImageManager


class ProfitRankingView(ctk.CTkFrame):
    """
    Visualização embutida (Aba) de Melhores Lucros de Crafting.
    Layout Split View com Tabela Mestre e Painel de Detalhes da Receita em tempo real.
    """
    def __init__(
        self,
        parent,
        repository: CraftRepository,
        engine: CraftEngine,
        current_server: str,
        is_licensed: bool,
        on_select_item: Callable[[int], None]
    ):
        super().__init__(parent, fg_color="transparent")
        self.repository = repository
        self.engine = engine
        self.current_server = current_server
        self.is_licensed = is_licensed
        self.on_select_item = on_select_item
        self.image_manager = ImageManager.get_instance()

        self.all_items: List[Dict[str, Any]] = []
        self.filtered_list: List[Dict[str, Any]] = []
        self.selected_item: Optional[Dict[str, Any]] = None
        self._selected_row_frame: Optional[ctk.CTkFrame] = None
        self._selected_btn: Optional[ctk.CTkButton] = None
        self.display_limit: int = 60

        self._needs_reload: bool = True
        self._is_loading: bool = False
        self._search_timer: Optional[str] = None

        self._build_ui()
        self.after(50, self._load_data_async)

    def set_server(self, new_server: str):
        if self.current_server != new_server:
            self.current_server = new_server
            self._needs_reload = True
            self.selected_item = None
            self._load_data_async()

    def set_licensed(self, licensed: bool):
        if self.is_licensed != licensed:
            self.is_licensed = licensed
            self._apply_filters()
            if self.selected_item:
                self._render_detail_panel(self.selected_item)

    def refresh_if_needed(self):
        if self._needs_reload and not self._is_loading:
            self._load_data_async()

    def _build_ui(self):
        # 1. Barra de Controles e Filtros
        control_bar = ctk.CTkFrame(self, fg_color=("#E5E7EB", "#181825"), height=52, corner_radius=8)
        control_bar.pack(fill="x", side="top", pady=(0, 6), padx=2)

        # Título da Seção
        lbl_title = ctk.CTkLabel(
            control_bar,
            text="🏆 Margens & Lucratividade",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=("#111827", "#F8F8F2")
        )
        lbl_title.pack(side="left", padx=(12, 14), pady=8)

        # Campo de Busca com debounce suave
        ctk.CTkLabel(control_bar, text="🔍", font=ctk.CTkFont(size=12)).pack(side="left", padx=(0, 2))
        self.entry_search = ctk.CTkEntry(
            control_bar,
            placeholder_text="Filtrar por nome...",
            width=160,
            height=30
        )
        self.entry_search.pack(side="left", padx=(0, 10))
        self.entry_search.bind("<KeyRelease>", self._on_search_key)

        # Filtro de Nível
        ctk.CTkLabel(control_bar, text="Nível:", font=ctk.CTkFont(size=11, weight="bold")).pack(side="left", padx=(0, 3))
        self.combo_lvl = ctk.CTkOptionMenu(
            control_bar,
            values=["Todos os Níveis", "Nível 190 - 200", "Nível 150 - 189", "Nível 100 - 149", "Nível 1 - 99"],
            width=135,
            height=30,
            command=lambda v: self._apply_filters()
        )
        self.combo_lvl.set("Todos os Níveis")
        self.combo_lvl.pack(side="left", padx=(0, 10))

        # Filtro de Status (Lucro vs Prejuízo)
        ctk.CTkLabel(control_bar, text="Margem:", font=ctk.CTkFont(size=11, weight="bold")).pack(side="left", padx=(0, 3))
        self.combo_status = ctk.CTkOptionMenu(
            control_bar,
            values=["Todos (Lucro & Prejuízo)", "Apenas com Lucro", "Apenas com Prejuízo"],
            width=165,
            height=30,
            command=lambda v: self._apply_filters()
        )
        self.combo_status.set("Todos (Lucro & Prejuízo)")
        self.combo_status.pack(side="left", padx=(0, 10))

        # Ordenação
        ctk.CTkLabel(control_bar, text="Ordenar:", font=ctk.CTkFont(size=11, weight="bold")).pack(side="left", padx=(0, 3))
        self.combo_sort = ctk.CTkOptionMenu(
            control_bar,
            values=[
                "Maior Lucro (Kamas)",
                "Menor Lucro / Prejuízo",
                "Maior Retorno (ROI %)",
                "Menor Retorno (ROI %)"
            ],
            width=165,
            height=30,
            command=lambda v: self._apply_filters()
        )
        self.combo_sort.set("Maior Lucro (Kamas)")
        self.combo_sort.pack(side="left", padx=(0, 10))

        # Botão Recarregar
        btn_refresh = ctk.CTkButton(
            control_bar,
            text="🔄 Atualizar",
            width=85,
            height=30,
            fg_color="#374151",
            hover_color="#4B5563",
            command=self._load_data_async
        )
        btn_refresh.pack(side="left", padx=(0, 10))

        # Contador de Itens
        self.lbl_count = ctk.CTkLabel(
            control_bar,
            text="Aguardando dados...",
            font=ctk.CTkFont(size=11),
            text_color="gray"
        )
        self.lbl_count.pack(side="right", padx=12)

        # 2. Container Central Dividido (Split View: Tabela à Esquerda + Detalhes à Direita)
        split_container = ctk.CTkFrame(self, fg_color="transparent")
        split_container.pack(fill="both", expand=True, padx=2, pady=0)

        # 2A. Coluna Esquerda: Tabela Mestre
        table_container = ctk.CTkFrame(split_container, fg_color="transparent")
        table_container.pack(side="left", fill="both", expand=True, padx=(0, 6))

        # Cabeçalho Fixo da Tabela
        header_frame = ctk.CTkFrame(table_container, fg_color=("#D1D5DB", "#1E1E2E"), height=32, corner_radius=6)
        header_frame.pack(fill="x", pady=(0, 4))
        header_frame.grid_columnconfigure(1, weight=1)

        headers = [
            (0, "", 42, "center"),
            (1, "Item / Equipamento", 0, "w"),
            (2, "Custo Craft", 110, "e"),
            (3, "Preço HDV", 110, "e"),
            (4, "Lucro Líquido", 125, "e"),
            (5, "ROI %", 75, "e"),
            (6, "Ação", 85, "center")
        ]

        for col, title, w, anchor in headers:
            lbl = ctk.CTkLabel(
                header_frame,
                text=title,
                width=w if w > 0 else 0,
                anchor=anchor,
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=("#374151", "#9CA3AF")
            )
            col_sticky = "ew" if col == 1 else ("" if anchor == "center" else anchor)
            lbl.grid(row=0, column=col, padx=4, pady=4, sticky=col_sticky)

        # Lista Rolável de Itens
        self.scroll_frame = ctk.CTkScrollableFrame(table_container, fg_color="transparent")
        self.scroll_frame.pack(fill="both", expand=True)
        self.scroll_frame.grid_columnconfigure(0, weight=1)

        # 2B. Coluna Direita: Painel de Inspeção da Receita (Master-Detail)
        self.detail_col = ctk.CTkFrame(
            split_container,
            fg_color=("#E5E7EB", "#181825"),
            width=390,
            corner_radius=8
        )
        self.detail_col.pack(side="right", fill="y", padx=(2, 0))
        self.detail_col.pack_propagate(False)

        # Inicializa o painel com o placeholder
        self._render_detail_placeholder()

    def _on_search_key(self, event=None):
        """Debounce de 180ms para busca rápida e suave."""
        if self._search_timer:
            self.after_cancel(self._search_timer)
        self._search_timer = self.after(180, self._apply_filters)

    def _load_data_async(self):
        """Calcula custos, receitas e lucros em background sem congelar a interface."""
        if self._is_loading:
            return
        self._is_loading = True
        self.lbl_count.configure(text=f"Analisando servidor {self.current_server}...")

        worker_done = [False]

        def worker():
            try:
                with self.repository._get_connection() as conn:
                    cursor = conn.cursor()
                    # 1. Mapa de cotações em memória
                    cursor.execute(
                        "SELECT item_id, lote_1, lote_10, lote_100, lote_1000 FROM hdv_precos WHERE servidor = ?",
                        (self.current_server,)
                    )
                    price_map = {row[0]: row[1:] for row in cursor.fetchall()}

                    # 2. Todas as receitas com nomes e dados de ingredientes
                    cursor.execute("""
                        SELECT 
                            ri.item_id, ri.ingrediente_id, ri.quantidade, 
                            im.nome, im.nivel, im.tipo_nome, h.lote_1,
                            ing.nome, ing.tipo_nome
                        FROM receita_ingredientes ri
                        JOIN items im ON ri.item_id = im.id
                        JOIN items ing ON ri.ingrediente_id = ing.id
                        JOIN hdv_precos h ON ri.item_id = h.item_id AND h.servidor = ?
                        WHERE h.lote_1 > 0
                    """, (self.current_server,))
                    rows = cursor.fetchall()

                recipes = defaultdict(lambda: {"meta": None, "ingredientes": []})
                for item_id, ing_id, qtd, im_nome, im_nivel, im_tipo, venda, ing_nome, ing_tipo in rows:
                    recipes[item_id]["meta"] = (im_nome, im_nivel, im_tipo, float(venda))
                    recipes[item_id]["ingredientes"].append((ing_id, qtd, ing_nome, ing_tipo))

                results = []
                for item_id, data in recipes.items():
                    nome, nivel, tipo, venda = data["meta"]
                    custo_total = 0.0
                    sem_cotacao_count = 0
                    ingredientes_calculados = []

                    for ing_id, qtd, ing_nome, ing_tipo in data["ingredientes"]:
                        p = price_map.get(ing_id)
                        has_price = False
                        unit_price = 0.0
                        if p:
                            l1, l10, l100, l1000 = p
                            if l1000 > 0 and qtd >= 1000:
                                unit_price = l1000 / 1000.0
                                has_price = True
                            elif l100 > 0 and qtd >= 100:
                                unit_price = l100 / 100.0
                                has_price = True
                            elif l10 > 0 and qtd >= 10:
                                unit_price = l10 / 10.0
                                has_price = True
                            elif l1 > 0:
                                unit_price = float(l1)
                                has_price = True
                            elif l10 > 0:
                                unit_price = l10 / 10.0
                                has_price = True
                            elif l100 > 0:
                                unit_price = l100 / 100.0
                                has_price = True
                            elif l1000 > 0:
                                unit_price = l1000 / 1000.0
                                has_price = True

                        if not has_price:
                            unit_price = 0.0
                            sem_cotacao_count += 1

                        subtotal = unit_price * qtd
                        custo_total += subtotal
                        ingredientes_calculados.append({
                            "id": ing_id,
                            "nome": ing_nome,
                            "tipo": ing_tipo or "Recurso",
                            "quantidade": qtd,
                            "preco_unitario": unit_price,
                            "subtotal": subtotal,
                            "sem_cotacao": not has_price
                        })

                    if custo_total > 0 or venda > 0:
                        lucro = venda - custo_total
                        roi = (lucro / custo_total) * 100.0 if custo_total > 0 else 0.0
                        results.append({
                            "id": item_id,
                            "nome": nome,
                            "nivel": nivel,
                            "tipo": tipo or "Equipamento",
                            "custo": custo_total,
                            "venda": venda,
                            "lucro": lucro,
                            "roi": roi,
                            "sem_cotacao_count": sem_cotacao_count,
                            "ingredientes": ingredientes_calculados
                        })

                self.all_items = results
            except Exception as e:
                print(f"[ProfitRankingView] Erro ao carregar dados: {e}")
            finally:
                self._needs_reload = False
                self._is_loading = False
                worker_done[0] = True

        threading.Thread(target=worker, daemon=True).start()

        def check_completion():
            if worker_done[0]:
                self._apply_filters()
            else:
                self.after(50, check_completion)

        self.after(50, check_completion)

    def _apply_filters(self, reset_limit: bool = True):
        if reset_limit:
            self.display_limit = 60

        query = self.entry_search.get().strip().lower()
        lvl_choice = self.combo_lvl.get()
        status_choice = self.combo_status.get()
        sort_choice = self.combo_sort.get()

        filtered = []
        for it in self.all_items:
            if query and query not in it["nome"].lower():
                continue

            lvl = it["nivel"]
            if lvl_choice == "Nível 190 - 200" and not (190 <= lvl <= 200):
                continue
            elif lvl_choice == "Nível 150 - 189" and not (150 <= lvl <= 189):
                continue
            elif lvl_choice == "Nível 100 - 149" and not (100 <= lvl <= 149):
                continue
            elif lvl_choice == "Nível 1 - 99" and not (1 <= lvl <= 99):
                continue

            # Filtro por Margem
            if status_choice == "Apenas com Lucro" and it["lucro"] <= 0:
                continue
            elif status_choice == "Apenas com Prejuízo" and it["lucro"] > 0:
                continue

            filtered.append(it)

        # Ordenação
        if sort_choice == "Maior Lucro (Kamas)":
            filtered.sort(key=lambda x: x["lucro"], reverse=True)
        elif sort_choice == "Menor Lucro / Prejuízo":
            filtered.sort(key=lambda x: x["lucro"])
        elif sort_choice == "Maior Retorno (ROI %)":
            filtered.sort(key=lambda x: x["roi"], reverse=True)
        elif sort_choice == "Menor Retorno (ROI %)":
            filtered.sort(key=lambda x: x["roi"])

        self.filtered_list = filtered
        lucro_count = sum(1 for x in filtered if x["lucro"] > 0)
        total = len(filtered)
        visible = min(self.display_limit, total)
        self.lbl_count.configure(
            text=f"Exibindo {visible} de {total} itens ({lucro_count} lucrativos) em {self.current_server}"
        )
        self._render_rows()

        # Mantém ou atualiza o item selecionado no painel direito se disponível
        if self.selected_item:
            matching = next((x for x in filtered if x["id"] == self.selected_item["id"]), None)
            if matching:
                self.selected_item = matching
                self._render_detail_panel(matching)
            else:
                self._render_detail_placeholder()

    def _render_rows(self, append_only: bool = False):
        if append_only:
            if hasattr(self, "_bottom_widget") and self._bottom_widget and self._bottom_widget.winfo_exists():
                self._bottom_widget.destroy()
            start_idx = getattr(self, "_rendered_count", 0)
            end_idx = min(self.display_limit, len(self.filtered_list))
        else:
            for w in self.scroll_frame.winfo_children():
                w.destroy()

            self._selected_row_frame = None
            self._selected_btn = None
            self._rendered_count = 0
            start_idx = 0
            end_idx = min(self.display_limit, len(self.filtered_list))

            if not self.filtered_list:
                ctk.CTkLabel(
                    self.scroll_frame,
                    text="Nenhum item encontrado com os filtros selecionados.",
                    font=ctk.CTkFont(size=13),
                    text_color="gray"
                ).pack(pady=40)
                return

        # Renderiza a fatia necessária (inicial ou incremental)
        for idx in range(start_idx, end_idx):
            it = self.filtered_list[idx]
            is_locked = (not self.is_licensed) and (it["nivel"] > 60)
            is_selected = self.selected_item and self.selected_item["id"] == it["id"]

            if is_selected:
                row_bg = ("#DBEAFE", "#1E293B")
                border_color = "#3B82F6"
                border_width = 1
            else:
                row_bg = ("#F9FAFB", "#181825") if idx % 2 == 0 else ("#FFFFFF", "#1E1E2E")
                border_color = None
                border_width = 0

            row = ctk.CTkFrame(
                self.scroll_frame,
                fg_color=row_bg,
                height=38,
                corner_radius=4,
                border_width=border_width,
                border_color=border_color if border_width > 0 else None
            )
            row._row_idx = idx
            row.pack(fill="x", pady=1)
            row.pack_propagate(False)
            row.grid_columnconfigure(1, weight=1)

            if is_selected:
                self._selected_row_frame = row

            # Coluna 0: Ícone Oficial (30x30)
            icon = self.image_manager.get_image(it["id"], size=(30, 30), item_name=it["nome"])
            lbl_ico = ctk.CTkLabel(row, text="", image=icon, width=42)
            lbl_ico.grid(row=0, column=0, padx=(4, 2), sticky="w")

            # Coluna 1: Nome do Item + Nível & Categoria
            info_frame = ctk.CTkFrame(row, fg_color="transparent")
            info_frame.grid(row=0, column=1, padx=4, sticky="w")

            lbl_name = ctk.CTkLabel(
                info_frame,
                text=it["nome"],
                font=ctk.CTkFont(size=12, weight="bold"),
                anchor="w"
            )
            lbl_name.pack(side="left")

            lbl_sub = ctk.CTkLabel(
                info_frame,
                text=f"  (Nv. {it['nivel']} • {it['tipo']})",
                font=ctk.CTkFont(size=10),
                text_color="gray",
                anchor="w"
            )
            lbl_sub.pack(side="left")

            if it.get("sem_cotacao_count", 0) > 0:
                lbl_warn = ctk.CTkLabel(
                    info_frame,
                    text=f" ⚠️ {it['sem_cotacao_count']} sem preço",
                    font=ctk.CTkFont(size=9, weight="bold"),
                    text_color="#EF4444",
                    anchor="w"
                )
                lbl_warn.pack(side="left", padx=(4, 0))

            # Coluna 2: Custo de Craft
            lbl_custo = ctk.CTkLabel(
                row,
                text=f"{it['custo']:,.0f} K",
                width=110,
                anchor="e",
                font=ctk.CTkFont(size=11),
                text_color=("#4B5563", "#D1D5DB")
            )
            lbl_custo.grid(row=0, column=2, padx=4, sticky="e")

            # Coluna 3: Preço de Venda HDV
            lbl_venda = ctk.CTkLabel(
                row,
                text=f"{it['venda']:,.0f} K",
                width=110,
                anchor="e",
                font=ctk.CTkFont(size=11),
                text_color=("#2563EB", "#60A5FA")
            )
            lbl_venda.grid(row=0, column=3, padx=4, sticky="e")

            # Coluna 4: Lucro Líquido (Verde para lucro, Vermelho para prejuízo)
            is_profit = it["lucro"] >= 0
            lucro_text = f"+{it['lucro']:,.0f} K" if is_profit else f"{it['lucro']:,.0f} K"
            lucro_color = "#10B981" if is_profit else "#EF4444"

            lbl_lucro = ctk.CTkLabel(
                row,
                text=lucro_text,
                width=125,
                anchor="e",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=lucro_color
            )
            lbl_lucro.grid(row=0, column=4, padx=4, sticky="e")

            # Coluna 5: ROI %
            roi_text = f"{it['roi']:+.1f}%"
            roi_color = "#34D399" if is_profit else "#F87171"
            lbl_roi = ctk.CTkLabel(
                row,
                text=roi_text,
                width=75,
                anchor="e",
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=roi_color
            )
            lbl_roi.grid(row=0, column=5, padx=4, sticky="e")

            # Coluna 6: Botão de Inspecionar Receita
            if is_locked:
                btn_act = ctk.CTkButton(
                    row,
                    text="🔒 Bloq.",
                    width=75,
                    height=24,
                    font=ctk.CTkFont(size=10, weight="bold"),
                    fg_color="#4B5563",
                    state="disabled"
                )
            else:
                btn_act = ctk.CTkButton(
                    row,
                    text="Ver Receita",
                    width=75,
                    height=24,
                    font=ctk.CTkFont(size=10, weight="bold"),
                    fg_color="#059669" if is_selected else "#2563EB",
                    hover_color="#047857" if is_selected else "#1D4ED8",
                    command=lambda item=it, r_frame=row: self._select_item_detail(item, r_frame)
                )
                row._btn_act = btn_act
                if is_selected:
                    self._selected_btn = btn_act

            btn_act.grid(row=0, column=6, padx=(4, 8), sticky="e")

            # Permite clicar em qualquer lugar da linha para inspecionar no painel lateral
            if not is_locked:
                for widget in [row, lbl_ico, info_frame, lbl_name, lbl_sub, lbl_custo, lbl_venda, lbl_lucro, lbl_roi]:
                    widget.bind("<Button-1>", lambda e, item=it, r_frame=row: self._select_item_detail(item, r_frame))

        self._rendered_count = end_idx

        # Botão Carregar Mais ou Indicador de Fim
        if len(self.filtered_list) > self._rendered_count:
            remaining = len(self.filtered_list) - self._rendered_count
            batch = min(60, remaining)
            self._bottom_widget = ctk.CTkButton(
                self.scroll_frame,
                text=f"⬇️ Carregar Mais (+{batch} itens)  [Exibindo {self._rendered_count} de {len(self.filtered_list)}]",
                height=36,
                font=ctk.CTkFont(size=12, weight="bold"),
                fg_color="#2563EB",
                hover_color="#1D4ED8",
                command=self._on_load_more
            )
            self._bottom_widget.pack(fill="x", padx=4, pady=(8, 12))
        elif len(self.filtered_list) > 0:
            self._bottom_widget = ctk.CTkLabel(
                self.scroll_frame,
                text=f"✓ Todos os {len(self.filtered_list)} itens carregados",
                font=ctk.CTkFont(size=11),
                text_color="gray"
            )
            self._bottom_widget.pack(pady=10)

    def _on_load_more(self):
        """Carrega o próximo lote de 60 itens adicionando ao fim da lista sem destruir o que já está na tela."""
        self.display_limit += 60
        total = len(self.filtered_list)
        visible = min(self.display_limit, total)
        lucro_count = sum(1 for x in self.filtered_list if x["lucro"] > 0)
        self.lbl_count.configure(
            text=f"Exibindo {visible} de {total} itens ({lucro_count} lucrativos) em {self.current_server}"
        )
        self._render_rows(append_only=True)

    def _select_item_detail(self, item: Dict[str, Any], row_frame: Optional[ctk.CTkFrame] = None):
        """Seleciona o item e atualiza o painel de detalhes à direita instantaneamente."""
        self.selected_item = item

        # Restaura estilo da linha anterior
        if self._selected_row_frame and self._selected_row_frame.winfo_exists():
            prev_idx = getattr(self._selected_row_frame, "_row_idx", 0)
            orig_bg = ("#F9FAFB", "#181825") if prev_idx % 2 == 0 else ("#FFFFFF", "#1E1E2E")
            self._selected_row_frame.configure(
                fg_color=orig_bg,
                border_width=0
            )

        # Restaura o botão da linha anterior para azul
        if self._selected_btn and self._selected_btn.winfo_exists():
            self._selected_btn.configure(
                fg_color="#2563EB",
                hover_color="#1D4ED8"
            )

        # Destaca a nova linha selecionada
        if row_frame and row_frame.winfo_exists():
            row_frame.configure(
                fg_color=("#DBEAFE", "#1E293B"),
                border_width=1,
                border_color="#3B82F6"
            )
            self._selected_row_frame = row_frame

            # Destaca o botão da nova linha em verde
            new_btn = getattr(row_frame, "_btn_act", None)
            if new_btn and new_btn.winfo_exists():
                new_btn.configure(
                    fg_color="#059669",
                    hover_color="#047857"
                )
                self._selected_btn = new_btn
            else:
                self._selected_btn = None

        self._render_detail_panel(item)

    def _render_detail_placeholder(self):
        """Exibe mensagem informativa quando nenhum item está selecionado."""
        for w in self.detail_col.winfo_children():
            w.destroy()

        placeholder = ctk.CTkFrame(self.detail_col, fg_color="transparent")
        placeholder.pack(fill="both", expand=True, padx=20, pady=60)

        ctk.CTkLabel(placeholder, text="🔍", font=ctk.CTkFont(size=42)).pack(pady=(0, 10))
        ctk.CTkLabel(
            placeholder,
            text="Inspecionar Receita",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=("#111827", "#F8F8F2")
        ).pack(pady=(0, 6))
        ctk.CTkLabel(
            placeholder,
            text="Clique em qualquer item na tabela ao lado para visualizar a receita completa, custos detalhados por ingrediente e copiar a lista de compras sem sair desta tela.",
            font=ctk.CTkFont(size=12),
            text_color="gray",
            wraplength=320,
            justify="center"
        ).pack()

    def _render_detail_panel(self, item: Dict[str, Any]):
        """Renderiza a receita detalhada do item no painel lateral direito."""
        for w in self.detail_col.winfo_children():
            w.destroy()

        # 1. Cabeçalho do Item (Ícone 44x44 + Nome + Nível + Categoria)
        header = ctk.CTkFrame(self.detail_col, fg_color=("#D1D5DB", "#1E1E2E"), corner_radius=6)
        header.pack(fill="x", padx=8, pady=(8, 6))

        icon = self.image_manager.get_image(item["id"], size=(44, 44), item_name=item["nome"])
        lbl_ico = ctk.CTkLabel(header, text="", image=icon, width=50)
        lbl_ico.pack(side="left", padx=8, pady=8)

        info = ctk.CTkFrame(header, fg_color="transparent")
        info.pack(side="left", fill="both", expand=True, padx=(0, 8), pady=6)

        ctk.CTkLabel(
            info,
            text=item["nome"],
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w",
            wraplength=280
        ).pack(anchor="w")

        ctk.CTkLabel(
            info,
            text=f"Nível {item['nivel']} • {item['tipo']}",
            font=ctk.CTkFont(size=11),
            text_color="gray",
            anchor="w"
        ).pack(anchor="w")

        # 2. Cartões de Resumo Financeiro
        stats_frame = ctk.CTkFrame(self.detail_col, fg_color="transparent")
        stats_frame.pack(fill="x", padx=8, pady=(0, 6))
        stats_frame.grid_columnconfigure((0, 1), weight=1)

        # Custo de Craft
        card_cost = ctk.CTkFrame(stats_frame, fg_color=("#F3F4F6", "#11111B"), corner_radius=6)
        card_cost.grid(row=0, column=0, padx=2, pady=2, sticky="nsew")
        ctk.CTkLabel(card_cost, text="CUSTO CRAFT", font=ctk.CTkFont(size=9, weight="bold"), text_color="gray").pack(pady=(4, 0))
        ctk.CTkLabel(card_cost, text=f"{item['custo']:,.0f} K", font=ctk.CTkFont(size=12, weight="bold")).pack(pady=(0, 4))

        # Preço HDV
        card_venda = ctk.CTkFrame(stats_frame, fg_color=("#F3F4F6", "#11111B"), corner_radius=6)
        card_venda.grid(row=0, column=1, padx=2, pady=2, sticky="nsew")
        ctk.CTkLabel(card_venda, text="PREÇO HDV", font=ctk.CTkFont(size=9, weight="bold"), text_color="gray").pack(pady=(4, 0))
        ctk.CTkLabel(card_venda, text=f"{item['venda']:,.0f} K", font=ctk.CTkFont(size=12, weight="bold"), text_color="#3B82F6").pack(pady=(0, 4))

        # Lucro Líquido
        is_profit = item["lucro"] >= 0
        lucro_color = "#10B981" if is_profit else "#EF4444"
        lucro_str = f"+{item['lucro']:,.0f} K" if is_profit else f"{item['lucro']:,.0f} K"

        card_lucro = ctk.CTkFrame(stats_frame, fg_color=("#F3F4F6", "#11111B"), corner_radius=6)
        card_lucro.grid(row=1, column=0, padx=2, pady=2, sticky="nsew")
        ctk.CTkLabel(card_lucro, text="MARGEM LÍQUIDA", font=ctk.CTkFont(size=9, weight="bold"), text_color="gray").pack(pady=(4, 0))
        ctk.CTkLabel(card_lucro, text=lucro_str, font=ctk.CTkFont(size=12, weight="bold"), text_color=lucro_color).pack(pady=(0, 4))

        # Retorno ROI
        card_roi = ctk.CTkFrame(stats_frame, fg_color=("#F3F4F6", "#11111B"), corner_radius=6)
        card_roi.grid(row=1, column=1, padx=2, pady=2, sticky="nsew")
        ctk.CTkLabel(card_roi, text="RETORNO (ROI)", font=ctk.CTkFont(size=9, weight="bold"), text_color="gray").pack(pady=(4, 0))
        ctk.CTkLabel(card_roi, text=f"{item['roi']:+.1f}%", font=ctk.CTkFont(size=12, weight="bold"), text_color=lucro_color).pack(pady=(0, 4))

        # Alerta se houver recursos sem cotação
        if item.get("sem_cotacao_count", 0) > 0:
            warn_card = ctk.CTkFrame(self.detail_col, fg_color=("#FEE2E2", "#3B1115"), corner_radius=6)
            warn_card.pack(fill="x", padx=8, pady=(0, 6))
            ctk.CTkLabel(
                warn_card,
                text=f"⚠️ {item['sem_cotacao_count']} recurso(s) sem cotação (custo de craft parcial)",
                font=ctk.CTkFont(size=10, weight="bold"),
                text_color=("#DC2626", "#FCA5A5")
            ).pack(padx=6, pady=4)

        # 3. Seção de Ingredientes
        ing_header = ctk.CTkFrame(self.detail_col, fg_color="transparent")
        ing_header.pack(fill="x", padx=10, pady=(4, 2))
        ctk.CTkLabel(
            ing_header,
            text=f"📦 Ingredientes da Receita ({len(item.get('ingredientes', []))})",
            font=ctk.CTkFont(size=12, weight="bold")
        ).pack(side="left")

        # Lista Rolável de Ingredientes
        scroll_ings = ctk.CTkScrollableFrame(self.detail_col, fg_color="transparent")
        scroll_ings.pack(fill="both", expand=True, padx=6, pady=2)
        scroll_ings.grid_columnconfigure(1, weight=1)

        for idx, ing in enumerate(item.get("ingredientes", [])):
            is_unquoted = ing.get("sem_cotacao", False)

            if is_unquoted:
                ing_bg = ("#FEE2E2", "#2B1115")
            else:
                ing_bg = ("#F9FAFB", "#181825") if idx % 2 == 0 else ("#FFFFFF", "#1E1E2E")

            row = ctk.CTkFrame(scroll_ings, fg_color=ing_bg, height=34, corner_radius=4)
            row.pack(fill="x", pady=1)
            row.pack_propagate(False)
            row.grid_columnconfigure(1, weight=1)

            # Ícone do Ingrediente (24x24)
            ing_icon = self.image_manager.get_image(ing["id"], size=(24, 24), item_name=ing["nome"])
            lbl_ing_ico = ctk.CTkLabel(row, text="", image=ing_icon, width=32)
            lbl_ing_ico.grid(row=0, column=0, padx=2, sticky="w")

            # Nome + Quantidade
            name_box = ctk.CTkFrame(row, fg_color="transparent")
            name_box.grid(row=0, column=1, padx=2, sticky="w")

            qtd_color = "#EF4444" if is_unquoted else ("#2563EB", "#60A5FA")
            name_color = "#EF4444" if is_unquoted else ("#111827", "#F8F8F2")

            ctk.CTkLabel(
                name_box,
                text=f"{ing['quantidade']}x",
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=qtd_color
            ).pack(side="left", padx=(0, 4))

            ctk.CTkLabel(
                name_box,
                text=ing["nome"],
                font=ctk.CTkFont(size=11, weight="bold" if is_unquoted else "normal"),
                text_color=name_color,
                anchor="w"
            ).pack(side="left")

            # Preço Unitário & Subtotal
            price_box = ctk.CTkFrame(row, fg_color="transparent")
            price_box.grid(row=0, column=2, padx=4, sticky="e")

            if is_unquoted:
                ctk.CTkLabel(
                    price_box,
                    text="Sem Cotação",
                    font=ctk.CTkFont(size=10, weight="bold"),
                    text_color="#EF4444",
                    anchor="e"
                ).pack(anchor="e")

                ctk.CTkLabel(
                    price_box,
                    text="(preço ausente)",
                    font=ctk.CTkFont(size=9),
                    text_color="#F87171",
                    anchor="e"
                ).pack(anchor="e")
            else:
                ctk.CTkLabel(
                    price_box,
                    text=f"{ing['subtotal']:,.0f} K",
                    font=ctk.CTkFont(size=11, weight="bold"),
                    anchor="e"
                ).pack(anchor="e")

                ctk.CTkLabel(
                    price_box,
                    text=f"({ing['preco_unitario']:,.0f} K/un)",
                    font=ctk.CTkFont(size=9),
                    text_color="gray",
                    anchor="e"
                ).pack(anchor="e")

        # 4. Ações no Rodapé do Painel
        action_bar = ctk.CTkFrame(self.detail_col, fg_color=("#D1D5DB", "#1E1E2E"), corner_radius=6)
        action_bar.pack(fill="x", padx=8, pady=(4, 8))

        btn_copy = ctk.CTkButton(
            action_bar,
            text="📋 Copiar Lista de Compras",
            height=28,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#059669",
            hover_color="#047857"
        )
        btn_copy.configure(command=lambda it=item, b=btn_copy: self._copy_shopping_list(it, b))
        btn_copy.pack(fill="x", padx=6, pady=(6, 3))

        btn_open_tab1 = ctk.CTkButton(
            action_bar,
            text="↗️ Abrir no Simulador Principal",
            height=26,
            font=ctk.CTkFont(size=10),
            fg_color="#374151",
            hover_color="#4B5563",
            command=lambda item_id=item["id"]: self.on_select_item(item_id)
        )
        btn_open_tab1.pack(fill="x", padx=6, pady=(0, 6))

    def _copy_shopping_list(self, item: Dict[str, Any], btn: ctk.CTkButton):
        """Copia a lista formatada de compras para a área de transferência."""
        lines = [f"=== Lista de Craft: {item['nome']} (Nv. {item['nivel']}) ==="]
        for ing in item.get("ingredientes", []):
            if ing.get("sem_cotacao"):
                lines.append(f"{ing['quantidade']}x {ing['nome']} (⚠️ Sem Cotação)")
            else:
                lines.append(f"{ing['quantidade']}x {ing['nome']}")
        if item.get("sem_cotacao_count", 0) > 0:
            lines.append(f"Custo Estimado Parcial: {item['custo']:,.0f} Kamas ({item['sem_cotacao_count']} recurso(s) sem cotação)")
        else:
            lines.append(f"Custo Estimado: {item['custo']:,.0f} Kamas")
        text = "\n".join(lines)

        try:
            self.clipboard_clear()
            self.clipboard_append(text)
            self.update()
            orig_text = btn.cget("text")
            btn.configure(text="✅ Copiado para a Área de Transferência!")
            self.after(2000, lambda: btn.configure(text=orig_text))
        except Exception as e:
            print(f"Erro ao copiar para clipboard: {e}")


class ProfitRankingModal(ctk.CTkToplevel):
    """Wrapper para compatibilidade caso acionado em janela separada."""
    def __init__(
        self,
        parent,
        repository: CraftRepository,
        engine: CraftEngine,
        current_server: str,
        is_licensed: bool,
        on_select_item: Callable[[int], None]
    ):
        super().__init__(parent)
        self.title(f"🏆 Melhores Lucros de Crafting - Servidor {current_server}")
        self.geometry("1100x680")
        self.minsize(900, 520)

        view = ProfitRankingView(
            self,
            repository=repository,
            engine=engine,
            current_server=current_server,
            is_licensed=is_licensed,
            on_select_item=lambda item_id: (on_select_item(item_id), self.destroy())
        )
        view.pack(fill="both", expand=True, padx=12, pady=12)
        view.refresh_if_needed()
