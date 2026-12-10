"""Gera os posts organicos do Instagram (carrosseis 4:5 e reels 9:16) em conteudo/.

Fotos reais dos produtos (Mercado Livre) + arte feita em codigo. Nada de imagem gerada por IA.
Uso: python gerar_posts.py
"""
import math
import re
import subprocess
import urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

BASE = Path(__file__).parent
OUT = BASE / "conteudo"
FOTOS = OUT / "fotos"
F = "C:/Windows/Fonts/"
K = 2

LARANJA1, LARANJA2 = (238, 77, 45), (255, 122, 69)
ESCURO = (31, 26, 23)
CINZA = (122, 110, 102)
CREME = (255, 247, 242)
BRANCO = (255, 255, 255)
VERMELHO = (220, 30, 45)
AMARELO = (255, 214, 0)
AZUL_TG = (42, 171, 238)
VERDE = (0, 166, 80)


# ---------- dados ----------
def carregar_ofertas():
    ofertas = {}
    for linha in (BASE / "links_manuais.txt").read_text(encoding="utf-8").splitlines():
        partes = [p.strip() for p in linha.split("|")]
        if len(partes) < 4 or not partes[2].startswith("https://meli.la/"):
            continue
        titulo, preco, link, imagem = partes[:4]
        info = partes[4] if len(partes) > 4 else ""
        m = re.match(r"(R\$ [\d.,]+)(?: \(era (R\$ [\d.,]+), (-\d+%)\))?", preco)
        nota = re.search(r"(\d\.\d)", info)
        vendas = re.search(r"(\+[\d.]+ ?mil|\+\d+) vendidos", info)
        ofertas[link.rsplit("/", 1)[1]] = dict(
            titulo=titulo, preco=m.group(1), antes=m.group(2), desc=m.group(3), link=link, imagem=imagem,
            nota=nota.group(1) if nota else None,
            vendas=(vendas.group(1).replace("+1000", "+1 mil").replace("mil", " mil").replace("  ", " ") + " vendidos") if vendas else None)
    return ofertas


def foto(o):
    FOTOS.mkdir(parents=True, exist_ok=True)
    pid = re.search(r"D_NQ_NP_(.+)-O\.jpg", o["imagem"]).group(1)
    arq = FOTOS / f"{pid}.jpg"
    if not arq.exists():
        for url in (f"https://http2.mlstatic.com/D_NQ_NP_2X_{pid}-F.jpg", o["imagem"]):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                arq.write_bytes(urllib.request.urlopen(req, timeout=30).read())
                break
            except Exception:
                continue
    return Image.open(arq).convert("RGB")


# ---------- desenho ----------
def fonte(nome, tam):
    return ImageFont.truetype(F + nome, int(tam * K))


BLACK, BOLD, SEMI, REG = "seguibl.ttf", "segoeuib.ttf", "seguisb.ttf", "segoeui.ttf"


