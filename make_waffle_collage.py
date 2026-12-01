from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

FUN_DIR = Path("static/fun")
FUN_DIR.mkdir(parents=True, exist_ok=True)
OUT_IMG = FUN_DIR / "11_food_sweet_rivalry.jpg"

ITEMS = [
    ("cz.jpg", "#1 Czech Spa Wafer", "~2 mm (Crisp disc)"),
    ("nl.jpg", "#2 Dutch Stroopwafel", "~6 mm (Syrup center)"),
    ("us.jpg", "#3 American Waffle", "~1.8 cm (Shallow grid)"),
    ("li.png", "#4 Liège Waffle", "~2.8 cm (Pearl sugar)"),
    ("br.jpeg", "#5 Brussels Waffle", "~3.8 cm (Deep pockets)"),
]

CARD_W, CARD_H = 300, 345
PAD = 20
HEADER_H = 92
FOOTER_H = 26
TOTAL_W = PAD + len(ITEMS) * (CARD_W + PAD)
TOTAL_H = HEADER_H + CARD_H + FOOTER_H

canvas = Image.new("RGB", (TOTAL_W, TOTAL_H), (7, 18, 36))
draw = ImageDraw.Draw(canvas)

try:
    font_title = ImageFont.truetype("arialbd.ttf", 30)
    font_sub = ImageFont.truetype("arial.ttf", 18)
    font_card_title = ImageFont.truetype("arialbd.ttf", 20)
    font_card_sub = ImageFont.truetype("arial.ttf", 16)
except Exception:
    font_title = font_sub = font_card_title = font_card_sub = ImageFont.load_default()

draw.text(
    (TOTAL_W // 2, 32),
    "5 Famous Waffles: Thinnest (#1) -> Thickest (#5)",
    fill=(248, 250, 252),
    font=font_title,
    anchor="mm",
)
draw.text(
    (TOTAL_W // 2, 64),
    "From 2 mm paper-thin spa wafer to 3.8 cm airy Brussels waffle",
    fill=(56, 189, 248),
    font=font_sub,
    anchor="mm",
)

for idx, (fname, title, subtitle) in enumerate(ITEMS):
    x = PAD + idx * (CARD_W + PAD)
    y = HEADER_H

    draw.rounded_rectangle(
        [x, y, x + CARD_W, y + CARD_H],
        radius=16,
        fill=(12, 29, 56),
        outline=(56, 189, 248),
        width=2,
    )

    # Ищем файл сначала в static/fun/, потом в корне проекта
    img_path = FUN_DIR / fname if (FUN_DIR / fname).exists() else Path(fname)

    if img_path.exists():
        im = Image.open(img_path).convert("RGB")
        im = ImageOps.fit(im, (CARD_W - 20, 230), method=Image.Resampling.LANCZOS)
        canvas.paste(im, (x + 10, y + 10))
    else:
        print(f"WARNING: file not found -> {fname}")
        draw.rectangle([x + 10, y + 10, x + CARD_W - 10, y + 240], fill=(21, 49, 92))
        draw.text((x + CARD_W // 2, y + 125), f"Missing: {fname}", fill=(248, 113, 113), font=font_sub, anchor="mm")

    draw.text((x + CARD_W // 2, y + 270), title, fill=(248, 250, 252), font=font_card_title, anchor="mm")
    draw.text((x + CARD_W // 2, y + 302), subtitle, fill=(253, 218, 36), font=font_card_sub, anchor="mm")

canvas.save(OUT_IMG, quality=92)

yaml_path = Path("data/11_food_sweet_rivalry.yaml")
if yaml_path.exists():
    txt = yaml_path.read_text(encoding="utf-8")
    txt = txt.replace("/static/fun/11_food_sweet_rivalry.svg", "/static/fun/11_food_sweet_rivalry.jpg")
    yaml_path.write_text(txt, encoding="utf-8")

print("OK: Collage saved to", OUT_IMG)
