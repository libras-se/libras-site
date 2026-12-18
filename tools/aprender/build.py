#!/usr/bin/env python3
"""Gera as páginas das áreas educativas (Aprender Libras, Cultura Surda, Atividades,
Materiais e Jogos) a partir de tools/aprender/paginas/*.html.

Cada fonte começa com um bloco <!--META {json} META--> e traz o <style>, o <main> e o
<script> próprios da página. Header, footer, fontes, variáveis e JS de navegação vêm dos
mesmos partials canônicos usados pelas páginas de sinal (tools/sinais/partials/).

Uso:  python3 tools/aprender/build.py          (gera tudo)
      python3 tools/aprender/build.py jogos     (só as fontes cujo nome começa com "jogos")
"""
import html
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
_spec = importlib.util.spec_from_file_location("icones", ROOT / "tools/jogos/icones.py")
ICONES = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ICONES)  # ícones dos joguinhos: {{ICONE_JOGO:nome}}
SITE = "https://libras.se"
PARTIALS = {p.stem + "_" + p.suffix[1:]: p.read_text() for p in (ROOT / "tools/sinais/partials").iterdir() if p.is_file()}
BASE_CSS = (HERE / "base.css").read_text()
_spec = importlib.util.spec_from_file_location("home", ROOT / "tools/blog/home.py")
home = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(home)  # miniaturas leves das capas do blog
novidades = home.novidades  # faixa de inscrição por e-mail (LSE:NEWS)
SKIP = '<a href="#main-content" class="skip-link">Pular para o conteúdo principal</a>'

# Medição igual em todas as páginas: gtag.js (eventos gtag('event') chegam ao GA4) + GTM (tags do container).
GTM = """<script async src="https://www.googletagmanager.com/gtag/js?id=G-2GD3C5XV1L"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());gtag('config','G-2GD3C5XV1L');gtag('config','AW-16996694944');</script>
<!-- Google Tag Manager -->
<script>(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':
new Date().getTime(),event:'gtm.js'});var f=d.getElementsByTagName(s)[0],
j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src=
'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);
})(window,document,'script','dataLayer','GTM-WZ7MN3KX');</script>
<!-- End Google Tag Manager -->"""

GTM_NOSCRIPT = ('<noscript><iframe src="https://www.googletagmanager.com/ns.html?id=GTM-WZ7MN3KX" '
                'height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>')


REDES = ["https://instagram.com/libras.se", "https://youtube.com/@librasse", "https://linkedin.com/company/librasse",
         "https://facebook.com/librasse", "https://tiktok.com/@libras.se"]


def com_redes(x):
    """Toda Organization LIBRAS.SE do JSON-LD leva as redes sociais (sameAs)."""
    if isinstance(x, list):
        return [com_redes(i) for i in x]
    if isinstance(x, dict):
        x = {k: com_redes(v) for k, v in x.items()}
        if x.get("@type") == "Organization" and x.get("name") == "LIBRAS.SE" and "sameAs" not in x:
            x["sameAs"] = REDES
    return x


def esc(s):
    return html.escape(s, quote=True)


def sinais_jogos():
    """Sinais com vídeo publicado, no formato enxuto que os jogos usam."""
    data = json.loads((ROOT / "sinal/sinais.json").read_text())
    out = []
    for s in data["sinais"]:
        if not (ROOT / f"assets/videos/sinais/{s['slug']}.mp4").exists():
            continue
        out.append({"s": s["slug"], "p": s["palavra"], "c": s["categoria"],
                    "i": (ROOT / f"assets/img/sinais/{s['slug']}.webp").exists(),
                    "f": (ROOT / f"assets/img/sinais/figurinhas/{s['slug']}.webp").exists()})
    return out


AREAS = [("Aprender Libras", "/aprender-libras/"), ("Vocabulário em vídeo", "/sinal/"), ("Sinais básicos", "/aprender-libras/sinais-basicos/"),
         ("Alfabeto", "/aprender-libras/alfabeto-em-libras/"),
         ("Jogos", "/jogos/"), ("Atividades", "/atividades/"), ("Materiais", "/materiais/"),
         ("Cultura surda", "/cultura-surda/"), ("Glossário", "/glossario/")]