def gradiente(w, h, c1=LARANJA1, c2=LARANJA2):
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        d.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(c1, c2)))
    glow = Image.new("L", (w, h), 0)
    ImageDraw.Draw(glow).ellipse([w * 0.45, -h * 0.25, w * 1.4, h * 0.45], fill=90)
    img.paste((255, 170, 120), (0, 0), glow.filter(ImageFilter.GaussianBlur(w // 8)))
    return img


def olho(d, img, cx, cy, r):
    S = r * 2
    m1, m2 = Image.new("L", img.size, 0), Image.new("L", img.size, 0)
    R, off = int(S * 0.46), int(S * 0.28)
    ImageDraw.Draw(m1).ellipse([cx - R, cy - off - R, cx + R, cy - off + R], fill=255)
    ImageDraw.Draw(m2).ellipse([cx - R, cy + off - R, cx + R, cy + off + R], fill=255)
    img.paste(BRANCO, (0, 0), ImageChops.multiply(m1, m2))
    for rr, cor in ((0.15, ESCURO), (0.11, LARANJA1), (0.057, ESCURO)):
        k = int(S * rr)
        d.ellipse([cx - k, cy - k, cx + k, cy + k], fill=cor)
    k = int(S * 0.024)
    d.ellipse([cx + k, cy - 3 * k, cx + 3 * k, cy - k], fill=BRANCO)


def marca(img, d, x, y, tam=34, cor=BRANCO, centro=False):
    f = fonte(BLACK, tam)
    txt = "OLHO NO PREÇO"
    r = int(tam * 1.15 * K)
    total = 2 * r + 14 * K + d.textlength(txt, font=f)
    x0 = x - total / 2 if centro else x
    d.ellipse([x0, y, x0 + 2 * r, y + 2 * r], fill=LARANJA1, outline=BRANCO, width=4 * K)
    olho(d, img, int(x0 + r), int(y + r), int(r * 0.8))
    d.text((x0 + 2 * r + 14 * K, y + r), txt, font=f, fill=cor, anchor="lm")


def aviao(d, x, y, s, cor):
    d.polygon([(x, y + s * 0.45), (x + s, y), (x + s * 0.78, y + s), (x + s * 0.48, y + s * 0.68)], fill=cor)
    d.polygon([(x + s * 0.48, y + s * 0.68), (x + s, y), (x + s * 0.4, y + s * 0.9)], fill=tuple(int(c * 0.85) for c in cor))


def estrela(d, cx, cy, r, cor):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=cor)


def sombra(img, caixa, raio, forca=60, blur=18, cor=(120, 30, 10)):
    x0, y0, x1, y1 = caixa
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([x0, y0 + blur // 2, x1, y1 + blur // 2], raio, fill=forca)
    img.paste(cor, (0, 0), m.filter(ImageFilter.GaussianBlur(blur)))


def caber(d, txt, nome, tam, largura):
    """Fonte no tamanho pedido, diminuindo ate o texto caber na largura."""
    while tam > 40 and d.textlength(txt, font=fonte(nome, tam)) > largura:
        tam -= 4
    return fonte(nome, tam)


def quebrar(d, txt, f, largura, max_linhas=3):
    linhas, atual = [], ""
    for p in txt.split():
        teste = (atual + " " + p).strip()
        if d.textlength(teste, font=f) <= largura:
            atual = teste
        else:
            linhas.append(atual)
            atual = p
    linhas.append(atual)
    if len(linhas) > max_linhas:
        linhas = linhas[:max_linhas]
        while d.textlength(linhas[-1] + "…", font=f) > largura:
            linhas[-1] = linhas[-1].rsplit(" ", 1)[0]
        linhas[-1] += "…"
    return linhas


def foto_no_card(img, d, p, x, y, w, h, raio, pad=0.08):
    sombra(img, (x, y, x + w, y + h), raio, forca=45, cor=(150, 90, 60))
    d.rounded_rectangle([x, y, x + w, y + h], raio, fill=BRANCO)
    p = p.copy()
    p.thumbnail((int(w * (1 - 2 * pad)), int(h * (1 - 2 * pad))), Image.LANCZOS)
    img.paste(p, (x + (w - p.width) // 2, y + (h - p.height) // 2))


def selo(d, x, y, txt, tam=40, cor=VERMELHO, ancora_dir=False):
    f = fonte(BLACK, tam)
    bw = int(d.textlength(txt, font=f)) + int(tam * 0.9 * K)
    bh = int(tam * 1.65 * K)
    if ancora_dir:
        x -= bw
    d.rounded_rectangle([x, y, x + bw, y + bh], bh // 2, fill=cor)
    d.text((x + bw / 2, y + bh / 2), txt, font=f, fill=BRANCO, anchor="mm")
    return bw, bh


def pilula_tg(img, d, cx, y, w, linha1="ENTRE GRÁTIS NO CANAL", linha2="Link na bio  •  Telegram @olho_no_preco"):
    h = 150 * K
    x0 = cx - w // 2
    sombra(img, (x0, y, x0 + w, y + h), h // 2, forca=90)
    d.rounded_rectangle([x0, y, x0 + w, y + h], h // 2, fill=ESCURO)
    ic = 92 * K
    ix = x0 + 30 * K
    d.ellipse([ix, y + (h - ic) // 2, ix + ic, y + (h + ic) // 2], fill=AZUL_TG)
    aviao(d, ix + ic * 0.2, y + (h - ic) // 2 + ic * 0.25, ic * 0.55, BRANCO)
    tx = ix + ic + 28 * K
    d.text((tx, y + h * 0.29), linha1, font=fonte(BLACK, 42), fill=AMARELO, anchor="lm")
    d.text((tx, y + h * 0.68), linha2, font=fonte(SEMI, 31), fill=BRANCO, anchor="lm")


def salvar(img, w, h, caminho):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    img.resize((w, h), Image.LANCZOS).save(caminho, quality=94)


# ---------- slides ----------
def capa(w, h, chapeu, titulo, destaque, sub, fotos, caminho, story=False):
    W, H = w * K, h * K
    img = gradiente(W, H)
    d = ImageDraw.Draw(img)
    cx = W // 2
    top = (250 if story else 56) * K
    marca(img, d, cx, top, tam=34, centro=True)
    y = top + 130 * K
    f = fonte(BOLD, 34)
    cw = int(d.textlength(chapeu, font=f)) + 50 * K
    d.rounded_rectangle([cx - cw // 2, y, cx + cw // 2, y + 64 * K], 32 * K, fill=ESCURO)
    d.text((cx, y + 32 * K), chapeu, font=f, fill=AMARELO, anchor="mm")
    y += 100 * K
    for linha in titulo:
        d.text((cx, y), linha, font=caber(d, linha, BLACK, 108, W - 120 * K), fill=BRANCO, anchor="ma")
        y += int(116 * K)
    d.text((cx, y), destaque, font=caber(d, destaque, BLACK, 120, W - 120 * K), fill=AMARELO, anchor="ma")
    y += int(150 * K)
    fs = fonte(BOLD, 36)
    for linha in sub:
        d.text((cx, y), linha, font=fs, fill=BRANCO, anchor="ma")
        y += int(48 * K)
    # colagem de 3 fotos
    y += 34 * K
    n = len(fotos)
    gap, margem = 24 * K, 60 * K
    cw = (W - 2 * margem - (n - 1) * gap) // n
    ch = min(cw, H - y - (330 if story else 150) * K)
    for i, (p, desc) in enumerate(fotos):
        x = margem + i * (cw + gap)
        foto_no_card(img, d, p, x, y, cw, ch, 30 * K)
        if desc:
            selo(d, x + cw - 12 * K, y + 12 * K, desc, tam=30, ancora_dir=True)
    # arrasta
    yb = y + ch + 36 * K
    f = fonte(BLACK, 34)
    txt = "ARRASTA PRO LADO  →" if not story else "LINK NA BIO  →  @olho.no.preco"
    tw = int(d.textlength(txt, font=f)) + 70 * K
    d.rounded_rectangle([cx - tw // 2, yb, cx + tw // 2, yb + 76 * K], 38 * K, fill=BRANCO)
    d.text((cx, yb + 38 * K), txt, font=f, fill=LARANJA1, anchor="mm")
    salvar(img, w, h, caminho)


def slide_produto(o, n, total, w, h, caminho, story=False):
    W, H = w * K, h * K
    img = Image.new("RGB", (W, H), CREME)
    d = ImageDraw.Draw(img)
    margem = 64 * K
    top = (250 if story else 50) * K
    marca(img, d, margem, top, tam=28, cor=ESCURO)
    f = fonte(BLACK, 32)
    txt = f"{n}/{total}"
    tw = int(d.textlength(txt, font=f)) + 44 * K
    d.rounded_rectangle([W - margem - tw, top + 6 * K, W - margem, top + 62 * K], 28 * K, fill=ESCURO)
    d.text((W - margem - tw / 2, top + 34 * K), txt, font=f, fill=BRANCO, anchor="mm")
    # foto
    y = top + 100 * K
    ch = int(H * (0.36 if story else 0.52))
    foto_no_card(img, d, foto(o), margem, y, W - 2 * margem, ch, 40 * K, pad=0.06)
    if o["desc"]:
        selo(d, margem + 22 * K, y + 22 * K, o["desc"].replace("-", "-") + " OFF", tam=44)
    y += ch + 40 * K
    # titulo
    ft = fonte(BOLD, 44)
    for linha in quebrar(d, o["titulo"], ft, W - 2 * margem, 2):
        d.text((margem, y), linha, font=ft, fill=ESCURO)
        y += int(58 * K)
    y += 14 * K
    # preco
    fp = fonte(BLACK, 104)
    d.text((margem, y), o["preco"], font=fp, fill=LARANJA1)
    pw = d.textlength(o["preco"], font=fp)
    if o["antes"]:
        fa = fonte(SEMI, 40)
        ax, ay = margem + pw + 28 * K, y + 62 * K
        d.text((ax, ay), o["antes"], font=fa, fill=CINZA)
        bb = d.textbbox((ax, ay), o["antes"], font=fa)
        my = (bb[1] + bb[3]) // 2
        d.line([(bb[0] - 4 * K, my), (bb[2] + 4 * K, my)], fill=CINZA, width=4 * K)
    y += 140 * K
    # nota e vendas
    fi = fonte(SEMI, 36)
    x = margem
    if o["nota"]:
        estrela(d, x + 20 * K, y + 24 * K, 20 * K, (255, 176, 0))
        d.text((x + 50 * K, y), o["nota"], font=fi, fill=ESCURO)
        x += 50 * K + d.textlength(o["nota"], font=fi) + 30 * K
    if o["vendas"]:
        d.text((x, y), ("·  " if o["nota"] else "") + o["vendas"], font=fi, fill=CINZA)
    # rodape
    rh = 96 * K
    ry = H - rh - (300 if story else 0) * K
    d.rectangle([0, ry, W, ry + rh], fill=ESCURO)
    fr = fonte(BOLD, 33)
    d.text((W // 2, ry + rh // 2), "Link na bio  →  todos os links e o canal grátis", font=fr, fill=BRANCO, anchor="mm")
    if story:
        d.rectangle([0, ry + rh, W, H], fill=ESCURO)
    salvar(img, w, h, caminho)


def slide_cta(w, h, caminho, story=False, pergunta="Curtiu os achados?"):
    W, H = w * K, h * K
    img = gradiente(W, H)
    d = ImageDraw.Draw(img)
    cx = W // 2
    y = (330 if story else 120) * K
    marca(img, d, cx, y, tam=38, centro=True)
    y += 190 * K
    ft = fonte(BLACK, 92)
    for linha, cor in ((pergunta, BRANCO), ("Tem achado assim", BRANCO), ("TODO DIA.", AMARELO)):
        for sub in quebrar(d, linha, ft, W - 120 * K, 2):
            d.text((cx, y), sub, font=ft, fill=cor, anchor="ma")
            y += int(104 * K)
    y += 30 * K
    fs = fonte(BOLD, 38)
    for linha in ("Só produto bem avaliado e com muita venda.", "Ofertas novas das 8h às 22h, sem spam."):
        d.text((cx, y), linha, font=fs, fill=BRANCO, anchor="ma")
        y += 54 * K
    y += 50 * K
    pilula_tg(img, d, cx, y, W - 120 * K)
    y += 210 * K
    fn = fonte(BOLD, 36)
    for linha in ("Salva este post e manda pra quem", "está procurando presente."):
        d.text((cx, y), linha, font=fn, fill=ESCURO, anchor="ma")
        y += 50 * K
    fr = fonte(REG, 24)
    d.text((cx, H - (330 if story else 60) * K), "Preços podem mudar a qualquer momento. Links de afiliado, sem custo extra pra você.",
           font=fr, fill=(255, 235, 225), anchor="ma")
    salvar(img, w, h, caminho)


def capa_texto(w, h, chapeu, linhas, destaque, sub, caminho):
    W, H = w * K, h * K
    img = gradiente(W, H)
    d = ImageDraw.Draw(img)
    cx = W // 2
    marca(img, d, cx, 70 * K, tam=34, centro=True)
    y = 300 * K
    f = fonte(BOLD, 36)
    cw = int(d.textlength(chapeu, font=f)) + 50 * K
    d.rounded_rectangle([cx - cw // 2, y, cx + cw // 2, y + 68 * K], 34 * K, fill=ESCURO)
    d.text((cx, y + 34 * K), chapeu, font=f, fill=AMARELO, anchor="mm")
    y += 130 * K
    for linha in linhas:
        d.text((cx, y), linha, font=caber(d, linha, BLACK, 120, W - 120 * K), fill=BRANCO, anchor="ma")
        y += 130 * K
    d.text((cx, y), destaque, font=caber(d, destaque, BLACK, 132, W - 120 * K), fill=AMARELO, anchor="ma")
    y += 190 * K
    fs = fonte(BOLD, 40)
    for linha in sub:
        d.text((cx, y), linha, font=fs, fill=BRANCO, anchor="ma")
        y += 56 * K
    f = fonte(BLACK, 34)
    txt = "ARRASTA PRO LADO  →"
    tw = int(d.textlength(txt, font=f)) + 70 * K
    yb = H - 170 * K
    d.rounded_rectangle([cx - tw // 2, yb, cx + tw // 2, yb + 76 * K], 38 * K, fill=BRANCO)
    d.text((cx, yb + 38 * K), txt, font=f, fill=LARANJA1, anchor="mm")
    salvar(img, w, h, caminho)


def slide_texto(n, titulo, corpo, w, h, caminho, total):
    W, H = w * K, h * K
    img = Image.new("RGB", (W, H), CREME)
    d = ImageDraw.Draw(img)
    margem = 80 * K
    marca(img, d, margem, 60 * K, tam=28, cor=ESCURO)
    f = fonte(BLACK, 32)
    txt = f"{n}/{total}"
    tw = int(d.textlength(txt, font=f)) + 44 * K
    d.rounded_rectangle([W - margem - tw, 66 * K, W - margem, 122 * K], 28 * K, fill=ESCURO)
    d.text((W - margem - tw / 2, 94 * K), txt, font=f, fill=BRANCO, anchor="mm")
    y = 300 * K
    r = 90 * K
    d.ellipse([margem, y, margem + 2 * r, y + 2 * r], fill=LARANJA1)
    d.text((margem + r, y + r), str(n), font=fonte(BLACK, 100), fill=BRANCO, anchor="mm")
    y += 2 * r + 60 * K
    ft = fonte(BLACK, 66)
    for linha in quebrar(d, titulo, ft, W - 2 * margem, 3):
        d.text((margem, y), linha, font=ft, fill=ESCURO)
        y += 80 * K
    y += 30 * K
    d.rectangle([margem, y, margem + 120 * K, y + 10 * K], fill=LARANJA1)
    y += 50 * K
    fc = fonte(SEMI, 42)
    for par in corpo.split("\n"):
        for linha in quebrar(d, par, fc, W - 2 * margem, 6):
            d.text((margem, y), linha, font=fc, fill=(70, 60, 54))
            y += 60 * K
        y += 24 * K
    rh = 96 * K
    d.rectangle([0, H - rh, W, H], fill=ESCURO)
    d.text((W // 2, H - rh // 2), "Salva pra lembrar na hora de comprar", font=fonte(BOLD, 33), fill=BRANCO, anchor="mm")
    salvar(img, w, h, caminho)


# ---------- posts ----------
def carrossel(pasta, chapeu, titulo, destaque, sub, ids, of, pergunta="Curtiu os achados?"):
    prods = [of[i] for i in ids]
    capa(1080, 1350, chapeu, titulo, destaque, sub, [(foto(p), p["desc"]) for p in prods[:3]], pasta / "01_capa.jpg")
    for n, p in enumerate(prods, 1):
        slide_produto(p, n, len(prods), 1080, 1350, pasta / f"{n + 1:02d}_produto.jpg")
    slide_cta(1080, 1350, pasta / f"{len(prods) + 2:02d}_final.jpg", pergunta=pergunta)
    print("ok", pasta.name)
    return prods


def educativo(pasta, chapeu, linhas, destaque, sub, itens):
    capa_texto(1080, 1350, chapeu, linhas, destaque, sub, pasta / "01_capa.jpg")
    for n, (t, c) in enumerate(itens, 1):
        slide_texto(n, t, c, 1080, 1350, pasta / f"{n + 1:02d}_dica.jpg", len(itens))
    slide_cta(1080, 1350, pasta / f"{len(itens) + 2:02d}_final.jpg", pergunta="Quer economizar de verdade?")
    print("ok", pasta.name)


def reel(pasta, chapeu, titulo, destaque, sub, ids, of):
    """Video 9:16 com cortes rapidos e zoom lento (para Reels). Sem audio: coloque um audio em alta no app."""
    prods = [of[i] for i in ids]
    tmp = pasta / "quadros"
    quadros = [tmp / "00.jpg"]
    capa(1080, 1920, chapeu, titulo, destaque, sub, [(foto(p), p["desc"]) for p in prods[:3]], quadros[0], story=True)
    for n, p in enumerate(prods, 1):
        q = tmp / f"{n:02d}.jpg"
        slide_produto(p, n, len(prods), 1080, 1920, q, story=True)
        quadros.append(q)
    q = tmp / "99.jpg"
    slide_cta(1080, 1920, q, story=True)
    quadros.append(q)
    dur = [2.2] + [1.8] * len(prods) + [2.6]
    entradas, filtros = [], []
    for i, (q, t) in enumerate(zip(quadros, dur)):
        fr = int(t * 30)
        entradas += ["-loop", "1", "-framerate", "30", "-t", str(t), "-i", str(q)]
        filtros.append(f"[{i}:v]scale=2160:3840,zoompan=z='1+0.04*on/{fr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                       f":d=1:s=1080x1920:fps=30,setsar=1[v{i}]")
    concat = "".join(f"[v{i}]" for i in range(len(quadros))) + f"concat=n={len(quadros)}:v=1:a=0,format=yuv420p[v]"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", *entradas, "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
           "-filter_complex", ";".join(filtros) + ";" + concat, "-map", "[v]", "-map", f"{len(quadros)}:a",
           "-shortest", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-c:a", "aac", "-movflags", "+faststart",
           str(pasta / "reel.mp4")]
    subprocess.run(cmd, check=True)
    print("ok", pasta.name)
    return prods


if __name__ == "__main__":
    of = carregar_ofertas()
    POSTS = {}
    POSTS["01_natal_ate_60"] = carrossel(
        OUT / "01_natal_ate_60", "PRESENTE DE NATAL", ["PRESENTES", "BONS E"], "ATÉ R$ 60",
        ["Achados do Mercado Livre com nota alta", "e milhares de vendas."],
        ["1VFNSMW", "1iWohtS", "1Nn9UY3", "2BhdK2f", "1HuDWK7", "1RcP3eb"], of, "Já achou o presente?")
    POSTS["02_ate_67_off"] = carrossel(
        OUT / "02_ate_67_off", "MERCADO LIVRE", ["DESCONTOS", "DE ATÉ"], "67% OFF",
        ["Produtos que valem a pena,", "com preço bem abaixo do normal."],
        ["1huFfRt", "1iuybXT", "11JDhaL", "25dt8sU", "23FL9vd", "1F568aq"], of)
    educativo(OUT / "03_promocao_falsa", "ANTES DE COMPRAR", ["5 SINAIS DE", "PROMOÇÃO"], "FALSA",
              ["Não caia no desconto de mentira", "nesse fim de ano."],
              [("O “preço antigo” subiu na véspera",
                "Loja que aumenta o preço uns dias antes pra dar um “desconto” enorme depois. Se possível, compare o preço em lojas diferentes antes de fechar."),
               ("Desconto grande demais, loja sem histórico",
                "70% ou 80% OFF numa loja que ninguém conhece é sinal de alerta. Veja a reputação do vendedor e há quanto tempo ele vende."),
               ("Poucas avaliações (ou só elogio genérico)",
                "Prefira produto com centenas ou milhares de vendas e avaliações com foto de quem comprou de verdade."),
               ("Frete que come o desconto",
                "Calcule o total com frete. Às vezes o “mais caro” com frete grátis sai mais barato no fim."),
               ("Pressa demais: “só hoje”, “últimas unidades”",
                "Contagem regressiva serve pra você não pensar. Se a oferta é boa, ela aguenta 2 minutos de pesquisa.")])
    POSTS["04_presente_pra_ele"] = carrossel(
        OUT / "04_presente_pra_ele", "PRESENTE DE NATAL", ["PRESENTE", "PRA ELE"], "ATÉ R$ 180",
        ["Pai, marido, irmão, amigo secreto:", "ideias com preço de oferta."],
        ["2rFfHmk", "2mwjpCe", "1ZRtqUT", "1r7kC4V", "1meK1PY", "2NhuPfm"], of, "Já achou o presente dele?")
    POSTS["05_casa_ate_80"] = carrossel(
        OUT / "05_casa_ate_80", "PRA CASA", ["ACHADOS PRA", "CASA ATÉ"], "R$ 80",
        ["Coisas úteis com milhares de vendas", "e avaliação lá em cima."],
        ["2bHkkVi", "2C679zi", "1HeQn8a", "1LhZwrx", "2pjHthQ", "1wu6NnD"], of)
    educativo(OUT / "06_dicas_mercado_livre", "GUIA RÁPIDO", ["6 DICAS PRA", "PAGAR MENOS"], "NO MERCADO LIVRE",
              ["Salva pra usar na próxima compra."],
              [("Olhe a reputação do vendedor",
                "O termômetro do vendedor mostra se ele entrega no prazo e atende bem. Verde é o que você quer ver."),
               ("Leia as avaliações com foto",
                "Fotos de quem comprou mostram o produto real: tamanho, cor e acabamento. Valem mais que a foto do anúncio."),
               ("Compare o mesmo produto em vários anúncios",
                "O mesmo item costuma aparecer com preços bem diferentes. Pesquise pelo nome e ordene por preço."),
               ("Coloque nos favoritos e espere",
                "Preço sobe e desce o tempo todo. Favoritar ajuda a acompanhar e comprar na hora certa."),
               ("Veja a página de cupons antes de pagar",
                "Sempre confira se tem cupom disponível para a categoria ou para a sua compra."),
               ("Deixe alguém garimpar por você",
                "No nosso canal do Telegram a gente posta só oferta com nota alta e muita venda, todo dia, de graça.")])
    POSTS["07_presente_pra_ela"] = carrossel(
        OUT / "07_presente_pra_ela", "PRESENTE DE NATAL", ["PRESENTE", "PRA ELA"], "ATÉ R$ 220",
        ["Mãe, esposa, irmã, amiga secreta:", "ideias com preço de oferta."],
        ["2LHGC6S", "1dE3TAX", "1AZXW3m", "1y6SbJA", "1EcQVmu", "2DnvBpc"], of, "Já achou o presente dela?")
    POSTS["reel_01_natal"] = reel(
        OUT / "reel_01_natal", "PRESENTE DE NATAL", ["PRESENTES", "BONS E"], "ATÉ R$ 60",
        ["Mercado Livre, nota alta,", "milhares de vendas."],
        ["1VFNSMW", "1iWohtS", "1Nn9UY3", "2BhdK2f", "1HuDWK7", "1RcP3eb"], of)
    POSTS["reel_02_ate_67_off"] = reel(
        OUT / "reel_02_ate_67_off", "MERCADO LIVRE", ["DESCONTOS", "DE ATÉ"], "67% OFF",
        ["Produtos que valem a pena,", "com preço lá embaixo."],
        ["1huFfRt", "1iuybXT", "11JDhaL", "25dt8sU", "2D53yYi", "1F568aq"], of)

    # lista de links para a pagina do site
    import json
    (OUT / "produtos_posts.json").write_text(json.dumps(POSTS, ensure_ascii=False, indent=1), encoding="utf-8")

    # pagina "link na bio": todos os produtos dos posts, com link de afiliado
    from html import escape as esc
    NOMES = {"01_natal_ate_60": "🎄 Presentes até R$ 60", "02_ate_67_off": "🔥 Descontos de até 67%",
             "04_presente_pra_ele": "🎁 Presente pra ele", "05_casa_ate_80": "🏠 Achados pra casa até R$ 80",
             "07_presente_pra_ela": "💝 Presente pra ela", "reel_02_ate_67_off": "🎬 Do reel: até 67% OFF"}
    vistos, secoes = set(), []
    for chave, nome in NOMES.items():
        cards = []
        for p in POSTS[chave]:
            if p["link"] in vistos:
                continue
            vistos.add(p["link"])
            tag = f'<span class="tag">{esc(p["desc"])}</span>' if p["desc"] else ""
            antes = f' <s>{esc(p["antes"])}</s>' if p["antes"] else ""
            cards.append(f'<a class="card" href="{esc(p["link"])}" target="_blank" rel="noopener sponsored">'
                         f'<img src="{esc(p["imagem"])}" alt="" loading="lazy">{tag}<div class="info">'
                         f'<p class="t">{esc(p["titulo"])}</p><p class="p">{esc(p["preco"])}{antes}</p>'
                         f'<span class="loja">Ver no Mercado Livre →</span></div></a>')
        if cards:
            secoes.append(f'<h2>{nome}</h2><div class="grid">{"".join(cards)}</div>')
    pagina = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Olho no Preço — achados do Instagram</title>
<link rel="icon" href="favicon.png"><meta name="description" content="Os produtos dos posts do @olho.no.preco com link direto.">
<style>
:root{{--bg:#fff7f2;--card:#fff;--tx:#1f1a17;--mut:#7a6e66;--acc:#ee4d2d;--bd:#f0e2d8}}
@media(prefers-color-scheme:dark){{:root{{--bg:#16120f;--card:#221c18;--tx:#f5ede7;--mut:#b3a69c;--bd:#3a2f28}}}}
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--tx)}}
.wrap{{max-width:960px;margin:0 auto;padding:24px 16px 48px}}header{{text-align:center;max-width:460px;margin:0 auto 20px}}
.logo{{width:76px;height:76px;border-radius:50%;display:block;margin:0 auto 10px}}h1{{margin:0 0 6px;font-size:1.45rem}}header p{{margin:0 0 14px;color:var(--mut)}}
.btn{{display:block;padding:14px 18px;margin:8px 0;border-radius:14px;background:#2aabee;color:#fff;text-decoration:none;font-weight:700}}
.btn.s{{background:var(--card);color:var(--tx);border:1px solid var(--bd);font-weight:600}}
h2{{font-size:1.1rem;margin:26px 0 12px}}.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:12px}}
.card{{position:relative;background:var(--card);border:1px solid var(--bd);border-radius:14px;overflow:hidden;text-decoration:none;color:inherit;display:flex;flex-direction:column}}
.card img{{width:100%;aspect-ratio:1;object-fit:contain;background:#fff}}
.tag{{position:absolute;top:8px;left:8px;background:#dc1e2d;color:#fff;font-size:.75rem;font-weight:700;padding:3px 7px;border-radius:8px}}
.info{{padding:10px}}.t{{margin:0 0 6px;font-size:.85rem;line-height:1.3;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}}
.p{{margin:0 0 6px;font-weight:700;color:var(--acc)}}.p s{{color:var(--mut);font-weight:400;font-size:.8rem}}.loja{{font-size:.75rem;color:var(--mut)}}
footer{{margin-top:32px;font-size:.75rem;color:var(--mut);text-align:center}}
</style></head><body><div class="wrap">
<header><img class="logo" src="logo.png" alt="Olho no Preço"><h1>Achados do Instagram</h1><p>Toque no produto pra ver no Mercado Livre.</p>
<a class="btn" href="https://t.me/olho_no_preco" target="_blank" rel="noopener">📢 Ofertas novas todo dia no Telegram (grátis)</a>
<a class="btn s" href="./">🛍️ Últimas ofertas do canal</a></header>
{"".join(secoes)}
<footer>Preços e descontos mudam a qualquer momento. Como afiliados, podemos receber comissão pelas compras feitas pelos links, sem custo extra pra você.</footer>
</div></body></html>"""
    (BASE / "docs" / "insta.html").write_text(pagina, encoding="utf-8")
    print("ok docs/insta.html")
