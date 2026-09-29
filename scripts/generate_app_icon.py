"""
Script utilitário para gerar o ícone oficial da aplicação em múltiplos tamanhos
a partir de uma imagem PNG (ex: gerada no Leonardo.ai).

Gera um arquivo .ico multi-resolução para Windows contendo:
- 256x256
- 128x128
- 64x64
- 48x48
- 32x32
- 16x16
"""

import sys
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

def create_default_dofus_icon(output_path: Path):
    """Gera um ícone temporário de alta qualidade com tema Dofus (Bigorna + Ovo Místico + Kamas) se o usuário ainda não colocou o dele."""
    size = (512, 512)
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Fundo circular gradiente sutil / escudo escuro
    draw.ellipse([20, 20, 492, 492], fill=(20, 24, 34, 255), outline=(212, 160, 23, 255), width=10)
    draw.ellipse([35, 35, 477, 477], fill=(26, 32, 44, 255), outline=(139, 92, 246, 180), width=4)

    # Brilho de fundo (ouro / místico)
    draw.ellipse([140, 100, 372, 332], fill=(45, 55, 72, 200))

    # Bigorna estilizada (base do craft)
    anvil_points = [
        (130, 360), (382, 360), (370, 390), (340, 410), (172, 410), (142, 390)
    ]
    draw.polygon(anvil_points, fill=(74, 85, 104, 255), outline=(160, 174, 192, 255))
    
    anvil_top = [
        (110, 310), (402, 310), (412, 340), (330, 350), (182, 350), (100, 330)
    ]
    draw.polygon(anvil_top, fill=(113, 128, 150, 255), outline=(226, 232, 240, 255))

    # Ovo Dofus místico brilhante no centro (cor esmeralda / turquesa com brilho dourado)
    # Formato de ovo
    egg_box = [190, 130, 322, 290]
    draw.ellipse(egg_box, fill=(16, 185, 129, 255), outline=(251, 191, 36, 255), width=6)
    
    # Detalhe interno do ovo (veios de dragão / runas)
    draw.ellipse([215, 155, 297, 265], fill=(5, 150, 105, 255))
    draw.ellipse([230, 170, 275, 230], fill=(52, 211, 153, 220))
    # Brilho especular
    draw.ellipse([265, 160, 285, 190], fill=(255, 255, 255, 210))

    # Martelo de Forjamagia cruzado ou centelhas douradas (Kamas)
    # Moedas / Kamas dourados saltando
    kama_coords = [
        (120, 200, 35),
        (370, 190, 40),
        (350, 260, 30),
        (140, 270, 32)
    ]
    for x, y, r in kama_coords:
        draw.ellipse([x-r, y-r, x+r, y+r], fill=(245, 158, 11, 255), outline=(253, 230, 138, 255), width=3)
        draw.text((x-6, y-10), "K", fill=(120, 53, 15, 255))

    return img

def convert_png_to_ico(input_png_path: Path, output_ico_path: Path):
    """Converte um arquivo PNG de alta resolução para .ico com todas as resoluções padrão do Windows compatíveis com o Windows Explorer PE Loader."""
    img = Image.open(input_png_path)
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    
    largest = img.resize((256, 256), Image.Resampling.LANCZOS)
    icon_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    largest.save(output_ico_path, format="ICO", sizes=icon_sizes, bitmap_format="bmp")
    print(f"[OK] Ícone gerado com sucesso em: {output_ico_path} com resoluções: {icon_sizes}")

if __name__ == "__main__":
    assets_dir = Path(__file__).resolve().parent.parent / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    
    custom_png = assets_dir / "icon.png"
    target_ico = assets_dir / "icon.ico"
    
    if len(sys.argv) > 1:
        custom_input = Path(sys.argv[1])
        if custom_input.exists():
            convert_png_to_ico(custom_input, target_ico)
            sys.exit(0)
    
    if custom_png.exists():
        convert_png_to_ico(custom_png, target_ico)
    else:
        print("[INFO] 'assets/icon.png' não encontrado. Gerando ícone temático de alta qualidade...")
        temp_img = create_default_dofus_icon(custom_png)
        temp_img.save(custom_png, format="PNG")
        convert_png_to_ico(custom_png, target_ico)