# Cabeçalho das páginas de jogo ("header": "jogo" no META): o mesmo do Sinal do dia (/jogo/).
JOGOS = [("sinal-do-dia", "Sinal do dia", "/jogo/", "Descubra a palavra do dia em até seis tentativas."),
         ("jogo-da-memoria", "Jogo da memória", "/jogos/jogo-da-memoria-libras/", "Forme pares entre o sinal em vídeo e a palavra."),
         ("quiz-de-libras", "Que sinal é esse?", "/jogos/quiz-de-libras/", "Assista ao sinal e escolha a palavra certa."),
         ("desafio-da-datilologia", "Desafio da datilologia", "/jogos/desafio-da-datilologia/", "Leia a palavra soletrada com as mãos."),
         ("jogo-do-oi", "Jogo do Oi", "/jogo/oi/", "Faça o sinal para a câmera e a IA reconhece.")]


def header_jogo():
    grade = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true" focusable="false">'
             '<rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/></svg>')
    return (SKIP + '\n<header class="jhdr" role="banner"><div class="w jhdr-in"><div class="logo-wrap">'
            f'<a href="/jogos/" class="logo-ico" aria-label="Todos os joguinhos">{ICONES.svg("joguinhos")}</a>'
            '<a href="https://libras.se/" class="logo" aria-label="LIBRAS.SE, Página inicial">LIBRAS.SE</a><span class="logo-tag">Joguinhos</span></div>'
            f'<div class="hdr-right"><a class="icon-btn" href="/jogos/" aria-label="Todos os jogos">{grade}</a>'
            '<a class="icon-btn" href="#como" aria-label="Como jogar">?</a></div></div></header>')


