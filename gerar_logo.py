"""Gera a logo do Olho no Preço (docs/logo.png) — olho estilizado com etiqueta de preço."""
from pathlib import Path
from PIL import Image, ImageDraw

S = 1080
img = Image.new("RGB", (S, S))
d = ImageDraw.Draw(img)
# fundo em degradê laranja (cor da Shopee puxando para coral)
for y in range(S):
    t = y / S
    d.line([(0, y), (S, y)], fill=(int(238 + 17 * t), int(77 + 45 * t), int(45 + 24 * t)))
c = S // 2
# olho (amêndoa branca) = interseção de dois círculos
from PIL import ImageChops
R, off = 500, 300
m1 = Image.new("L", (S, S), 0); ImageDraw.Draw(m1).ellipse([c - R, c - off - R, c + R, c - off + R], fill=255)
m2 = Image.new("L", (S, S), 0); ImageDraw.Draw(m2).ellipse([c - R, c + off - R, c + R, c + off + R], fill=255)
amendoa = ImageChops.multiply(m1, m2)
img.paste((255, 255, 255), (0, 0), amendoa)
# íris e pupila
d.ellipse([c - 165, c - 165, c + 165, c + 165], fill=(31, 26, 23))
d.ellipse([c - 120, c - 120, c + 120, c + 120], fill=(238, 77, 45))
d.ellipse([c - 62, c - 62, c + 62, c + 62], fill=(31, 26, 23))
d.ellipse([c + 18, c - 78, c + 70, c - 26], fill=(255, 255, 255))
out = Path(__file__).parent / "docs"
out.mkdir(exist_ok=True)
img.save(out / "logo.png")
img.resize((192, 192), Image.LANCZOS).save(out / "favicon.png")
print("ok")
