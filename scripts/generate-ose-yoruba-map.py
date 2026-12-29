"""
Gera o mapa de entalhe em baixo-relevo 2048x2048 para o cabo de madeira Iroko do Oṣé Ṣàngó:
- Inscrições reais em Yorùbá com diacríticos corretos: ṢÀNGÓ • KÁBÍYÈSÍ • Ọ̀YỌ́ • ẸDUN ÀRÁ
- Simbologia tradicional Yorùbá: faixas de raio em zigue-zague, losangos rituais e marcas binárias de Odù Ifá.
Fundo branco (255 = madeira intacta), entalhe preto (0 = sulco esculpido/pirogravado profundo).
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets_3d" / "textures_custom" / "ose_sango_yoruba_carving.png"


def pick_font(size):
    candidates = [
        r"C:\Windows\Fonts\seguisb.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\timesbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for c in candidates:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def draw_zigzag(draw, y_center, width, amp=26, step=44, thick=10):
    pts = []
    x = 0
    up = True
    while x <= width + step:
        pts.append((x, y_center + (-amp if up else amp)))
        x += step
        up = not up
    draw.line(pts, fill=18, width=thick)


def draw_diamond_band(draw, y_center, width, step=96, r=28, thick=8):
    for cx in range(step // 2, width, step):
        pts = [(cx, y_center - r), (cx + r, y_center), (cx, y_center + r), (cx - r, y_center), (cx, y_center - r)]
        draw.line(pts, fill=20, width=thick)
        draw.ellipse((cx - 7, y_center - 7, cx + 7, y_center + 7), fill=20)


def draw_odu_marks(draw, x_center, y_top, pattern, row_h=34):
    """Desenha marcas sagradas binárias de Odù (1 traço ou 2 traços verticais entalhados)."""
    for idx, val in enumerate(pattern):
        y0 = y_top + idx * row_h
        y1 = y0 + 20
        if val == 1:
            draw.rounded_rectangle((x_center - 7, y0, x_center + 7, y1), radius=3, fill=15)
        else:
            draw.rounded_rectangle((x_center - 20, y0, x_center - 7, y1), radius=3, fill=15)
            draw.rounded_rectangle((x_center + 7, y0, x_center + 20, y1), radius=3, fill=15)


def main():
    W, H = 2048, 2048
    img = Image.new("L", (W, H), 255)
    draw = ImageDraw.Draw(img)

    # Em UV cilíndrico do cabo: Y=0 é topo (perto das pedras), Y=H é base do cabo!
    # Faixas geométricas rituais Yorùbá (zigue-zague do raio + losangos sagrados)
    for y_band in (360, 440, 1420, 1500, 1820, 1900):
        draw_zigzag(draw, y_band, W, amp=22, step=42, thick=11)
    for y_diam in (520, 1340, 1740):
        draw_diamond_band(draw, y_diam, W, step=86, r=26, thick=9)

    # Duas faces legíveis no cilindro (frente em x=512 e costas em x=1536 -> legível de qualquer ângulo!)
    f_big = pick_font(78)
    f_med = pick_font(62)

    inscriptions = [
        (512, ["ṢÀNGÓ", "KÁBÍYÈSÍ", "Ọ̀YỌ́-ILÉ", "ẸDUN ÀRÁ"]),
        (1536, ["KÁWÒÓ", "ṢÀNGÓ", "ALÁÀFIN", "Ọ̀YỌ́"]),
    ]
    for cx, words in inscriptions:
        # Moldura vertical entalhada com marcas de Odù nas laterais
        draw.rectangle((cx - 320, 600, cx + 320, 1260), outline=24, width=10)
        draw_odu_marks(draw, cx - 260, 680, [1, 2, 1, 1, 2, 1, 2, 1], row_h=62)
        draw_odu_marks(draw, cx + 260, 680, [2, 1, 1, 2, 1, 2, 1, 1], row_h=62)

        y_cursor = 645
        for wi, word in enumerate(words):
            font = f_big if wi == 0 else f_med
            bbox = draw.textbbox((0, 0), word, font=font)
            tw = bbox[2] - bbox[0]
            draw.text((cx - tw // 2, y_cursor), word, fill=12, font=font)
            y_cursor += 145

        # Símbolo de raio estilizado (duas pontas) na parte inferior do punho
        lx, ly = cx, 1595
        bolt = [(lx - 18, ly - 80), (lx + 34, ly - 15), (lx - 4, ly - 10), (lx + 24, ly + 82), (lx - 32, ly + 8), (lx + 4, ly + 4)]
        draw.polygon(bolt, fill=16)

    # Suaviza levemente as bordas do entalhe para chanfro orgânico no Normal/Bump/Displacement!
    img = img.filter(ImageFilter.GaussianBlur(radius=1.8))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT)
    print(f"SAVED_YORUBA_CARVING_MAP: {OUT}")


if __name__ == "__main__":
    main()