JOGO_CSS = """
.jhdr{background:rgba(14,53,56,.93);backdrop-filter:var(--blur);-webkit-backdrop-filter:var(--blur);border-bottom:1px solid rgba(79,209,197,.15);position:sticky;top:0;z-index:100}
.jhdr-in{height:58px;display:flex;align-items:center;justify-content:space-between}
.jhdr .logo-wrap{display:flex;align-items:center;gap:10px}
.jhdr .logo-ico{width:34px;height:34px;border-radius:50%;flex-shrink:0;display:block;transition:transform .4s cubic-bezier(.34,1.56,.64,1)}
.jhdr .logo-ico:hover{transform:scale(1.12) rotate(-8deg)}
.jhdr .logo{font-weight:1000;font-size:1.38rem;letter-spacing:-.03em;background:var(--gb);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;line-height:1}
.jhdr .logo-tag{font-weight:300;font-size:.95rem;color:#9eadaf;line-height:1}
.jhdr .hdr-right{display:flex;align-items:center;gap:8px}
.jhdr .icon-btn{width:36px;height:36px;border-radius:50%;border:1px solid rgba(79,209,197,.22);background:rgba(79,209,197,.08);color:var(--tl);display:flex;align-items:center;justify-content:center;font-size:.95rem;font-weight:700;transition:var(--tr)}
.jhdr .icon-btn svg{width:16px;height:16px}
.jhdr .icon-btn:hover{background:rgba(79,209,197,.18);transform:scale(1.06)}
.jhdr a:focus-visible{outline:3px solid var(--teal);outline-offset:3px}
@media(max-width:520px){.jhdr .logo-tag{display:none}}
/* título do jogo, claro, com o ícone ao lado do nome */
.jt{padding:24px 0 6px}
.jt .bc{color:var(--txm);margin-bottom:14px}.jt .bc a{color:var(--txs)}.jt .bc a:hover{color:var(--p1)}
.jt h1{font-size:clamp(1.9rem,calc(4.2vw * var(--fz,1)),3rem);font-weight:900;letter-spacing:-.035em;color:var(--p1);line-height:1.08}
.jt h1 em{font-style:normal;background:linear-gradient(130deg,#14767c 0%,#1aa8b0 60%,#2eb8c0 100%);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}
.jt .hero-jogo{filter:drop-shadow(0 10px 22px rgba(20,118,124,.28))}
.game-wrap{padding-top:18px}
/* como jogar: uma caixa só, dividida em 1º, 2º e 3º */
.how{display:grid;grid-template-columns:repeat(3,1fr);gap:0;background:#fff;border:1px solid var(--border2);border-radius:26px;box-shadow:var(--sh);overflow:hidden}
.how>div{background:none;border:none;box-shadow:none;border-radius:0;padding:24px 26px}
.how>div+div{border-left:1px dashed rgba(14,53,56,.16)}
.how b{display:inline-flex;align-items:center;justify-content:center;min-width:46px;height:46px;padding:0 10px;border-radius:14px;background:rgba(79,209,197,.14);font-size:1.15rem;font-weight:900;color:var(--teal-dd);line-height:1;margin-bottom:12px}
.how-lado .how-t{display:flex;align-items:center;gap:12px;margin-bottom:8px;background:none;border:none;box-shadow:none;border-radius:0;padding:0}
.how-lado .how-t b{margin-bottom:0;flex-shrink:0}
.how-lado .how-t h3{margin:0;font-size:1.02rem;font-weight:900;color:var(--p1);line-height:1.25}
.how-lado p{font-size:.85rem;font-weight:300;color:var(--txm);line-height:1.55;margin:0}
@media(max-width:760px){.how{grid-template-columns:1fr}.how>div+div{border-left:none;border-top:1px dashed rgba(14,53,56,.16)}}
/* outros joguinhos */
.oj-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
.oj{display:flex;align-items:center;gap:14px;background:#fff;border:1px solid var(--border2);border-radius:22px;padding:14px 16px;box-shadow:var(--sh);transition:transform .4s cubic-bezier(.34,1.56,.64,1),box-shadow .3s}
.oj:hover{transform:translateY(-5px);box-shadow:var(--shm)}
.oj:focus-visible{outline:3px solid var(--teal);outline-offset:3px}
.oj-ico{width:58px;flex-shrink:0;transition:transform .4s cubic-bezier(.34,1.56,.64,1)}
.oj:hover .oj-ico{transform:scale(1.1) rotate(-6deg)}
.oj b{display:block;font-size:.95rem;font-weight:900;color:var(--p1);line-height:1.2;margin-bottom:3px}
.oj small{display:block;font-size:.78rem;font-weight:300;color:var(--txs);line-height:1.4}
@media(max-width:980px){.oj-grid{grid-template-columns:repeat(2,1fr)}}
@media(max-width:520px){.oj-grid{grid-template-columns:1fr}}
"""

JOGO_JS = """
const rvO = new IntersectionObserver(entries => {
  entries.forEach(e => { if (e.isIntersecting) { e.target.classList.add('on'); rvO.unobserve(e.target); } });
}, { threshold: 0.1, rootMargin: '0px 0px -24px 0px' });
document.querySelectorAll('.rv').forEach(el => rvO.observe(el));
document.querySelectorAll('a[href^="#"]').forEach(a => a.addEventListener('click', function (e) {
  const t = document.querySelector(this.getAttribute('href'));
  if (t) { e.preventDefault(); t.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
}));
"""


def outros_jogos(atual):
    """{{OUTROS_JOGOS:slug-do-icone}}: cartões dos outros joguinhos, com o ícone de cada um."""
    cards = "".join(
        f'<a class="oj" href="{u}"><span class="oj-ico">{ICONES.svg(ic)}</span><span><b>{esc(n)}</b><small>{esc(d)}</small></span></a>'
        for ic, n, u, d in JOGOS if ic != atual)
    return ('<section class="sec" aria-labelledby="outros"><div class="w"><div class="sec-head"><span class="lbl">Mais joguinhos</span>'
            '<h2 id="outros">Jogue também</h2></div><div class="oj-grid">' + cards + '</div></div></section>')


RANKING_V = "2"


