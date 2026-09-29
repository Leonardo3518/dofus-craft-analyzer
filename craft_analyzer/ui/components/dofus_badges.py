"""
craft_analyzer/ui/components/dofus_badges.py
Gerador de badges visuais de status (PV, PA, PM, AL, Inv) inspirados no DofusBook / Dofus.
Renderiza gráficos vetoriais com anti-aliasing (supersampling 4x), gradientes vibrantes,
brilho 3D especular e texto embutido com sombra e contorno.
"""

import math
from typing import Dict, Tuple
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import customtkinter as ctk

# Cache de CTkImages por chave (tipo, texto) para zero overhead de recriação
_BADGE_CACHE: Dict[Tuple[str, str], ctk.CTkImage] = {}


def make_heart_badge(text: str, width: int = 70, height: int = 50, scale: int = 4) -> Image.Image:
    w = width * scale
    h = height * scale
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)

    cx = w / 2
    cy = h * 0.44
    r = min(w, h) * 0.0265

    points = []
    steps = 180
    for i in range(steps):
        t = 2 * math.pi * i / steps
        x = cx + r * 17.5 * (math.sin(t) ** 3)
        y = cy - r * (13 * math.cos(t) - 5 * math.cos(2*t) - 2 * math.cos(3*t) - math.cos(4*t))
        points.append((x, y))

    # Borda externa escura
    draw.polygon(points, fill="#B91C1C", outline="#450A0A", width=int(2.5 * scale))

    # Gradiente interno rubi
    grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    for y_idx in range(h):
        prog = y_idx / h
        red = int(248 - 85 * prog)
        green = int(45 - 25 * prog)
        blue = int(65 - 35 * prog)
        gdraw.line([(0, y_idx), (w, y_idx)], fill=(red, green, blue, 255))

    inner_pts = [(cx + (x - cx) * 0.93, cy + (y - cy) * 0.93 + 0.5 * scale) for x, y in points]
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(inner_pts, fill=255)
    im.paste(grad, (0, 0), mask)

    # Brilho 3D superior estritamente recortado
    gloss = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gldraw = ImageDraw.Draw(gloss)
    gldraw.ellipse([cx - 24*scale, cy - 16*scale, cx - 4*scale, cy - 2*scale], fill=(255, 255, 255, 140))
    gldraw.ellipse([cx + 4*scale, cy - 16*scale, cx + 24*scale, cy - 2*scale], fill=(255, 255, 255, 100))
    gloss = gloss.filter(ImageFilter.GaussianBlur(int(2.5 * scale)))
    
    gloss_masked = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gloss_masked.paste(gloss, (0, 0), mask)
    im = Image.alpha_composite(im, gloss_masked)

    # Texto
    draw = ImageDraw.Draw(im)
    font_size = int(14 * scale if len(text) <= 4 else 12 * scale)
    try:
        font = ImageFont.truetype("arialbd.ttf", font_size)
    except Exception:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = cx - tw / 2
    ty = cy - th / 2 + 1 * scale

    draw.text((tx, ty + 1.5*scale), text, font=font, fill=(50, 5, 10, 240))
    draw.text((tx, ty), text, font=font, fill="#FFFFFF", stroke_width=int(1.2 * scale), stroke_fill="#5B0512")

    return im.resize((width, height), Image.Resampling.LANCZOS)


def make_star_badge(text: str, size: int = 46, scale: int = 4) -> Image.Image:
    w = size * scale
    h = size * scale
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cx, cy = w / 2, h / 2

    outer_r = size * 0.46 * scale
    inner_r = size * 0.25 * scale
    points = []
    num_points = 5
    for i in range(num_points * 2):
        r = outer_r if i % 2 == 0 else inner_r
        angle = i * math.pi / num_points - math.pi / 2
        points.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))

    draw = ImageDraw.Draw(im)
    draw.polygon(points, fill="#2563EB", outline="#0F172A", width=int(2.5 * scale))

    grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    for y_idx in range(h):
        prog = y_idx / h
        r_c = int(96 - 60 * prog)
        g_c = int(165 - 80 * prog)
        b_c = int(250 - 30 * prog)
        gdraw.line([(0, y_idx), (w, y_idx)], fill=(r_c, g_c, b_c, 255))

    inner_pts = [(cx + (x - cx) * 0.91, cy + (y - cy) * 0.91) for x, y in points]
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(inner_pts, fill=255)
    im.paste(grad, (0, 0), mask)

    gloss = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(gloss).ellipse([cx - 12*scale, cy - 20*scale, cx + 12*scale, cy - 4*scale], fill=(255, 255, 255, 120))
    gloss = gloss.filter(ImageFilter.GaussianBlur(int(2.5 * scale)))
    gloss_masked = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gloss_masked.paste(gloss, (0, 0), mask)
    im = Image.alpha_composite(im, gloss_masked)

    draw = ImageDraw.Draw(im)
    font_size = int(16 * scale if len(text) <= 2 else 13 * scale)
    try:
        font = ImageFont.truetype("arialbd.ttf", font_size)
    except Exception:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx, ty = cx - tw / 2, cy - th / 2

    draw.text((tx, ty + 1.5*scale), text, font=font, fill=(10, 20, 50, 240))
    draw.text((tx, ty), text, font=font, fill="#FFFFFF", stroke_width=int(1.2 * scale), stroke_fill="#172554")

    return im.resize((size, size), Image.Resampling.LANCZOS)


