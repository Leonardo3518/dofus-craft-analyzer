"""
craft_analyzer/ui/components/splash_screen.py
Tela de carregamento profissional (Splash Screen) ao iniciar a aplicação.
"""

from pathlib import Path
from typing import Callable
import customtkinter as ctk


class SplashScreen(ctk.CTkToplevel):
    def __init__(self, parent, on_complete: Callable[[], None]):
        super().__init__(parent)
        self.on_complete = on_complete

        # Janela sem bordas padrão do Windows e sempre no topo
        self.overrideredirect(True)
        self.attributes("-topmost", True)

        width = 460
        height = 240

        # Centraliza na tela
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        x = (screen_w - width) // 2
        y = (screen_h - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")

        self.configure(fg_color=("#181825", "#11111B"))
        self._build_ui()
        self._animate(0.0)

    def _build_ui(self):
        container = ctk.CTkFrame(
            self,
            fg_color=("#1E1E2E", "#181825"),
            corner_radius=12,
            border_width=1,
            border_color=("#313244", "#282A36")
        )
        container.pack(fill="both", expand=True, padx=2, pady=2)

        # Ícone / Título
        icon_img = None
        try:
            from PIL import Image
            import sys
            candidates = [
                getattr(sys, "_MEIPASS", None) and Path(sys._MEIPASS) / "assets" / "icon.png",
                Path(__file__).resolve().parent.parent.parent.parent / "assets" / "icon.png",
                Path.cwd() / "assets" / "icon.png",
            ]
            icon_p = next((c for c in candidates if c and c.exists()), None)
            if icon_p:
                pil_img = Image.open(icon_p).resize((72, 72), Image.Resampling.LANCZOS)
                icon_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(72, 72))
        except Exception:
            icon_img = None

        if icon_img:
            lbl_icon = ctk.CTkLabel(container, image=icon_img, text="")
        else:
            lbl_icon = ctk.CTkLabel(
                container,
                text="⚔️",
                font=ctk.CTkFont(size=36)
            )
        lbl_icon.pack(pady=(16, 4))

        lbl_title = ctk.CTkLabel(
            container,
            text="Dofus Craft Analyzer",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#F8F8F2"
        )
        lbl_title.pack()

        lbl_sub = ctk.CTkLabel(
            container,
            text="Calculadora de Mercado, Lucro & Stuff Creator • v1.0.0",
            font=ctk.CTkFont(size=11),
            text_color="#9CA3AF"
        )
        lbl_sub.pack(pady=(2, 18))

        # Barra de Progresso
        self.prog_bar = ctk.CTkProgressBar(
            container,
            width=360,
            height=10,
            corner_radius=5,
            progress_color="#3B82F6"
        )
        self.prog_bar.set(0.0)
        self.prog_bar.pack(pady=(0, 8))

        self.lbl_status = ctk.CTkLabel(
            container,
            text="Carregando banco de dados e receitas...",
            font=ctk.CTkFont(size=10),
            text_color="#6B7280"
        )
        self.lbl_status.pack()

    def _animate(self, val: float):
        if val < 1.0:
            val += 0.15
            self.prog_bar.set(val)
            if val > 0.4:
                self.lbl_status.configure(text="Indexando cotações de mercado e conjuntos...")
            if val > 0.8:
                self.lbl_status.configure(text="Inicializando interface...")
            self.after(60, lambda: self._animate(val))
        else:
            self.prog_bar.set(1.0)
            self.after(120, self._finish)

    def _finish(self):
        try:
            self.destroy()
        except Exception:
            pass
        if self.on_complete:
            self.on_complete()
