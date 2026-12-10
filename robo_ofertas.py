"""Robo de ofertas: busca produtos com link de afiliado e publica no seu canal do Telegram.

Fontes:
  - Shopee Afiliados (API oficial): busca automatica, o link ja vem com sua comissao.
  - links_manuais.txt: links seus de Mercado Livre, Amazon, AliExpress etc.

Uso:
  python robo_ofertas.py            -> publica de verdade (precisa do config.json preenchido)
  python robo_ofertas.py --simular  -> so mostra o que publicaria, nao envia nada
Somente biblioteca padrao do Python (nao precisa instalar nada).
"""
import hashlib, json, math, sys, time, urllib.request, urllib.parse
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).parent
CONFIG = PASTA / "config.json"
ESTADO = PASTA / "enviados.json"
MANUAIS = PASTA / "links_manuais.txt"
LOG = PASTA / "robo.log"
SHOPEE_URL = "https://open-api.affiliate.shopee.com.br/graphql"


def log(msg):
    linha = f"{datetime.now():%Y-%m-%d %H:%M} {msg}"
    print(linha)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(linha + "\n")


def carregar_json(caminho, padrao):
    try:
        return json.loads(caminho.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return padrao


def http_json(url, dados=None, headers=None):
    corpo = json.dumps(dados).encode() if dados is not None else None
    req = urllib.request.Request(url, data=corpo, headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


# ---------------- Shopee ----------------
def shopee_buscar(cfg, palavra):
    s = cfg["shopee"]
    query = (
        '{productOfferV2(keyword: %s, sortType: %d, page: 1, limit: 30) {nodes {'
        "itemId productName commissionRate priceMin priceMax sales ratingStar imageUrl offerLink priceDiscountRate shopName}}}"
    ) % (json.dumps(palavra), int(s.get("ordenacao", 2)))
    payload = json.dumps({"query": query}, separators=(",", ":"))
    ts = str(int(time.time()))
    assinatura = hashlib.sha256((s["app_id"] + ts + payload + s["secret"]).encode()).hexdigest()
    auth = f"SHA256 Credential={s['app_id']}, Timestamp={ts}, Signature={assinatura}"
    req = urllib.request.Request(SHOPEE_URL, data=payload.encode(),
                                 headers={"Content-Type": "application/json", "Authorization": auth})
    with urllib.request.urlopen(req, timeout=30) as r:
        resp = json.loads(r.read().decode())
    if resp.get("errors"):
        raise RuntimeError(resp["errors"])
    return resp["data"]["productOfferV2"]["nodes"]


def ofertas_shopee(cfg, enviados):
    s = cfg.get("shopee", {})
    if not s.get("app_id") or not s.get("secret"):
        return []
    filtros = cfg.get("filtros", {})
    ofertas = []
    # gira as palavras-chave para variar o conteudo a cada execucao
    palavras = s.get("palavras_chave", [])
    inicio = int(time.time() // 3600) % max(len(palavras), 1)
    for palavra in (palavras[inicio:] + palavras[:inicio])[:3]:
        try:
            itens = shopee_buscar(cfg, palavra)
        except Exception as e:
            log(f"ERRO Shopee '{palavra}': {e}")
            continue
        for p in itens:
            chave = f"shopee:{p['itemId']}"
            preco = float(p.get("priceMin") or 0)
            comissao = float(p.get("commissionRate") or 0)
            vendas = int(p.get("sales") or 0)
            nota = float(p.get("ratingStar") or 0)
            if chave in enviados or preco <= 0:
                continue
            if nota < filtros.get("nota_minima", 4.5) or vendas < filtros.get("vendas_minimas", 100):
                continue
            if comissao < filtros.get("comissao_minima", 0.05) or preco > filtros.get("preco_maximo", 300):
                continue
            ofertas.append({
                "chave": chave, "titulo": p["productName"], "preco": preco, "link": p["offerLink"],
                "imagem": p.get("imageUrl"), "vendas": vendas, "nota": nota,
                "desconto": p.get("priceDiscountRate") or 0, "loja": "Shopee",
                # pontua pelo que deve render mais: comissao em R$ x popularidade
                "pontos": preco * comissao * math.log10(vendas + 10),
            })
    return sorted(ofertas, key=lambda o: o["pontos"], reverse=True)


# ---------------- Links manuais (ML, Amazon, AliExpress...) ----------------
def ofertas_manuais(cfg, enviados):
    if not MANUAIS.exists():
        return []
    tag = cfg.get("amazon_tag", "")
    ofertas = []
    for linha in MANUAIS.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#"):
            continue
        partes = [p.strip() for p in linha.split("|")]
        if len(partes) < 3:
            continue
        titulo, preco, link = partes[0], partes[1], partes[2]
        imagem = (partes[3] if len(partes) > 3 else "") or None
        info = partes[4] if len(partes) > 4 else ""
        if tag and "amazon.com.br" in link and "tag=" not in link:
            link += ("&" if "?" in link else "?") + "tag=" + urllib.parse.quote(tag)
        chave = "manual:" + hashlib.md5(link.encode()).hexdigest()
        if chave in enviados:
            continue
        loja = next((n for d, n in [("mercadoli", "Mercado Livre"), ("meli.la", "Mercado Livre"),
                                    ("amazon", "Amazon"), ("amzn", "Amazon"), ("aliexpress", "AliExpress"),
                                    ("shopee", "Shopee")] if d in link), "")
        ofertas.append({"chave": chave, "titulo": titulo, "preco": preco, "link": link,
                        "imagem": imagem, "loja": loja, "info": info, "pontos": 1e9})  # manuais tem prioridade
    return ofertas


# ---------------- Publicacao ----------------
def esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def montar_texto(o):
    preco = o["preco"]
    preco_txt = f"R$ {preco:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") if isinstance(preco, float) else esc(preco)
    linhas = [f"🔥 <b>{esc(o['titulo'][:120])}</b>", "", f"💰 <b>{preco_txt}</b>"]
    if o.get("desconto"):
        linhas[-1] += f"  (-{o['desconto']}%)"
    if o.get("nota"):
        linhas.append(f"⭐ {o['nota']:.1f}  |  {o['vendas']:,} vendidos".replace(",", "."))
    elif o.get("info"):
        linhas.append(f"⭐ {esc(o['info'])}")
    loja = o.get("loja") or ""
    prep = " no " if loja in ("Mercado Livre", "AliExpress") else " na " if loja else ""
    linhas += ["", f"🛒 Comprar{prep}{loja}: {o['link']}",
               "", "<i>Preço pode mudar a qualquer momento.</i>"]
    return "\n".join(linhas)


def publicar_telegram(cfg, o):
    t = cfg["telegram"]
    base = f"https://api.telegram.org/bot{t['bot_token']}/"
    texto = montar_texto(o)
    if o.get("imagem") and len(texto) <= 1024:
        try:
            http_json(base + "sendPhoto", {"chat_id": t["canal"], "photo": o["imagem"],
                                           "caption": texto, "parse_mode": "HTML"})
            return
        except Exception as e:  # imagem recusada: posta so o texto
            log(f"foto falhou ({e}), enviando texto")
    http_json(base + "sendMessage", {"chat_id": t["canal"], "text": texto, "parse_mode": "HTML"})


HISTORICO = PASTA / "ofertas.json"
SITE = PASTA / "docs"


def preco_txt(p):
    if isinstance(p, (int, float)):
        return f"R$ {p:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return str(p)


def salvar_historico(o):
    hist = carregar_json(HISTORICO, [])
    hist.insert(0, {k: o.get(k) for k in ("titulo", "preco", "link", "imagem", "loja", "nota", "vendas", "desconto")}
                | {"data": datetime.now().isoformat(timespec="minutes")})
    HISTORICO.write_text(json.dumps(hist[:60], ensure_ascii=False, indent=1), encoding="utf-8")


def gerar_site(cfg):
    """Gera site/index.html: pagina de links (tipo Linktree) + vitrine das ultimas ofertas."""
    s = cfg.get("site", {})
    hist = carregar_json(HISTORICO, [])
    botoes = [("📢 Canal de ofertas no Telegram", s.get("telegram_link")),
              ("🎁 Achados dos posts do Instagram", "insta.html"),
              ("📸 Instagram", s.get("instagram_link")),
              ("🛍️ Ofertas da Shopee", s.get("shopee_link"))]
    botoes_html = "".join(f'<a class="btn" href="{esc(u)}" target="_blank" rel="noopener">{t}</a>' for t, u in botoes if u)
    cards = []
    for o in hist[:30]:
        img = f'<img src="{esc(o["imagem"])}" alt="" loading="lazy">' if o.get("imagem") else '<div class="noimg">🛒</div>'
        extra = f'<span class="tag">-{o["desconto"]}%</span>' if o.get("desconto") else ""
        cards.append(
            f'<a class="card" href="{esc(o["link"])}" target="_blank" rel="noopener sponsored">{img}{extra}'
            f'<div class="info"><p class="t">{esc(o["titulo"][:80])}</p><p class="p">{esc(preco_txt(o["preco"]))}</p>'
            f'<span class="loja">{esc(o.get("loja") or "Ver oferta")} →</span></div></a>')
    vitrine = "".join(cards) or '<p class="vazio">As primeiras ofertas aparecem aqui em breve. Entre no canal para não perder!</p>'
    titulo = esc(s.get("titulo", "Achadinhos do Dia"))
    html = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{titulo} — ofertas e promoções</title>
<link rel="icon" href="favicon.png"><meta property="og:image" content="https://olhonopreco.github.io/logo.png"><meta name="description" content="Achadinhos e promoções da Shopee, Mercado Livre e Amazon selecionados todo dia.">
<style>
:root{{--bg:#fff7f2;--card:#fff;--tx:#1f1a17;--mut:#7a6e66;--acc:#ee4d2d;--acc2:#ff7a45;--bd:#f0e2d8}}
@media(prefers-color-scheme:dark){{:root{{--bg:#16120f;--card:#221c18;--tx:#f5ede7;--mut:#b3a69c;--bd:#3a2f28}}}}
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--tx)}}
.wrap{{max-width:960px;margin:0 auto;padding:28px 16px 48px}}
header{{text-align:center;max-width:460px;margin:0 auto 28px}}
.logo{{width:84px;height:84px;border-radius:50%;margin:0 auto 12px;display:block}}
h1{{margin:0 0 6px;font-size:1.6rem}}header p{{margin:0 0 18px;color:var(--mut)}}
.btn{{display:block;padding:14px 18px;margin:10px 0;border-radius:14px;background:var(--acc);color:#fff;text-decoration:none;font-weight:600}}
.btn:not(:first-of-type){{background:var(--card);color:var(--tx);border:1px solid var(--bd)}}
h2{{font-size:1.1rem;margin:8px 0 14px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:12px}}
.card{{position:relative;background:var(--card);border:1px solid var(--bd);border-radius:14px;overflow:hidden;text-decoration:none;color:inherit;display:flex;flex-direction:column}}
.card img,.noimg{{width:100%;aspect-ratio:1;object-fit:cover;background:#eee;display:grid;place-items:center;font-size:40px}}
.tag{{position:absolute;top:8px;left:8px;background:var(--acc);color:#fff;font-size:.75rem;font-weight:700;padding:3px 7px;border-radius:8px}}
.info{{padding:10px}}.t{{margin:0 0 6px;font-size:.85rem;line-height:1.3;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}}
.p{{margin:0 0 6px;font-weight:700;color:var(--acc)}}.loja{{font-size:.75rem;color:var(--mut)}}
.vazio{{grid-column:1/-1;color:var(--mut);text-align:center}}footer{{margin-top:32px;font-size:.75rem;color:var(--mut);text-align:center}}
</style></head><body><div class="wrap">
<header><img class="logo" src="logo.png" alt="Olho no Preço"><h1>{titulo}</h1><p>A gente fica de olho no preço por você</p>{botoes_html}</header>
<h2>Últimas ofertas</h2><div class="grid">{vitrine}</div>
<footer>Atualizado em {datetime.now():%d/%m/%Y %H:%M}. Preços podem mudar. Como afiliados, podemos receber comissão pelas compras feitas pelos links, sem custo extra para você.</footer>
</div></body></html>"""
    SITE.mkdir(exist_ok=True)
    (SITE / "index.html").write_text(html, encoding="utf-8")


def carregar_config():
    """config.json (no PC) ou config.exemplo.json (na nuvem); chaves secretas podem vir de variaveis de ambiente."""
    import os
    cfg = carregar_json(CONFIG, None) or carregar_json(PASTA / "config.exemplo.json", {})
    for var, (sec, campo) in {"TELEGRAM_TOKEN": ("telegram", "bot_token"), "SHOPEE_APP_ID": ("shopee", "app_id"),
                              "SHOPEE_SECRET": ("shopee", "secret")}.items():
        if os.environ.get(var):
            cfg.setdefault(sec, {})[campo] = os.environ[var]
    return cfg


def main():
    cfg = carregar_config()
    if "--site" in sys.argv:
        gerar_site(cfg)
        return
    simular = "--simular" in sys.argv
    if not simular and "COLE_AQUI" in cfg.get("telegram", {}).get("bot_token", "COLE_AQUI"):
        log("Falta o token do Telegram (config.json ou variavel TELEGRAM_TOKEN).")
        return
    hora = datetime.now().hour
    ini, fim = cfg.get("horario", [8, 22])
    if not simular and not (ini <= hora < fim):
        return  # fora do horario de postar
    estado = carregar_json(ESTADO, {"enviados": {}})
    enviados = estado["enviados"]
    ofertas = ofertas_manuais(cfg, enviados) + ofertas_shopee(cfg, enviados)
    ofertas.sort(key=lambda o: o["pontos"], reverse=True)
    if not ofertas:
        log("Nenhuma oferta nova encontrada.")
        return
    for o in ofertas[: int(cfg.get("posts_por_execucao", 2))]:
        if simular:
            print("\n----- SIMULACAO -----\n" + montar_texto(o))
            continue
        try:
            publicar_telegram(cfg, o)
            enviados[o["chave"]] = datetime.now().isoformat(timespec="minutes")
            salvar_historico(o)
            log(f"Publicado: {o['loja']} | {o['titulo'][:60]}")
        except Exception as e:
            log(f"ERRO ao publicar '{o['titulo'][:40]}': {e}")
    if not simular:
        ESTADO.write_text(json.dumps(estado, ensure_ascii=False, indent=1), encoding="utf-8")
        gerar_site(cfg)


if __name__ == "__main__":
    main()
