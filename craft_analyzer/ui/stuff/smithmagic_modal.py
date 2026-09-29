"""
craft_analyzer/ui/stuff/smithmagic_modal.py
Janela modal para ajuste fino de atributos e adição de Exomagia (+PA, +PM, +Alcance) no equipamento (Estilo DofusBook).
"""

from typing import Callable, Dict
import customtkinter as ctk

from craft_analyzer.stuff.models import EquippedItem
from craft_analyzer.ui.image_manager import ImageManager


class SmithmagicModal(ctk.CTkToplevel):
    def __init__(
        self,
        master,
        item: EquippedItem,
        on_save: Callable[[EquippedItem], None]
    ):
        super().__init__(master)
        self.item = item
        self.on_save = on_save
        self.image_manager = ImageManager.get_instance()

        # Cópia temporária do estado de Exo
        self.exo_pa = getattr(item, "exo_pa", 0)
        self.exo_pm = getattr(item, "exo_pm", 0)
        self.exo_alcance = getattr(item, "exo_alcance", 0)
        self.stat_entries: Dict[str, ctk.CTkEntry] = {}

        self.title("Smithmagic per item - Forjamagia & Exomagia")
        self.geometry("680x560")
        self.minsize(600, 480)
        self.transient(master)
        self.grab_set()

        self._build_ui()

    def _build_ui(self):
        # 1. Cabeçalho com Ícone, Nome e Botões Rápidos de Exo (+PA, +PM, +Alcance)
        top_frame = ctk.CTkFrame(self, fg_color=("#E5E7EB", "#181825"), height=90, corner_radius=0)
        top_frame.pack(fill="x", side="top")

        # Imagem e Nome
        icon = self.image_manager.get_image(self.item.item_id, size=(52, 52), item_name=self.item.name)
        lbl_icon = ctk.CTkLabel(top_frame, text="", image=icon, width=60, height=60)
        lbl_icon.pack(side="left", padx=(16, 12), pady=12)

        info_frame = ctk.CTkFrame(top_frame, fg_color="transparent")
        info_frame.pack(side="left", fill="y", pady=16)

        lbl_name = ctk.CTkLabel(
            info_frame,
            text=self.item.name,
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#84CC16"  # Verde lima estilo DofusBook
        )
        lbl_name.pack(anchor="w")

        lbl_sub = ctk.CTkLabel(
            info_frame,
            text=f"Nível {self.item.level} • {self.item.type_name}",
            font=ctk.CTkFont(size=11),
            text_color="#9CA3AF"
        )
        lbl_sub.pack(anchor="w")

        # Botões Rápidos de Exo (+PA, +PM, +RANGE)
        exo_buttons_frame = ctk.CTkFrame(top_frame, fg_color="transparent")
        exo_buttons_frame.pack(side="right", padx=16, pady=16)

        self.btn_exo_pa = ctk.CTkButton(
            exo_buttons_frame,
            text="+ AP",
            font=ctk.CTkFont(size=12, weight="bold"),
            width=65,
            height=32,
            border_width=2,
            command=self._toggle_exo_pa
        )
        self.btn_exo_pa.pack(side="left", padx=3)

        self.btn_exo_pm = ctk.CTkButton(
            exo_buttons_frame,
            text="+ MP",
            font=ctk.CTkFont(size=12, weight="bold"),
            width=65,
            height=32,
            border_width=2,
            command=self._toggle_exo_pm
        )
        self.btn_exo_pm.pack(side="left", padx=3)

        self.btn_exo_al = ctk.CTkButton(
            exo_buttons_frame,
            text="+ RANGE",
            font=ctk.CTkFont(size=12, weight="bold"),
            width=75,
            height=32,
            border_width=2,
            command=self._toggle_exo_al
        )
        self.btn_exo_al.pack(side="left", padx=3)

        self._update_exo_buttons_style()

        # 2. Área Central com Linhas de Atributos Editáveis
        scroll_stats = ctk.CTkScrollableFrame(self)
        scroll_stats.pack(fill="both", expand=True, padx=16, pady=(12, 10))

        grid = ctk.CTkFrame(scroll_stats, fg_color="transparent")
        grid.pack(fill="x")

        # Cria campos editáveis para cada atributo do item
        for i, st in enumerate(self.item.stats):
            r = i // 2
            c = (i % 2) * 2

            # Caixa de valor
            val_box = ctk.CTkFrame(grid, fg_color=("#F3F4F6", "#21222C"), corner_radius=6, height=36)
            val_box.grid(row=r, column=c, padx=6, pady=4, sticky="ew")

            current_val = self.item.custom_stats.get(st.stat_key, st.max_val)

            ctk.CTkLabel(val_box, text="Value", font=ctk.CTkFont(size=9), text_color="#F59E0B").pack(pady=(1, 0))
            entry = ctk.CTkEntry(val_box, width=55, height=20, font=ctk.CTkFont(size=11, weight="bold"), justify="center")
            entry.insert(0, str(current_val))
            entry.pack(pady=(0, 2))
            self.stat_entries[st.stat_key] = entry

            # Rótulo com ícone/nome do atributo
            col = "#EF4444" if st.is_negative else ("#F59E0B" if st.is_damage_line else "#E2E8F0")
            lbl_desc = ctk.CTkLabel(
                grid,
                text=f"{st.label}",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=col,
                anchor="w",
                width=170
            )
            lbl_desc.grid(row=r, column=c + 1, padx=(2, 12), pady=4, sticky="w")

        # 3. Rodapé com Botões de Validação
        bottom_bar = ctk.CTkFrame(self, fg_color=("#E5E7EB", "#181825"), height=50, corner_radius=0)
        bottom_bar.pack(fill="x", side="bottom")

        btn_save = ctk.CTkButton(
            bottom_bar,
            text="VALIDAR",
            fg_color="#10B981",
            hover_color="#059669",
            width=110,
            height=32,
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._handle_save
        )
        btn_save.pack(side="right", padx=16, pady=8)

        btn_cancel = ctk.CTkButton(
            bottom_bar,
            text="CANCELAR",
            fg_color="#6B7280",
            hover_color="#4B5563",
            width=100,
            height=32,
            command=self.destroy
        )
        btn_cancel.pack(side="right", padx=4, pady=8)

    def _toggle_exo_pa(self):
        self.exo_pa = 0 if self.exo_pa > 0 else 1
        self._update_exo_buttons_style()

    def _toggle_exo_pm(self):
        self.exo_pm = 0 if self.exo_pm > 0 else 1
        self._update_exo_buttons_style()

    def _toggle_exo_al(self):
        self.exo_alcance = 0 if self.exo_alcance > 0 else 1
        self._update_exo_buttons_style()

    def _update_exo_buttons_style(self):
        if self.exo_pa > 0:
            self.btn_exo_pa.configure(fg_color="#0284C7", border_color="#38BDF8", text_color="#FFFFFF")
        else:
            self.btn_exo_pa.configure(fg_color="transparent", border_color="#0284C7", text_color="#38BDF8")

        if self.exo_pm > 0:
            self.btn_exo_pm.configure(fg_color="#059669", border_color="#34D399", text_color="#FFFFFF")
        else:
            self.btn_exo_pm.configure(fg_color="transparent", border_color="#059669", text_color="#34D399")

        if self.exo_alcance > 0:
            self.btn_exo_al.configure(fg_color="#4F46E5", border_color="#818CF8", text_color="#FFFFFF")
        else:
            self.btn_exo_al.configure(fg_color="transparent", border_color="#4F46E5", text_color="#818CF8")

    def _handle_save(self):
        self.item.exo_pa = self.exo_pa
        self.item.exo_pm = self.exo_pm
        self.item.exo_alcance = self.exo_alcance

        for stat_key, entry in self.stat_entries.items():
            val = entry.get().strip()
            if val.isdigit() or (val.startswith("-") and val[1:].isdigit()):
                self.item.custom_stats[stat_key] = int(val)

        self.on_save(self.item)
        self.destroy()