def ranking(jogo):
    """{{RANKING:jogo}}: quadro do ranking (assets/js/jogos-ranking.js), logo abaixo do jogo."""
    return (f'<link rel="stylesheet" href="/assets/css/jogos-ranking.css?v={RANKING_V}">'
            f'<section class="rk-sec" id="ranking" data-jogo="{jogo}" aria-labelledby="rk-t"><div class="rk-w"><div class="rk">'
            '<div class="rk-cab"><div><span class="rk-lbl">Ranking</span><h2 id="rk-t">Quem mais pontua</h2>'
            '<p>Entre com nome e e-mail. Depois de confirmar o e-mail, cada partida soma pontos no mural, aqui no site e no app Jogos em Libras.</p></div></div>'
            '<div class="rk-corpo"><p class="rk-vazio">Carregando o ranking...</p></div>'
            f'</div></div></section><script src="/assets/js/jogos-ranking.js?v={RANKING_V}" defer></script>')


def areas_nav(url, fim=False):
    """Faixa de navegação entre as áreas educativas, logo abaixo do hero (ou no fim da página, nos jogos)."""
    links = []
    for n, u in AREAS:
        atual = url == u or (u != "/aprender-libras/" and url.startswith(u))
        links.append(f'<a href="{u}"' + (' aria-current="page"' if atual else "") + f">{esc(n)}</a>")
    if fim:
        return ('<nav class="areas-strip fim no-print" aria-label="Continue aprendendo Libras"><div class="w">'
                '<span class="areas-ttl">Continue aprendendo</span><div class="areas-nav">' + "".join(links) + "</div></div></nav>")
    return ('<nav class="areas-strip no-print" aria-label="Áreas para aprender Libras"><div class="w"><div class="areas-nav">'
            + "".join(links) + "</div></div></nav>")


def cards_sinais(slugs):
    """Cartões estáticos (indexáveis) de sinais com vídeo: {{SINAIS:agua,casa,...}} na fonte."""
    por_slug = {s["slug"]: s for s in json.loads((ROOT / "sinal/sinais.json").read_text())["sinais"]}
    out = []
    for slug in slugs.split(","):
        s = por_slug[slug]
        assert (ROOT / f"assets/videos/sinais/{slug}.mp4").exists(), f"sinal sem vídeo: {slug}"
        out.append(f"""<a class="sb-card" href="/sinal/{slug}/" data-video="/assets/videos/sinais/{slug}.mp4">
  <span class="sb-vis"><img src="/assets/videos/sinais/{slug}.webp" alt="Intérprete fazendo o sinal de {esc(s['palavra'])} em Libras" width="1280" height="720" loading="lazy" decoding="async"></span>
  <span class="sb-txt"><b>{esc(s['palavra'])}</b><small>{esc(s['resumo'].split('.')[0])}.</small></span>
</a>""")
    return "\n".join(out)


def post_blog(slug):
    """Título, resumo e capa de um post do catálogo, lidos do próprio HTML do post."""
    f = ROOT / "blog" / slug / "index.html"
    assert f.exists(), f"post inexistente no blog: {slug}"
    t = f.read_text()
    assert 'http-equiv="refresh"' not in t, f"{slug} virou redirecionamento: troque pelo post de destino em tools/aprender/paginas/"
    def meta(attr, nome):
        m = re.search(rf'<meta {attr}="{nome}" content="([^"]*)"', t)
        return html.unescape(m.group(1)) if m else ""
    titulo = re.sub(r"\s*\|\s*(Blog )?LIBRAS\.SE\s*$", "", meta("property", "og:title") or re.search(r"<title>([^<]*)", t).group(1), flags=re.I)
    img = meta("property", "og:image").replace(SITE, "")
    return {"titulo": titulo, "desc": meta("name", "description"), "img": img if (ROOT / img.lstrip("/")).exists() else ""}