def make_diamond_badge(text: str, size: int = 46, scale: int = 4) -> Image.Image:
    w = size * scale
    h = size * scale
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cx, cy = w / 2, h / 2

    rx = size * 0.44 * scale
    ry = size * 0.44 * scale
    points = [
        (cx, cy - ry),
        (cx + rx, cy),
        (cx, cy + ry),
        (cx - rx, cy)
    ]

    draw = ImageDraw.Draw(im)
    draw.polygon(points, fill="#16A34A", outline="#052E16", width=int(2.5 * scale))

    grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    for y_idx in range(h):
        prog = y_idx / h
        r_c = int(74 - 50 * prog)
        g_c = int(222 - 90 * prog)
        b_c = int(128 - 70 * prog)
        gdraw.line([(0, y_idx), (w, y_idx)], fill=(r_c, g_c, b_c, 255))

    inner_pts = [(cx + (x - cx) * 0.91, cy + (y - cy) * 0.91) for x, y in points]
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(inner_pts, fill=255)
    im.paste(grad, (0, 0), mask)

    gloss = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(gloss).polygon([inner_pts[0], (cx + rx*0.5, cy - ry*0.1), (cx - rx*0.5, cy - ry*0.1)], fill=(255, 255, 255, 110))
    gloss = gloss.filter(ImageFilter.GaussianBlur(int(2.5 * scale)))
    gloss_masked = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gloss_masked.paste(gloss, (0, 0), mask)
    im = Image.alpha_composite(im, gloss_masked)

    draw = ImageDraw.Draw(im)
    font_size = int(17 * scale if len(text) <= 2 else 14 * scale)
    try:
        font = ImageFont.truetype("arialbd.ttf", font_size)
    except Exception:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx, ty = cx - tw / 2, cy - th / 2

    draw.text((tx, ty + 1.5*scale), text, font=font, fill=(5, 35, 15, 240))
    draw.text((tx, ty), text, font=font, fill="#FFFFFF", stroke_width=int(1.2 * scale), stroke_fill="#0B3E1E")

    return im.resize((size, size), Image.Resampling.LANCZOS)


def make_eye_badge(text: str, size: int = 46, scale: int = 4) -> Image.Image:
    w = size * scale
    h = size * scale
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cx, cy = w / 2, h / 2

    rx = size * 0.46 * scale
    ry = size * 0.32 * scale
    steps = 90
    points = []
    for i in range(steps + 1):
        x = -rx + 2 * rx * i / steps
        y = -ry * math.sqrt(max(0, 1 - (x / rx) ** 2)) * 1.04
        points.append((cx + x, cy + y))
    for i in range(steps, -1, -1):
        x = -rx + 2 * rx * i / steps
        y = ry * math.sqrt(max(0, 1 - (x / rx) ** 2)) * 1.04
        points.append((cx + x, cy + y))

    draw = ImageDraw.Draw(im)
    draw.polygon(points, fill="#0D9488", outline="#042F2E", width=int(2.5 * scale))

    grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    for y_idx in range(h):
        prog = y_idx / h
        r_c = int(45 - 30 * prog)
        g_c = int(212 - 90 * prog)
        b_c = int(191 - 70 * prog)
        gdraw.line([(0, y_idx), (w, y_idx)], fill=(r_c, g_c, b_c, 255))

    inner_pts = [(cx + (x - cx) * 0.90, cy + (y - cy) * 0.90) for x, y in points]
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(inner_pts, fill=255)
    im.paste(grad, (0, 0), mask)

    gloss = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(gloss).ellipse([cx - rx*0.6, cy - ry*0.75, cx + rx*0.6, cy - 2*scale], fill=(255, 255, 255, 110))
    gloss = gloss.filter(ImageFilter.GaussianBlur(int(2.5 * scale)))
    gloss_masked = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gloss_masked.paste(gloss, (0, 0), mask)
    im = Image.alpha_composite(im, gloss_masked)

    draw = ImageDraw.Draw(im)
    font_size = int(17 * scale if len(text) <= 2 else 14 * scale)
    try:
        font = ImageFont.truetype("arialbd.ttf", font_size)
    except Exception:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx, ty = cx - tw / 2, cy - th / 2

    draw.text((tx, ty + 1.5*scale), text, font=font, fill=(3, 30, 25, 240))
    draw.text((tx, ty), text, font=font, fill="#FFFFFF", stroke_width=int(1.2 * scale), stroke_fill="#043C3A")

    return im.resize((size, size), Image.Resampling.LANCZOS)


