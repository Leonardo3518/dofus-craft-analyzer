"""
craft_analyzer/ui/app.py
Janela Principal da Aplicação com CustomTkinter.
Integra alternância fluida entre Recursos & Crafting e Stuff Creator, cotações HDV, servidores e análise financeira.
"""

from pathlib import Path
from tkinter import messagebox, simpledialog
from typing import Dict, Optional
import customtkinter as ctk

from craft_analyzer.config import DB_PATH, DEFAULT_HDV_CSV
from craft_analyzer.database.repository import CraftRepository
from craft_analyzer.engine.craft_engine import CraftEngine
from craft_analyzer.engine.models import CraftAnalysis
from craft_analyzer.market.hdv_parser import HDVParser
from craft_analyzer.market.online_sync import OnlineSyncService
from craft_analyzer.market.pricing_strategy import PricingMode
from craft_analyzer.stuff.engine import StuffEngine
from craft_analyzer.licensing.client import LicenseClient
from craft_analyzer.licensing.models import LicenseInfo
from craft_analyzer.ui.image_manager import ImageManager
from craft_analyzer.ui.components.search_view import SearchView
from craft_analyzer.ui.components.recipe_view import RecipeView
from craft_analyzer.ui.components.summary_panel import SummaryPanel
from craft_analyzer.ui.components.category_breakdown import CategoryBreakdown
from craft_analyzer.ui.components.license_footer import LicenseFooter
from craft_analyzer.ui.components.profit_ranking_modal import ProfitRankingModal, ProfitRankingView
from craft_analyzer.ui.components.splash_screen import SplashScreen
from craft_analyzer.ui.stuff.stuff_view import StuffView
from craft_analyzer.updater.auto_updater import AutoUpdater


class CraftAnalyzerApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Configurações da Janela Principal
        self.title("Dofus Craft Analyzer & Stuff Creator")
        self.geometry("1300x820")
        self.minsize(1080, 680)

        # Ícone da Aplicação
        self._apply_icon()

        # Aparência moderna
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # Camadas de Dados, Mercado, Craft e Stuff Creator
        self.repository = CraftRepository(DB_PATH)
        self.engine = CraftEngine(self.repository)
        self.stuff_engine = StuffEngine(self.repository)
        self.hdv_parser = HDVParser(self.repository)
        self.sync_service = OnlineSyncService(self.repository)
        self.image_manager = ImageManager.get_instance()
        self.license_client = LicenseClient()

        # Gerenciador de Atualizações Automáticas (GitHub Releases)
        self.updater = AutoUpdater(self)
        self.updater.cleanup_old_executables()
        self.after(3000, lambda: self.updater.check_for_updates_async(silencioso=True))

        # Estado da Aplicação
        self.current_server: str = self.sync_service.get_active_server()
        self.current_item_id: Optional[int] = None
        self.current_quantity: int = 1
        self.current_mode: PricingMode = PricingMode.DECOMPOSITION
        self.manual_overrides: Dict[int, float] = {}
        self.manual_sale_price: Optional[float] = None
        self.current_analysis: Optional[CraftAnalysis] = None

        # Oculta a janela principal durante a exibição do Splash Screen
        self.withdraw()
        self._build_layout()
        self.splash = SplashScreen(self, on_complete=self._on_splash_complete)

    def _get_icon_ico_path(self) -> Optional[Path]:
        import sys
        candidates = [
            getattr(sys, "_MEIPASS", None) and Path(sys._MEIPASS) / "assets" / "icon.ico",
            Path(__file__).resolve().parent.parent.parent / "assets" / "icon.ico",
            Path.cwd() / "assets" / "icon.ico",
        ]
        for c in candidates:
            if c and c.exists():
                return c
        return None

    def _get_icon_png_path(self) -> Optional[Path]:
        import sys
        candidates = [
            getattr(sys, "_MEIPASS", None) and Path(sys._MEIPASS) / "assets" / "icon.png",
            Path(__file__).resolve().parent.parent.parent / "assets" / "icon.png",
            Path.cwd() / "assets" / "icon.png",
        ]
        for c in candidates:
            if c and c.exists():
                return c
        return None

    def _apply_icon(self):
        try:
            ico = self._get_icon_ico_path()
            if ico:
                self.iconbitmap(str(ico))
        except Exception:
            pass

    def _on_splash_complete(self):
        """Acionado assim que a tela de splash conclui a animação de carregamento."""
        self.deiconify()
        self._apply_icon()
        self.after(150, self._apply_icon)
        self.select_item(17572)

    def _build_layout(self):
        # 1. Barra de Topo com Logo, Abas, Seletor de Servidor e Sincronização Online
        top_bar = ctk.CTkFrame(self, height=52, corner_radius=0, fg_color=("#E5E7EB", "#181825"))
        top_bar.pack(fill="x", side="top")

        # Logo Oficial na barra de topo
        logo_icon = None
        try:
            from PIL import Image
            png_p = self._get_icon_png_path()
            if png_p and png_p.exists():
                pil_img = Image.open(png_p).resize((28, 28), Image.Resampling.LANCZOS)
                logo_icon = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(28, 28))
        except Exception:
            logo_icon = None

        if logo_icon:
            lbl_logo = ctk.CTkLabel(
                top_bar,
                text=" Dofus Craft Analyzer",
                image=logo_icon,
                compound="left",
                font=ctk.CTkFont(size=16, weight="bold"),
                text_color=("#111827", "#F8F8F2")
            )
        else:
            lbl_logo = ctk.CTkLabel(
                top_bar,
                text="⚔️ Dofus Craft Analyzer",
                font=ctk.CTkFont(size=16, weight="bold"),
                text_color=("#111827", "#F8F8F2")
            )
        lbl_logo.pack(side="left", padx=15, pady=8)

        # Seletor de Abas Principal (Recursos/Crafting vs Melhores Lucros vs Stuff Creator)
        self.seg_tabs = ctk.CTkSegmentedButton(
            top_bar,
            values=["📦 Recursos & Crafting", "🏆 Melhores Lucros", "🛠️ Stuff Creator"],
            command=self.handle_tab_change,
            height=30,
            font=ctk.CTkFont(size=11, weight="bold")
        )
        self.seg_tabs.set("📦 Recursos & Crafting")
        self.seg_tabs.pack(side="left", padx=(10, 15))

        # Seletor de Servidor
        lbl_srv = ctk.CTkLabel(top_bar, text="🌐 Servidor:", font=ctk.CTkFont(size=12, weight="bold"))
        lbl_srv.pack(side="left", padx=(0, 4))

        self.combo_server = ctk.CTkOptionMenu(
            top_bar,
            values=self.sync_service.get_servers_list(),
            height=28,
            width=120,
            command=self.handle_server_change
        )
        self.combo_server.set(self.current_server)
        self.combo_server.pack(side="left", padx=(0, 10))

        # Botão de Sincronizar Online
        self.btn_sync_online = ctk.CTkButton(
            top_bar,
            text="☁️ Sincronizar Preços",
            height=28,
            fg_color="#059669",
            hover_color="#047857",
            command=self.handle_sync_online
        )
        self.btn_sync_online.pack(side="left", padx=4)

        # Contadores da base (Compacto e elegante para nunca cortar na barra)
        self.lbl_stats = ctk.CTkLabel(top_bar, text="", text_color="gray", font=ctk.CTkFont(size=11))
        self.lbl_stats.pack(side="right", padx=12)
        self._update_stats_label()

        # Rodapé Fixo com Chave de Licença, Status e HWID
        self.license_footer = LicenseFooter(
            self,
            license_client=self.license_client,
            on_license_updated=self.handle_license_updated
        )
        self.license_footer.pack(fill="x", side="bottom")

        # Container Central de Abas com Geometria Fixa (Zero Piscar de Tela)
        self.tab_container = ctk.CTkFrame(self, fg_color="transparent")
        self.tab_container.pack(fill="both", expand=True, padx=10, pady=(10, 5))
        self.tab_container.grid_rowconfigure(0, weight=1)
        self.tab_container.grid_columnconfigure(0, weight=1)

        # 2. Container Central da Aba Recursos & Crafting
        self.main_craft_content = ctk.CTkFrame(self.tab_container, fg_color="transparent")
        self.main_craft_content.grid(row=0, column=0, sticky="nsew")

        # Coluna Esquerda: Pesquisa e Agrupamento por Categoria (330px)
        left_col = ctk.CTkFrame(self.main_craft_content, width=330, fg_color="transparent")
        left_col.pack(side="left", fill="y", padx=(0, 8))
        left_col.pack_propagate(False)

        self.search_view = SearchView(
            left_col,
            repository=self.repository,
            on_select_item=self.select_item
        )
        self.search_view.pack(fill="both", expand=True, pady=(0, 8))

        # Altura ajustada para 170px para dar 50px a mais de espaço vertical para os itens de pesquisa
        self.category_breakdown = CategoryBreakdown(left_col, height=170)
        self.category_breakdown.pack(fill="x", side="bottom")

        # Coluna Direita: Painel de Resumo Financeiro (300px) - PACK ANTES DO CENTRO!
        right_col = ctk.CTkFrame(self.main_craft_content, width=300, fg_color="transparent")
        right_col.pack(side="right", fill="y")
        right_col.pack_propagate(False)

        self.summary_panel = SummaryPanel(
            right_col,
            on_quantity_change=self.handle_quantity_change,
            on_mode_change=self.handle_mode_change,
            on_sale_price_change=self.handle_sale_price_change
        )
        self.summary_panel.pack(fill="both", expand=True)

        # Coluna Central: Tabela de Ingredientes (Expansível) - PACK DEPOIS PARA PREENCHER O MEIO!
        center_col = ctk.CTkFrame(self.main_craft_content, fg_color="transparent")
        center_col.pack(side="left", fill="both", expand=True, padx=(0, 8))

        self.recipe_view = RecipeView(center_col)
        self.recipe_view.pack(fill="both", expand=True)

        # 3. Aba de Melhores Lucros (Embutida no Programa)
        self.ranking_view = ProfitRankingView(
            self.tab_container,
            repository=self.repository,
            engine=self.engine,
            current_server=self.current_server,
            is_licensed=self.license_client.current_license.is_valid,
            on_select_item=self.handle_select_from_ranking
        )
        self.ranking_view.grid(row=0, column=0, sticky="nsew")

        # 4. Container da Aba Stuff Creator
        self.stuff_view = StuffView(
            self.tab_container,
            engine=self.stuff_engine,
            current_server=self.current_server
        )
        self.stuff_view.grid(row=0, column=0, sticky="nsew")

        # Inicialmente exibe a aba de Recursos & Crafting no topo da pilha
        self.main_craft_content.tkraise()

    def handle_license_updated(self, info: LicenseInfo):
        """Callback acionado sempre que a licença é verificada ou ativada."""
        if hasattr(self, "ranking_view"):
            self.ranking_view.set_licensed(info.is_valid)

    def handle_tab_change(self, choice: str):
        """Alterna instantaneamente e suavemente entre as abas sem qualquer piscar na tela."""
        if choice == "📦 Recursos & Crafting":
            self.main_craft_content.tkraise()
        elif choice == "🏆 Melhores Lucros":
            self.ranking_view.tkraise()
            self.ranking_view.refresh_if_needed()
        elif choice == "🛠️ Stuff Creator":
            self.stuff_view.tkraise()

    def handle_select_from_ranking(self, item_id: int):
        """Acionado ao clicar em 'Ver Receita' no ranking: volta para Recursos & Crafting e seleciona o item."""
        self.seg_tabs.set("📦 Recursos & Crafting")
        self.handle_tab_change("📦 Recursos & Crafting")
        self.select_item(item_id)

    def _update_stats_label(self):
        stats = self.repository.count_summary(servidor=self.current_server)
        stats_text = f"🔨 {stats['receitas']:,} receitas • 🏷️ {stats['hdv_precos']:,} cotações"
        self.lbl_stats.configure(text=stats_text)

    def handle_server_change(self, new_server: str):
        self.current_server = new_server
        self.sync_service.set_active_server(new_server)
        self._update_stats_label()
        self.recalculate()
        if hasattr(self, "stuff_view"):
            self.stuff_view.set_server(new_server)
        if hasattr(self, "ranking_view"):
            self.ranking_view.set_server(new_server)

    def handle_sync_online(self):
        """Baixa a planilha de cotações online para o servidor ativo."""
        url = self.sync_service.get_server_url(self.current_server)
        if not url:
            new_url = simpledialog.askstring(
                "Configurar Planilha Online",
                f"Nenhum link configurado para o servidor '{self.current_server}'.\n\n"
                f"Cole abaixo a URL pública da planilha (Google Sheets ou link direto de CSV/Excel):",
                parent=self
            )
            if not new_url:
                return
            self.sync_service.set_server_url(self.current_server, new_url)

        self.btn_sync_online.configure(text="⏳ Baixando...", state="disabled")
        self.update_idletasks()

        success, msg, stats = self.sync_service.sync_server_prices(self.current_server)

        self.btn_sync_online.configure(text="☁️ Sincronizar Preços Online", state="normal")
        if success:
            messagebox.showinfo("Sincronização Concluída", msg)
            self._update_stats_label()
            self.recalculate()
            if hasattr(self, "stuff_view"):
                self.stuff_view.recalculate()
            if hasattr(self, "ranking_view"):
                self.ranking_view.set_server(self.current_server)
        else:
            messagebox.showerror("Falha na Sincronização", msg)

    def handle_open_profit_ranking(self):
        """Alterna para a aba de melhores lucros."""
        self.seg_tabs.set("🏆 Melhores Lucros")
        self.handle_tab_change("🏆 Melhores Lucros")

    def select_item(self, item_id: int):
        # Controle de acesso Freemium / Demonstração
        if not self.license_client.current_license.is_valid:
            item_info = self.repository.get_item(item_id)
            if item_info and item_info.get("nivel", 0) > 60:
                messagebox.showwarning(
                    "🔒 Recurso Exclusivo para Assinantes",
                    f"O item '{item_info.get('nome')}' é de nível {item_info.get('nivel')}.\n\n"
                    "No modo de demonstração, estão disponíveis receitas até o nível 60.\n\n"
                    "Para liberar todos os equipamentos, armas e itens do jogo (níveis 61 a 200), "
                    "ative sua chave de licença no rodapé ou clique em '🛒 Adquirir Chave'!",
                    parent=self
                )
                return

        self.current_item_id = item_id
        self.manual_overrides.clear()
        self.manual_sale_price = None
        self.recalculate()

    def recalculate(self):
        if not self.current_item_id:
            return

        self.current_analysis = self.engine.analyze_craft(
            item_id=self.current_item_id,
            quantity=self.current_quantity,
            pricing_mode=self.current_mode,
            manual_overrides=self.manual_overrides,
            sale_price=self.manual_sale_price,
            servidor=self.current_server
        )

        self.recipe_view.render_recipe(self.current_analysis)
        self.summary_panel.render_summary(self.current_analysis)

        if self.current_analysis:
            self.category_breakdown.render_subtotals(
                self.current_analysis.subtotais_categoria,
                self.current_analysis.custo_total_craft
            )

    def handle_quantity_change(self, new_quantity: int):
        self.current_quantity = max(1, new_quantity)
        self.recalculate()

    def handle_mode_change(self, new_mode: PricingMode):
        self.current_mode = new_mode
        self.recalculate()

    def handle_sale_price_change(self, new_sale_price: float):
        self.manual_sale_price = new_sale_price
        self.recalculate()