def leia_no_blog(slugs):
    """{{LEIA_NO_BLOG:slug1,slug2,slug3}}: cartões de posts que já existem no catálogo do blog."""
    cards = []
    for slug in slugs.split(","):
        p = post_blog(slug)
        img = (f'<span class="lb-img">{home.img({"slug": slug, "img": p["img"]}, (480, 960), "(max-width:640px) 92vw, 380px", alt="")}</span>'
               if p["img"] else "")
        cards.append(f'<a class="lb-card" href="/blog/{slug}/">{img}<span class="lb-txt"><b>{esc(p["titulo"])}</b>'
                     f'<small>{esc(p["desc"][:120].rsplit(" ", 1)[0] + "…" if len(p["desc"]) > 120 else p["desc"])}</small></span></a>')
    return ('<section class="sec lb no-print" aria-labelledby="lb-t"><div class="w"><div class="sec-head"><span class="lbl">No blog</span>'
            '<h2 id="lb-t">Leia também no blog da LIBRAS.SE</h2></div><div class="lb-grid">' + "".join(cards) +
            '</div><p class="lb-more"><a href="/blog/">Ver todos os posts do blog</a></p></div></section>')


def breadcrumb(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": SITE + u} for i, (n, u) in enumerate(items, 1)]}


def breadcrumb_html(items):
    seta = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" aria-hidden="true"><polyline points="9 18 15 12 9 6"/></svg>'
    partes = []
    for i, (n, u) in enumerate(items):
        if i == len(items) - 1:
            partes.append(f'<span aria-current="page">{esc(n)}</span>')
        else:
            partes.append(f'<a href="{u}">{esc(n)}</a>')
    return f'<nav class="bc" aria-label="Você está em">{seta.join(partes)}</nav>'


MUDOU = set()  # páginas cujo HTML mudou nesta execução: ganham lastmod de hoje no sitemap


def build(src):
    text = src.read_text()
    m = re.match(r"\s*<!--META\s*(\{.*?\})\s*META-->\s*", text, re.S)
    assert m, f"{src.name}: bloco META ausente"
    meta = json.loads(m.group(1))
    body = text[m.end():]
    url = SITE + meta["url"]
    graph = com_redes([breadcrumb(meta["breadcrumb"])] + meta.get("jsonld", []))
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=1)
    og_image = SITE + meta.get("og_image", "/assets/img/og/blog.webp")

    body = body.replace("{{BREADCRUMB}}", breadcrumb_html(meta["breadcrumb"]))
    # quantos sinais do sinalário têm vídeo de intérprete publicado (a Bruna e os gravados no Estúdio)
    body = body.replace("{{N_SINAIS_VIDEO}}", str(len(sinais_jogos())))
    body = re.sub(r"\{\{SINAIS:([a-z0-9,\-]+)\}\}", lambda m: cards_sinais(m.group(1)), body)
    body = re.sub(r"\{\{ICONE_JOGO:([a-z\-]+)(?:\|([a-z\- ]+))?\}\}", lambda m: ICONES.svg(m.group(1), m.group(2) or ""), body)
    body = re.sub(r"\{\{OUTROS_JOGOS:([a-z\-]+)\}\}", lambda m: outros_jogos(m.group(1)), body)
    body = re.sub(r"\{\{RANKING:([a-z\-]+)\}\}", lambda m: ranking(m.group(1)), body)
    body = re.sub(r"\{\{LEIA_NO_BLOG:([a-z0-9,\-]+)\}\}", lambda m: leia_no_blog(m.group(1)), body)
    if "{{PALAVRAS_JSON}}" in body:
        pal = json.loads((HERE / "palavras.json").read_text())
        pal.pop("_leia", None)
        body = body.replace("{{PALAVRAS_JSON}}", json.dumps(pal, ensure_ascii=False, separators=(",", ":")))
    if "{{SINAIS_JSON}}" in body:
        body = body.replace("{{SINAIS_JSON}}", json.dumps(sinais_jogos(), ensure_ascii=False, separators=(",", ":")))

    style = re.search(r"<style>(.*?)</style>", body, re.S)
    page_css = style.group(1) if style else ""
    body = body[:style.start()] + body[style.end():] if style else body
    scripts = re.findall(r"<script>.*?</script>", body, re.S)
    for s in scripts:
        body = body.replace(s, "")
    main = body.strip()
    if meta.get("areas_nav", True) == "fim":  # jogos: a faixa de áreas vai para o fim da página
        i = main.rindex("</main>")
        main = main[:i] + areas_nav(meta["url"], fim=True) + "\n" + main[i:]
    elif meta.get("areas_nav", True):
        main = main.replace('<main id="main-content">', '<main id="main-content">\n' + areas_nav(meta["url"]), 1)

    jogo = meta.get("header") == "jogo"
    if jogo:
        header = header_jogo()
        page_css = page_css + JOGO_CSS
    else:
        header = PARTIALS["header_html"].replace(SKIP, SKIP + "\n\n" + PARTIALS["promo-body_html"], 1)
    out = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
{GTM}

