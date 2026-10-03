"""
craft_analyzer/ui/image_manager.py
Gerenciador e cache de imagens de itens e recursos do Dofus.
Carrega imagens por ID numérico (ex: 17572.png) ou nome, redimensiona com Pillow
e gera placeholders elegantes quando a imagem ainda não estiver presente.
"""

from pathlib import Path
import re
from typing import Dict, List, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont
import customtkinter as ctk

from craft_analyzer.config import DEFAULT_IMAGES_DIRS


class ImageManager:
    _instance: Optional["ImageManager"] = None

    def __init__(self, search_dirs: Optional[List[Path]] = None):
        raw_dirs = [Path(d) for d in (search_dirs or DEFAULT_IMAGES_DIRS)]
        self.search_dirs: List[Path] = [d for d in raw_dirs if d.exists()]
        if not self.search_dirs and raw_dirs:
            self.search_dirs = [raw_dirs[0]]
        self._cache: Dict[Tuple[int, Tuple[int, int]], ctk.CTkImage] = {}
        self._placeholder_cache: Dict[Tuple[str, Tuple[int, int]], ctk.CTkImage] = {}
        self._path_cache: Dict[int, Optional[Path]] = {}

    @classmethod
    def get_instance(cls) -> "ImageManager":
        if cls._instance is None:
            cls._instance = ImageManager()
        return cls._instance

    def set_custom_directory(self, dir_path: Path | str):
        """Adiciona ou prioriza um novo diretório de imagens selecionado pelo usuário."""
        p = Path(dir_path)
        if p.exists() and p.is_dir():
            if p in self.search_dirs:
                self.search_dirs.remove(p)
            self.search_dirs.insert(0, p)
            self._cache.clear()
            self._path_cache.clear()

    def find_image_file(self, item_id: int, item_name: str = "") -> Optional[Path]:
        """Procura o arquivo de imagem no disco por ID numérico ou por nome sanitizado."""
        if item_id in self._path_cache:
            return self._path_cache[item_id]

        extensions = [".png", ".jpg", ".jpeg", ".webp", ".PNG", ".JPG"]
        
        # 1. Busca por ID numérico estrito (padrão oficial de dumps e pastas {item_id}/icon.png)
        for d in self.search_dirs:
            if not d.exists():
                continue

            # Padrão DofusDB export: pasta {item_id}/icon.png
            icon_in_folder = d / str(item_id) / "icon.png"
            if icon_in_folder.exists() and icon_in_folder.is_file():
                self._path_cache[item_id] = icon_in_folder
                return icon_in_folder

            for ext in extensions:
                candidate = d / f"{item_id}{ext}"
                if candidate.exists() and candidate.is_file():
                    self._path_cache[item_id] = candidate
                    return candidate
                sub_candidate = d / str(item_id) / f"{item_id}{ext}"
                if sub_candidate.exists() and sub_candidate.is_file():
                    self._path_cache[item_id] = sub_candidate
                    return sub_candidate

        # 2. Busca secundária por nome do item (se houver)
        if item_name:
            sanitized = re.sub(r'[\s\W]+', '_', item_name.strip().lower())
            for d in self.search_dirs:
                if not d.exists():
                    continue
                for ext in extensions:
                    candidate = d / f"{sanitized}{ext}"
                    if candidate.exists() and candidate.is_file():
                        self._path_cache[item_id] = candidate
                        return candidate

        self._path_cache[item_id] = None
        return None

    def get_image(
        self,
        item_id: int,
        size: Tuple[int, int] = (32, 32),
        item_name: str = "",
        category_icon: str = "⚔️"
    ) -> ctk.CTkImage:
        """
        Retorna um CTkImage pronto para ser usado em botões e labels.
        Se a imagem do item existir em disco, carrega e faz cache.
        Caso contrário, gera um placeholder estético proporcional.
        """
        cache_key = (item_id, size)
        if cache_key in self._cache:
            return self._cache[cache_key]

        img_file = self.find_image_file(item_id, item_name)
        if img_file:
            try:
                pil_img = Image.open(img_file).convert("RGBA")
                ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=size)
                self._cache[cache_key] = ctk_img
                return ctk_img
            except Exception:
                pass

        # 2. Busca no banco de dados SQLite compilado (offline para clientes)
        db_img = self._get_image_from_db(item_id)
        if db_img:
            try:
                ctk_img = ctk.CTkImage(light_image=db_img, dark_image=db_img, size=size)
                self._cache[cache_key] = ctk_img
                return ctk_img
            except Exception:
                pass

        # Cria placeholder elegante caso a imagem não exista
        placeholder = self._create_placeholder(size, item_name or str(item_id))
        self._cache[cache_key] = placeholder
        return placeholder

    def _get_image_from_db(self, item_id: int) -> Optional[Image.Image]:
        """Carrega o ícone oficial embutido do banco de dados SQLite."""
        try:
            from craft_analyzer.config import DB_PATH
            import sqlite3
            import io
            with sqlite3.connect(DB_PATH) as conn:
                row = conn.execute("SELECT image_bytes FROM item_icons WHERE item_id = ?", (item_id,)).fetchone()
                if row and row[0]:
                    return Image.open(io.BytesIO(row[0])).convert("RGBA")
        except Exception:
            pass
        return None

    def get_class_image(self, class_id: int) -> Optional[Image.Image]:
        """Carrega o símbolo ou logotipo oficial da classe do banco de dados SQLite."""
        try:
            from craft_analyzer.config import DB_PATH
            import sqlite3
            import io
            with sqlite3.connect(DB_PATH) as conn:
                row = conn.execute("SELECT symbol_bytes, logo_bytes FROM class_icons WHERE class_id = ?", (class_id,)).fetchone()
                if row:
                    blob = row[0] or row[1]
                    if blob:
                        return Image.open(io.BytesIO(blob)).convert("RGBA")
        except Exception:
            pass
        return None

    def _create_placeholder(self, size: Tuple[int, int], label_text: str) -> ctk.CTkImage:
        """Desenha um ícone procedural minimalista e moderno em memória."""
        w, h = size
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Fundo arredondado
        radius = max(3, min(w, h) // 5)
        bg_color = (43, 45, 66, 230)
        border_color = (79, 70, 229, 200)

        draw.rounded_rectangle([(1, 1), (w - 2, h - 2)], radius=radius, fill=bg_color, outline=border_color, width=1)

        # Iniciais ou símbolo
        text = label_text[:2].upper() if label_text else "?"
        font_size = max(8, int(min(w, h) * 0.4))
        try:
            font = ImageFont.load_default()
        except Exception:
            font = None

        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        tx = (w - tw) // 2
        ty = (h - th) // 2
        draw.text((tx, ty), text, fill=(243, 244, 246, 230), font=font)

        return ctk.CTkImage(light_image=img, dark_image=img, size=size)