def make_paw_badge(text: str, size: int = 46, scale: int = 4) -> Image.Image:
    w = size * scale
    h = size * scale
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cx, cy = w / 2, h / 2

    r = size * 0.40 * scale
    steps = 120
    points = []
    for i in range(steps):
        angle = 2 * math.pi * i / steps
        mod = 1.0 + 0.16 * math.cos(3 * angle - math.pi / 2)
        px = cx + r * mod * math.cos(angle)
        py = cy + r * mod * math.sin(angle)
        points.append((px, py))

    draw = ImageDraw.Draw(im)
    draw.polygon(points, fill="#EA580C", outline="#431407", width=int(2.5 * scale))

    grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    for y_idx in range(h):
        prog = y_idx / h
        r_c = int(251 - 65 * prog)
        g_c = int(146 - 70 * prog)
        b_c = int(60 - 45 * prog)
        gdraw.line([(0, y_idx), (w, y_idx)], fill=(r_c, g_c, b_c, 255))

    inner_pts = [(cx + (x - cx) * 0.90, cy + (y - cy) * 0.90) for x, y in points]
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(inner_pts, fill=255)
    im.paste(grad, (0, 0), mask)

    gloss = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(gloss).ellipse([cx - 14*scale, cy - 16*scale, cx + 14*scale, cy - 2*scale], fill=(255, 255, 255, 110))
    gloss = gloss.filter(ImageFilter.GaussianBlur(int(2.5 * scale)))
    gloss_masked = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gloss_masked.paste(gloss, (0, 0), mask)
    im = Image.alpha_composite(im, gloss_masked)

    draw = ImageDraw.Draw(im)
    font_size = int(17 * scale if len(text) <= 2 else 14 * scale)
    try:
        font = ImageFont.truetype("arialbd.ttf", font_size)
    except Exception:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx, ty = cx - tw / 2, cy - th / 2

    draw.text((tx, ty + 1.5*scale), text, font=font, fill=(50, 15, 5, 240))
    draw.text((tx, ty), text, font=font, fill="#FFFFFF", stroke_width=int(1.2 * scale), stroke_fill="#7C2D12")

    return im.resize((size, size), Image.Resampling.LANCZOS)


def get_badge_image(badge_type: str, value: int or str) -> ctk.CTkImage:
    """
    Retorna o CTkImage correspondente para o badge de status informado.
    badge_type: 'pv', 'pa', 'pm', 'al', 'inv'
    """
    text = f"{int(value):,}".replace(",", " ") if isinstance(value, (int, float)) else str(value)
    cache_key = (badge_type, text)
    if cache_key in _BADGE_CACHE:
        return _BADGE_CACHE[cache_key]

    if badge_type == "pv":
        pil_img = make_heart_badge(text)
    elif badge_type == "pa":
        pil_img = make_star_badge(text)
    elif badge_type == "pm":
        pil_img = make_diamond_badge(text)
    elif badge_type == "al":
        pil_img = make_eye_badge(text)
    elif badge_type == "inv":
        pil_img = make_paw_badge(text)
    else:
        pil_img = make_diamond_badge(text)

    ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=pil_img.size)
    _BADGE_CACHE[cache_key] = ctk_img
    return ctk_img