<!-- Página gerada por tools/aprender/build.py a partir de tools/aprender/paginas/{src.name}. Edite a fonte, não este arquivo. -->
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(meta["title"])}</title>
<meta name="description" content="{esc(meta["desc"])}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">
<meta property="og:type" content="website">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{esc(meta.get("og_title", meta["title"]))}">
<meta property="og:description" content="{esc(meta.get("og_desc", meta["desc"]))}">
<meta property="og:image" content="{og_image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="pt_BR">
<meta property="og:site_name" content="LIBRAS.SE">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@librasse">
<meta name="twitter:image" content="{og_image}">
<link rel="icon" href="/assets/img/favicon/cropped-FAVICONpng-1-32x32.png">
<link rel="apple-touch-icon" href="/assets/img/favicon/cropped-FAVICONpng-1-180x180.png">
<link rel="manifest" href="/manifest.json">
<meta name="theme-color" content="#4fd1c5">
<link rel="preload" href="/assets/fonts/museo-sans-rounded-300.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/museo-sans-rounded-900.woff2" as="font" type="font/woff2" crossorigin>
<script type="application/ld+json">
{ld}
</script>
<style>
{PARTIALS["fonts_css"]}
{PARTIALS["vars_css"]}
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
html{{scroll-behavior:smooth}}
body{{font-family:'M',system-ui,sans-serif;background:var(--bg);color:var(--txt);line-height:1.65;-webkit-font-smoothing:antialiased}}
a{{text-decoration:none;color:inherit}}
{PARTIALS["header_css"]}
/* Nav sempre sólida: o hero destas páginas é escuro */
#nav{{background:rgba(240,250,250,.92);backdrop-filter:var(--blur);-webkit-backdrop-filter:var(--blur);box-shadow:0 1px 0 rgba(79,209,197,.12),0 2px 20px rgba(10,34,37,.05);padding:14px 0}}
{PARTIALS["utils_css"]}
{BASE_CSS}
{page_css.strip()}
{PARTIALS["footer_css"]}
</style>
{PARTIALS["promo-css_html"]}<script src="/assets/js/libras-lead.js" defer></script>
</head>
<body>
{GTM_NOSCRIPT}
{header}

{main}

{PARTIALS["footer_html"]}

