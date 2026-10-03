"""
craft_analyzer/ui/stuff/class_picker_modal.py
Modal para escolha da classe do personagem (19 classes oficiais do Dofus com ícones).
"""

from typing import Callable
from pathlib import Path
from PIL import Image
import customtkinter as ctk

from craft_analyzer.config import DATA_DIR


CLASSES_DOFUS = {
    9: "Crâ",
    8: "Iop",
    1: "Féca",
    6: "Ecaflip",
    7: "Eniripsa",
    11: "Sacrier",
    4: "Sram",
    5: "Xélor",
    2: "Osamodas",
    3: "Enutrof",
    10: "Sadida",
    12: "Pandawa",
    13: "Roublard",
    14: "Zobal",
    15: "Steamer",
    16: "Eliotrope",
    17: "Huppermago",
    18: "Ouginak",
    20: "Forgelança",
}


class ClassPickerModal(ctk.CTkToplevel):
    def __init__(self, master, current_class_id: int, on_select: Callable[[int, str], None]):
        super().__init__(master)
        self.current_class_id = current_class_id
        self.on_select = on_select
        self.classes_dir = DATA_DIR / "dofusdb-export-20260915-210900" / "16-media" / "classes"
        self._images_cache = []

        self.title("Escolher Classe do Personagem")
        self.geometry("540x580")
        self.minsize(480, 480)
        self.transient(master)
        self.grab_set()

        self._build_ui()

    def _build_ui(self):
        # Topo
        top = ctk.CTkFrame(self, fg_color=("#E5E7EB", "#181825"), height=50, corner_radius=0)
        top.pack(fill="x", side="top")

        lbl_title = ctk.CTkLabel(
            top,
            text="👤 Selecione a Classe do Personagem",
            font=ctk.CTkFont(size=15, weight="bold")
        )
        lbl_title.pack(side="left", padx=16, pady=12)

        # Grade scrollável com as 19 classes
        scroll = ctk.CTkScrollableFrame(self)
        scroll.pack(fill="both", expand=True, padx=16, pady=16)

        grid = ctk.CTkFrame(scroll, fg_color="transparent")
        grid.pack(fill="both", expand=True)

        col_count = 3
        for i, (cid, cname) in enumerate(CLASSES_DOFUS.items()):
            r = i // col_count
            c = i % col_count

            is_sel = (cid == self.current_class_id)
            bg_col = ("#DBEAFE", "#2E3440") if is_sel else ("#F3F4F6", "#21222C")
            border_col = "#3B82F6" if is_sel else ("#D1D5DB", "#3D405B")

            card = ctk.CTkFrame(
                grid,
                fg_color=bg_col,
                border_width=2 if is_sel else 1,
                border_color=border_col,
                corner_radius=8,
                width=150,
                height=110
            )
            card.grid(row=r, column=c, padx=6, pady=6, sticky="nsew")
            card.pack_propagate(False)

            # Carregar símbolo oficial da classe (symbol.png é vibrante e opaco)
            img_path = self.classes_dir / str(cid) / "symbol.png"
            if not img_path.exists():
                img_path = self.classes_dir / str(cid) / "logo.png"

            ctk_img = None
            if img_path.exists():
                try:
                    pil_img = Image.open(img_path).convert("RGBA")
                    # Se for logo.png muito transparente, reforçar o canal alfa
                    if img_path.name == "logo.png":
                        r_ch, g_ch, b_ch, a_ch = pil_img.split()
                        a_ch = a_ch.point(lambda p: min(255, p * 3))
                        pil_img = Image.merge("RGBA", (r_ch, g_ch, b_ch, a_ch))

                    pil_img.thumbnail((64, 64), Image.Resampling.LANCZOS)
                    ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=pil_img.size)
                    self._images_cache.append(ctk_img)
                except Exception:
                    pass

            if not ctk_img:
                from craft_analyzer.ui.image_manager import ImageManager
                db_class_img = ImageManager.get_instance().get_class_image(cid)
                if db_class_img:
                    db_class_img.thumbnail((64, 64), Image.Resampling.LANCZOS)
                    ctk_img = ctk.CTkImage(light_image=db_class_img, dark_image=db_class_img, size=db_class_img.size)
                    self._images_cache.append(ctk_img)

            lbl_img = ctk.CTkLabel(card, text="" if ctk_img else "👤", image=ctk_img, width=64, height=64)
            lbl_img.pack(pady=(6, 2))

            lbl_name = ctk.CTkLabel(
                card,
                text=cname,
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=("#111827", "#F8F8F2")
            )
            lbl_name.pack(pady=(0, 6))

            def on_click(cid=cid, name=cname):
                self.on_select(cid, name)
                self.destroy()

            for w in [card, lbl_img, lbl_name]:
                w.bind("<Button-1>", lambda e, c=cid, n=cname: on_click(c, n))
                w.bind("<Enter>", lambda e, cd=card: cd.configure(fg_color=("#E5E7EB", "#3D405B")))
                w.bind("<Leave>", lambda e, cd=card, bg=bg_col: cd.configure(fg_color=bg))