<script>
{JOGO_JS if jogo else PARTIALS["base_js"]}
</script>
{"".join(scripts)}
{"" if jogo else PARTIALS["promo-js_html"]}</body>
</html>
"""
    sobra = re.findall(r"\{\{[A-Z_]+\}\}", out)
    assert not sobra, f"{src.name}: marcadores sem substituição {sobra}"
    dest = ROOT / meta["url"].strip("/") / "index.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    out = novidades.aplica(out)
    if not dest.exists() or dest.read_text() != out:
        MUDOU.add(meta["url"])
    dest.write_text(out)
    return meta["url"]


def sitemap():
    """Mantém o bloco <!-- APRENDER:SITEMAP --> do sitemap.xml com todas as páginas e PDFs desta área."""
    from datetime import date
    hoje = date.today().isoformat()
    urls = []
    for src in sorted((HERE / "paginas").glob("*.html")):
        meta = json.loads(re.match(r"\s*<!--META\s*(\{.*?\})\s*META-->", src.read_text(), re.S).group(1))
        prio = "0.8" if meta["url"].count("/") == 2 else "0.7"
        urls.append((meta["url"], prio))
    urls += [("/assets/materiais/" + p.name, "0.5") for p in sorted((ROOT / "assets/materiais").glob("*.pdf"))]
    p = ROOT / "sitemap.xml"
    text = p.read_text()
    antigo = re.search(r"  <!-- APRENDER:SITEMAP -->.*?<!-- /APRENDER:SITEMAP -->\n", text, re.S)
    datas = dict(re.findall(r"<loc>(https://libras\.se[^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>", antigo.group(0))) if antigo else {}
    bloco = "  <!-- APRENDER:SITEMAP -->\n" + "".join(
        f"  <url>\n    <loc>{SITE}{u}</loc>\n    <lastmod>{hoje if u in MUDOU else datas.get(SITE + u, hoje)}</lastmod>\n"
        f"    <changefreq>monthly</changefreq>\n    <priority>{pr}</priority>\n  </url>\n" for u, pr in urls) + "  <!-- /APRENDER:SITEMAP -->\n"
    text = text.replace(antigo.group(0), bloco) if antigo else text.replace("</urlset>", bloco + "</urlset>")
    p.write_text(text)
    return len(urls)


def catalogo_jogos():
    """assets/jogos/sinais.json: fonte única dos sinais para os jogos do site e do app Jogos em Libras.

    Só entra sinal com vídeo publicado. `bytes` do vídeo serve de versão para o app saber o que baixar de novo.
    O site segue com a lista embutida em cada página (abre sem esperar outro arquivo); o app lê este JSON.
    """
    from datetime import date
    data = json.loads((ROOT / "sinal/sinais.json").read_text())
    sinais = []
    for s in data["sinais"]:
        slug = s["slug"]
        mp4 = ROOT / f"assets/videos/sinais/{slug}.mp4"
        if not mp4.exists():
            continue
        ilus = ROOT / f"assets/img/sinais/{slug}.webp"
        sinais.append({
            "slug": slug,
            "palavra": s["palavra"],
            "categoria": s["categoria"],
            "resumo": s.get("resumo", ""),
            "exemplo": (s.get("exemplos") or [""])[0],
            "video": f"/assets/videos/sinais/{slug}.mp4",
            "poster": f"/assets/videos/sinais/{slug}.webp",
            "ilustracao": f"/assets/img/sinais/{slug}.webp" if ilus.exists() else None,
            "bytes": mp4.stat().st_size,
            "pagina": f"/sinal/{slug}/",
        })
    pal = json.loads((HERE / "palavras.json").read_text())
    pal.pop("_leia", None)
    out = {
        "_leia": "Gerado por tools/aprender/build.py (catalogo_jogos). Não edite à mão: edite sinal/sinais.json e tools/aprender/palavras.json.",
        "versao": 1,
        "atualizado_em": date.today().isoformat(),
        "base": SITE,
        "interprete": data.get("interprete"),
        "categorias": sorted({x["categoria"] for x in sinais}),
        "sinais": sinais,
        "datilologia": pal,
    }
    dest = ROOT / "assets/jogos/sinais.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    novo = json.dumps(out, ensure_ascii=False, indent=1)
    # Não muda a data à toa: só regrava se o conteúdo (sem a data) mudou.
    if dest.exists():
        velho = json.loads(dest.read_text())
        if {k: v for k, v in velho.items() if k != "atualizado_em"} == {k: v for k, v in out.items() if k != "atualizado_em"}:
            return len(sinais)
    dest.write_text(novo + "\n")
    return len(sinais)


if __name__ == "__main__":
    filtro = sys.argv[1] if len(sys.argv) > 1 else ""
    feitas = [build(p) for p in sorted((HERE / "paginas").glob("*.html")) if p.stem.startswith(filtro)]
    print("\n".join(f"ok  {u}" for u in feitas) or "nenhuma página encontrada")
    print(f"ok  sitemap.xml ({sitemap()} URLs no bloco APRENDER:SITEMAP)")
    print(f"ok  assets/jogos/sinais.json ({catalogo_jogos()} sinais com vídeo)")
