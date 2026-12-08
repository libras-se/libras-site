#!/usr/bin/env python3
"""Estrutura de links internos da LIBRAS.SE (SEO): matérias correlatas, ícones e banners.

Em cada post do blog:
  - o banner do serviço da LIBRAS.SE (banner_fixo) no meio do texto, em todos os posts, e,
    quando o post é longo, um segundo banner mais abaixo escolhido pelo assunto
    (Aprenda Libras, alfabeto, jogos, materiais, cultura surda, Seja TILS);
  - no meio do texto, "Leia também" com 2 matérias: a mais parecida e uma ponte entre épocas
    (post antigo aponta para um post recente do mesmo assunto; post recente aponta para um antigo);
  - no fim, "Continue lendo" com 4 matérias correlatas (texto inteiro em TF-IDF, termos do glossário
    em comum, mesma editoria, posts pilares e equilíbrio de links para nenhum post ficar sem link de entrada),
    a solução comercial relacionada (quando houver) e os ícones de Aprenda e jogue.
    Substitui os blocos antigos "Leia mais no blog" e os cartões Jogo/Vocabulário/Glossário.
Nas páginas comerciais e institucionais: "Conteúdo relacionado no blog".
Nos verbetes do glossário: "Este termo no blog", com os posts que citam o verbete (link de volta).

Tudo fica entre marcadores <!-- LSE:... --> e é regerado a cada execução (idempotente).
Configuração em tools/seo/links.json; editorias e cards vêm de tools/blog/home.json e da home do blog.

Uso:  python3 tools/seo/links.py
"""
import hashlib
import html
import importlib.util
import json
import subprocess
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
_spec = importlib.util.spec_from_file_location("home", ROOT / "tools/blog/home.py")
home = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(home)
L = json.loads((HERE / "links.json").read_text())
TEMAS = home.CFG["temas"]
SINAIS = {s["slug"]: s["palavra"] for s in json.loads((ROOT / "sinal/sinais.json").read_text())["sinais"]}
ANTIGOS = ("pa-actions", "pa-related", "pa-acts-alt", "blog-more", "post-actions")
PARADAS = set("para com como sobre entre mais pela pelo pelas pelos uma umas uns que dos das nos nas aos por sua seu suas seus ele ela eles elas isso esta este essa esse libras".split())


def esc(s):
    return html.escape(s, quote=True)


def palavras(txt):
    t = unicodedata.normalize("NFD", txt.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return {w for w in re.findall(r"[a-z0-9]{4,}", t) if w not in PARADAS}


def h(s):
    return int(hashlib.md5(s.encode()).hexdigest(), 16)


# ------------------------------------------------------------------ dados

RECENTE_DIAS = 75  # "posts novos" para a ponte entre épocas do "Leia também"
TERMO_RE = re.compile(r'href="(?:https://libras\.se)?/glossario/([a-z0-9-]+)/"')


def corpo_texto(t):
    """Texto do artigo (sem blocos gerados, scripts, estilos, header, rodapé e créditos), para o TF-IDF."""
    for nome in ("MAIS", "BANNER", "CSS", "LEIA", "NEWS"):
        t = tira(t, nome)
    t = re.sub(r"<(script|style|nav|footer|noscript)\b[\s\S]*?</\1>", " ", t)
    i = t.find("<main")
    t = t[i:] if i >= 0 else t
    j = t.find('class="pa-refs')
    t = t[:j] if j >= 0 else t
    return html.unescape(re.sub(r"<[^>]+>", " ", t))


PARADAS3 = set("que dos das nos nas aos por uma uns com ele ela seu sua sao nao mas foi tem ser ate sem tao bem era sob ter vai via sim "
               "nem num lhe meu teu pra pro tal quem the and for you".split())


def tokens(txt):
    t = unicodedata.normalize("NFD", txt.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return [w for w in re.findall(r"[a-z0-9]{3,}", t) if w not in PARADAS and w not in PARADAS3 and not w.isdigit()]


def tfidf(posts):
    """Vetor TF-IDF normalizado do texto de cada post (palavras e pares de palavras)."""
    import math
    df = defaultdict(int)
    tf = {}
    for s, p in posts.items():
        ws = p.pop("_tokens")
        c = defaultdict(float)
        for w in ws:
            c[w] += 1
        for a, b in zip(ws, ws[1:]):
            c[a + "_" + b] += 1
        for w in p["palavras"]:  # título e busca do card pesam mais
            c[w] += 3
        for g in p["termos"]:  # termos do glossário citados: o IDF dá pouco peso aos comuns (surdo, TILS) e muito aos raros
            c["g:" + g] += 3
        tf[s] = c
        for w in c:
            df[w] += 1
    n = len(posts)
    for s, c in tf.items():
        v = {w: (1 + math.log(x)) * math.log(n / df[w]) for w, x in c.items() if df[w] >= 2 and df[w] <= n * 0.5}
        norma = math.sqrt(sum(x * x for x in v.values())) or 1
        posts[s]["vet"] = {w: x / norma for w, x in v.items()}


def cos(a, b):
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(w, 0.0) for w, x in a.items())


def carregar():
    arts = home.artigos()
    src = (ROOT / "blog/index.html").read_text()
    cards = {home.slug_do(c): c for c in home.CARD.findall(src)}
    posts = {}
    for s in arts:
        if s not in cards:
            continue
        p = home.dados(s, cards[s], arts[s], home.CFG["classificacao"].get(s, "inclusao"))
        busca = re.search(r'data-search="([^"]*)"', cards[s])
        p["palavras"] = palavras(p["titulo"] + " " + (busca.group(1) if busca else ""))
        t = (ROOT / "blog" / s / "index.html").read_text()
        txt = corpo_texto(t)
        p["_tokens"] = tokens(txt)
        p["termos"] = set(TERMO_RE.findall(tira(tira(tira(t, "MAIS"), "BANNER"), "LEIA")))
        posts[s] = p
    tfidf(posts)
    hoje = max(p["data"] for p in posts.values())
    for p in posts.values():
        p["recente"] = (hoje - p["data"]).days <= RECENTE_DIAS
    return posts


_CACHE = {}


def pontuar(a, b, posts):
    k = (a, b)
    if k in _CACHE:
        return _CACHE[k]
    pa, pb = posts[a], posts[b]
    sc = 14.0 * cos(pa["vet"], pb["vet"])                       # assunto: texto inteiro + termos do glossário (TF-IDF)
    sc += 4.0 * len(pa["palavras"] & pb["palavras"]) / max(1, len(pa["palavras"] | pb["palavras"]))
    if pa["tema"] == pb["tema"]:
        sc += 1.0
    if b in L["pilares"].get(pa["tema"], []):
        sc += 1.5
    if pb["recente"]:
        sc += 0.5
    elif pb["data"].year >= 2025:
        sc += 0.3
    _CACHE[k] = sc
    return sc


def leia_tambem(posts):
    """2 matérias para o meio do texto: a mais parecida + a ponte entre épocas (antigo -> recente e vice-versa)."""
    out = {}
    uso = defaultdict(int)
    for a in sorted(posts, key=h):
        cand = sorted((b for b in posts if b != a), key=lambda b: pontuar(a, b, posts) - 0.25 * uso[b], reverse=True)
        melhor = cand[0]
        outra_epoca = [b for b in cand[1:] if posts[b]["recente"] != posts[a]["recente"]]
        ponte = outra_epoca[0] if outra_epoca and pontuar(a, outra_epoca[0], posts) >= 0.55 * pontuar(a, melhor, posts) else cand[1]
        out[a] = [melhor, ponte]
        uso[melhor] += 1
        uso[ponte] += 1
    return out


def relacionados(posts, n=4, evitar=None, minimo=3):
    """Escolha gulosa com equilíbrio de entrada: cada post recebe ao menos `minimo` links de outros posts
    (somando "Leia também" e "Continue lendo"). `evitar[a]` são os posts já usados no "Leia também" de a."""
    evitar = evitar or {}
    entrada = defaultdict(int)
    for a, bs in evitar.items():
        for b in bs:
            entrada[b] += 1
    rel = {}
    pilares = {s for v in L["pilares"].values() for s in v}
    for a in sorted(posts, key=h):
        cand = sorted((b for b in posts if b != a and b not in evitar.get(a, ())),
                      key=lambda b: pontuar(a, b, posts) - 0.5 * entrada[b], reverse=True)
        esc_ = []
        for b in cand:
            if len(esc_) == n:
                break
            mesma = sum(1 for x in esc_ if posts[x]["tema"] == posts[a]["tema"])
            if posts[b]["tema"] == posts[a]["tema"] and mesma >= n - 1:
                continue
            esc_.append(b)
        rel[a] = esc_
        for b in esc_:
            entrada[b] += 1
    for _ in range(3):
        for q in sorted(posts, key=lambda s: entrada[s]):
            while entrada[q] < minimo:
                melhor = None
                for a in posts:
                    if a == q or q in rel[a] or q in evitar.get(a, ()):
                        continue
                    trocaveis = [r for r in rel[a] if entrada[r] > minimo and r not in pilares]
                    if not trocaveis:
                        continue
                    r = min(trocaveis, key=lambda x: pontuar(a, x, posts))
                    ganho = pontuar(a, q, posts) - pontuar(a, r, posts)
                    if melhor is None or ganho > melhor[0]:
                        melhor = (ganho, a, r)
                if not melhor:
                    break
                _, a, r = melhor
                rel[a][rel[a].index(r)] = q
                entrada[r] -= 1
                entrada[q] += 1
    return rel, entrada


def do_glossario(posts):
    """Para cada verbete, os posts que ele recomenda (data-blog e links no texto), os que citam o termo
    (link de volta) e os mais parecidos, com rodízio para não repetir sempre os mesmos. 6 cards quando há
    posts suficientes ligados ao termo; senão 3."""
    cita = defaultdict(set)
    for s in posts:
        t = (ROOT / "blog" / s / "index.html").read_text()
        for nome in ("MAIS", "BANNER", "CSS", "LEIA", "NEWS"):
            t = tira(t, nome)
        for termo in TERMO_RE.findall(t):
            cita[termo].add(s)
    pilares = {s for v in L["pilares"].values() for s in v}
    uso = defaultdict(int)
    out = {}
    termos = sorted(f.parent.name for f in (ROOT / "glossario").glob("*/index.html"))
    for termo in sorted(termos, key=lambda x: (len(cita[x]), x)):
        src = (ROOT / "glossario" / termo / "index.html").read_text()
        src_sem = tira(src, "DOBLOG")
        tit = re.search(r"<title>([^<]*)</title>", src)
        pal = palavras(html.unescape(tit.group(1)) if tit else termo.replace("-", " "))
        fixos = re.search(r'data-blog="([^"]*)"', src_sem)
        recomenda = {x for x in (fixos.group(1).split(",") if fixos else []) if x in posts}
        recomenda |= {x for x in re.findall(r'href="/blog/([a-z0-9-]+)/"', src_sem) if x in posts}

        def nota(s):
            return (12.0 * (s in recomenda) + 10.0 * (s in cita[termo]) + 2.0 * len(pal & posts[s]["palavras"])
                    + 1.5 * (s in pilares) + 0.4 * (posts[s]["data"].year >= 2025) - 1.0 * uso[s])
        n = 6 if len(recomenda | cita[termo]) >= 4 else 3
        esc_ = sorted(posts, key=lambda s: (nota(s), s), reverse=True)[:n]
        for s in esc_:
            uso[s] += 1
        out[f"/glossario/{termo}/"] = (esc_, len(cita[termo]))
    return out


# ------------------------------------------------------------------ html

CSS = """<!-- LSE:CSS (gerado por tools/seo/links.py) -->
<style id="lse-css">
@font-face{font-family:'LseM';src:url('/assets/fonts/museo-sans-rounded-300.woff2') format('woff2');font-weight:300;font-display:swap}
@font-face{font-family:'LseM';src:url('/assets/fonts/museo-sans-rounded-700.woff2') format('woff2');font-weight:700;font-display:swap}
@font-face{font-family:'LseM';src:url('/assets/fonts/museo-sans-rounded-900.woff2') format('woff2');font-weight:900;font-display:swap}
@font-face{font-family:'LseDat';src:url('/assets/fonts/Libras2020-Regular.woff2') format('woff2');font-display:block}
.lse-ad,.lse-mais{font-family:'LseM',system-ui,sans-serif;-webkit-font-smoothing:antialiased}
.lse-ad{position:relative;display:grid;grid-template-columns:118px minmax(0,1fr) auto;gap:18px;align-items:center;margin:34px 0;padding:16px 20px 16px 16px;border-radius:20px;background:#e8f6f5;border:1px solid rgba(46,184,192,.25);color:#0e3538;text-align:left}
.lse-ad--escuro{background:radial-gradient(ellipse 45% 110% at 88% 50%,rgba(79,209,197,.22),transparent 70%),linear-gradient(135deg,#0e3538,#2a6069);border-color:transparent;color:#fff;box-shadow:0 8px 32px rgba(10,34,37,.16)}
.lse-ad-l{display:block;margin-bottom:6px;font-size:.6875rem;font-weight:700;letter-spacing:.12em;text-transform:uppercase;line-height:1.2;color:#12737a}
.lse-ad--escuro .lse-ad-l{color:#81e6d9}
.lse-ad-v{position:relative;display:flex;align-items:center;justify-content:center;width:118px;aspect-ratio:4/3;border-radius:14px;overflow:hidden;background:#fff;text-decoration:none}
.lse-ad-w{position:absolute;left:50%;bottom:5px;transform:translateX(-50%);background:#0e3538;color:#fff;border-radius:5px;padding:2px 7px;font-size:.625rem;font-weight:900;letter-spacing:.1em;line-height:1.35;text-transform:uppercase;white-space:nowrap;pointer-events:none}
.lse-ad-v video,.lse-ad-v img{width:100%;height:100%;object-fit:cover;object-position:50% 20%;display:block}
.lse-ad-v video{object-position:20% 50%}
.lse-ad--escuro .lse-ad-v{box-shadow:0 0 0 2px rgba(255,255,255,.85)}
.lse-ad-v img.lse-capa{object-fit:contain;padding:6px;background:#f0fafa}
.lse-ad-v .lse-dat{font-family:'LseDat',monospace;font-size:1.875rem;line-height:1;color:#0e3538;letter-spacing:1px}
.lse-ad-t b{display:block;font-size:1.1875rem;font-weight:900;letter-spacing:-.02em;line-height:1.15}
.lse-ad-t p{margin:6px 0 0!important;font-size:.875rem!important;font-weight:300;line-height:1.5!important;opacity:.82;color:inherit!important}
.lse-ad-b{display:flex;flex-direction:column;gap:6px;align-items:stretch}
.lse-btn,.lse-btn2{display:inline-flex;align-items:center;justify-content:center;white-space:nowrap;font-size:.8125rem;font-weight:700;border-radius:999px;padding:10px 18px;text-decoration:none!important;transition:transform .2s}
.lse-btn{background:#0e3538;color:#fff!important}
.lse-ad--escuro .lse-btn{background:#81e6d9;color:#0e3538!important}
.lse-btn2{border:1.5px solid rgba(255,255,255,.35);color:#fff!important}
.lse-btn:hover,.lse-btn2:hover{transform:translateY(-2px)}
.lse-mais{background:#f0fafa;border-top:1px solid rgba(10,34,37,.08);padding:48px 0 54px;color:#12393d}
.lse-w{max-width:1140px;margin:0 auto;padding:0 40px}
.lse-hd{display:flex;align-items:flex-end;justify-content:space-between;gap:14px;flex-wrap:wrap;margin-bottom:18px}
.lse-hd h2{font-family:'LseM',system-ui,sans-serif!important;font-size:1.5rem!important;font-weight:900!important;letter-spacing:-.03em;color:#0e3538!important;margin:0!important;display:flex;align-items:center;gap:10px;line-height:1.1}
.lse-hd h2::before{content:'';width:6px;height:22px;border-radius:3px;background:linear-gradient(130deg,#1aa8b0,#81e6d9)}
.lse-hd a{font-size:.8125rem;font-weight:700;color:#12737a;text-decoration:none}
.lse-hd2{margin-top:34px}
.lse-rel{display:grid;grid-template-columns:repeat(4,1fr);gap:18px}
.lse-rel3{grid-template-columns:repeat(3,1fr)}
.lse-c{display:flex;flex-direction:column;gap:7px;background:#fff;border:1px solid rgba(10,34,37,.08);border-radius:18px;padding:10px 10px 14px;text-decoration:none;color:#0e3538;box-shadow:0 2px 16px rgba(10,34,37,.05);transition:transform .25s,box-shadow .25s}
.lse-c:hover{transform:translateY(-3px);box-shadow:0 8px 30px rgba(10,34,37,.1)}
.lse-ci{display:block;aspect-ratio:16/9;border-radius:12px;overflow:hidden;background:#dff2f0}
.lse-ci img{width:100%;height:100%;object-fit:cover;display:block}
.lse-ck{display:flex;align-items:center;gap:6px;font-size:.75rem;font-weight:900;letter-spacing:.06em;text-transform:uppercase;padding:0 4px;color:#3d6063}
.lse-ck::before{content:'';flex:none;width:8px;height:8px;border-radius:50%;background:var(--c,#2eb8c0)}
.lse-c b{font-size:.9375rem;font-weight:900;line-height:1.28;letter-spacing:-.01em;padding:0 4px}
.lse-sol{margin-top:22px;display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px;background:#fff;border:1px solid rgba(46,184,192,.25);border-left:4px solid #2eb8c0;border-radius:14px;padding:14px 18px;font-size:.875rem}
.lse-sol strong{color:#0e3538;font-weight:900}
.lse-sol a{color:#12737a;font-weight:700;text-decoration:none}
.lse-sol a:hover{text-decoration:underline}
.lse-ic{display:grid;grid-template-columns:repeat(6,1fr);gap:12px}
.lse-i{display:flex;flex-direction:column;gap:5px;background:#fff;border:1px solid rgba(10,34,37,.08);border-radius:16px;padding:14px 12px;text-decoration:none;color:#0e3538;transition:transform .25s,box-shadow .25s}
.lse-i:hover{transform:translateY(-3px);box-shadow:0 8px 30px rgba(10,34,37,.1)}
.lse-i:first-child{background:linear-gradient(135deg,#0e3538,#2a6069);color:#fff;border-color:transparent}
.lse-ii{width:36px;height:36px;border-radius:11px;background:rgba(79,209,197,.15);color:#14767c;display:flex;align-items:center;justify-content:center}
.lse-i:first-child .lse-ii{color:#4fd1c5}
.lse-ii svg{width:19px;height:19px}
.lse-ii .lse-dat{font-family:'LseDat',monospace;font-size:1.375rem;line-height:1}
.lse-i b{font-size:.875rem;font-weight:900;line-height:1.2}
.lse-i small{font-size:.75rem;color:#3d6063}
.lse-i:first-child small{color:rgba(255,255,255,.85)}
.lse-sobre{margin:26px 0 0!important;font-size:.8125rem!important;color:#3d6063!important;text-align:center}
.lse-sobre a{color:#12737a;font-weight:700;text-decoration:none}
.lse-chips{margin-top:18px;display:flex;flex-wrap:wrap;gap:8px;align-items:center;font-size:.8125rem;color:#3d6063}
.lse-chips a{background:#fff;border:1px solid rgba(46,184,192,.3);border-radius:999px;padding:7px 13px;color:#0e3538;font-weight:700;text-decoration:none}
.lse-chips a:hover{border-color:#2eb8c0}
.lse-ad a:focus-visible,.lse-mais a:focus-visible,.lse-leia a:focus-visible{outline:3px solid #4fd1c5;outline-offset:2px}
.lse-leia{font-family:'LseM',system-ui,sans-serif;-webkit-font-smoothing:antialiased;margin:30px 0;padding:14px 16px 16px;background:#fff;border:1px solid rgba(10,34,37,.08);border-left:4px solid #2eb8c0;border-radius:16px;color:#0e3538;text-align:left}
.lse-leia-l{display:block;margin:0 0 10px;font-size:.6875rem;font-weight:900;letter-spacing:.14em;text-transform:uppercase;color:#12737a}
.lse-leia-g{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.lse-leia-i{display:grid;grid-template-columns:96px minmax(0,1fr);gap:12px;align-items:center;text-decoration:none!important;color:#0e3538!important;border-radius:12px;padding:4px;transition:background .2s}
.lse-leia-i:hover{background:#f0fafa}
.lse-leia-i:hover b{text-decoration:underline;text-decoration-color:rgba(46,184,192,.5);text-underline-offset:3px}
.lse-leia-img{display:block;aspect-ratio:16/9;border-radius:10px;overflow:hidden;background:#dff2f0}
.lse-leia-img img{width:100%;height:100%;object-fit:cover;display:block;margin:0!important;border-radius:0!important;box-shadow:none!important}
.lse-leia-i small{display:flex;align-items:center;gap:6px;font-size:.6875rem;font-weight:900;letter-spacing:.06em;text-transform:uppercase;color:#3d6063;margin-bottom:3px}
.lse-leia-i small::before{content:'';flex:none;width:7px;height:7px;border-radius:50%;background:var(--c,#2eb8c0)}
.lse-leia-i b{display:block;font-size:.9375rem;font-weight:900;line-height:1.3;letter-spacing:-.01em}
@media(max-width:640px){.lse-leia-g{grid-template-columns:1fr}.lse-leia-i{grid-template-columns:84px minmax(0,1fr)}}
/* grifo animado (marca-texto): /assets/js/grifo.js adiciona .on quando o trecho entra na tela */
mark.grifo{color:inherit;background:linear-gradient(90deg,rgba(72,191,178,.3) 50%,transparent 50%) 100% 0/200% 100% no-repeat;padding:1px 0;border-radius:0;transition:background-position var(--grifo-d,.9s) cubic-bezier(.5,.1,.35,1)}
mark.grifo.on{background-position:0 0}
@media(prefers-reduced-motion:reduce){mark.grifo{transition:none}}
@media print{mark.grifo{background-position:0 0}}
@media(max-width:960px){.lse-rel{grid-template-columns:repeat(2,1fr)}.lse-ic{grid-template-columns:repeat(3,1fr)}}
@media(max-width:640px){
  .lse-w{padding:0 18px}
  .lse-ad{grid-template-columns:84px minmax(0,1fr);gap:12px;padding:14px}
  .lse-ad-v{width:84px}
  .lse-ad-v .lse-dat{font-size:1.3125rem}
  .lse-ad-w{font-size:.625rem;padding:1px 5px;bottom:4px}
  .lse-ad-b{grid-column:1/-1;flex-direction:row;flex-wrap:wrap}
  .lse-rel,.lse-rel3{grid-template-columns:1fr}
  .lse-c{display:grid;grid-template-columns:minmax(0,1fr) 104px;grid-template-rows:auto 1fr;column-gap:12px;padding:10px}
  .lse-ci{grid-column:2;grid-row:1/3;aspect-ratio:1}
  .lse-ck{grid-column:1;grid-row:1}
  .lse-c b{grid-column:1;grid-row:2}
  .lse-ic{grid-template-columns:repeat(2,1fr)}
}
/* nota de contexto no topo e bloco "Créditos e referências" no fim dos posts (os dois templates) */
.pa-update{margin:0 0 28px;padding:18px 20px;background:#f6fcfb;border:1px solid rgba(79,209,197,.25);border-left:4px solid #4fd1c5;border-radius:16px}
.pa-update p{margin:0!important;font-size:.98rem!important;line-height:1.65!important;color:#154245!important}
.pa-update strong{color:#0e3538}
.pa-update a{color:#12737a;font-weight:700}
.pa-refs{margin:44px 0 0;padding:26px 28px;background:#f6fcfb;border:1px solid rgba(79,209,197,.25);border-radius:20px}
.pa-refs h2{font-size:1.1rem!important;font-weight:800!important;color:#0e3538!important;letter-spacing:-.01em;line-height:1.3!important;margin:0 0 10px!important;padding:0!important;border:0!important}
.pa-refs h2::before,.pa-refs h2::after{content:none!important;display:none!important}
.pa-refs__by{font-size:.88rem!important;color:#3d6063!important;line-height:1.6!important;margin:0 0 12px!important}
.pa-refs ol,.pa-refs ul{padding-left:20px;margin:0;display:flex;flex-direction:column;gap:8px}
.pa-refs li{font-size:.86rem;color:#3d6063;line-height:1.6;margin:0}
.pa-refs li strong{font-weight:700;color:#154245}
.pa-refs a{color:#12737a;font-weight:700;text-decoration:underline;text-underline-offset:3px;text-decoration-thickness:1px;overflow-wrap:anywhere}
@media(max-width:640px){.pa-refs{padding:22px 20px}}
/* cartão de link para publicação de rede social (no lugar do embed, que carrega scripts de terceiros) */
.pa-link-card{margin:18px 0 22px!important}
.pa-link-card a{display:flex;align-items:center;gap:12px;padding:14px 18px;border:1px solid rgba(79,209,197,.35);border-radius:14px;background:#f6fcfb;color:#0e3538!important;font-weight:700;text-decoration:none!important;transition:border-color .2s,background .2s}
.pa-link-card a:hover{border-color:#1a9ca4;background:#ecf8f6}
.pa-link-card a:focus-visible{outline:3px solid #4fd1c5;outline-offset:2px}
.pa-link-card span{font-size:.6875rem;letter-spacing:.12em;text-transform:uppercase;color:#12737a;border-right:1px solid rgba(79,209,197,.35);padding-right:12px}
.pa-link-card a::after{content:"↗";margin-left:auto;color:#12737a}
/* links dentro de listas do template editorial (.body-list não tinha estilo de link) */
.body-list a{color:#12737a;font-weight:600;text-decoration:underline;text-underline-offset:3px;text-decoration-thickness:1px}
</style>
<!-- /LSE:CSS -->"""

JS = """<script>(function(){var vs=document.querySelectorAll('.lse-ad video[data-src],video.lse-loop[data-src]');if(!vs.length||!('IntersectionObserver' in window)||matchMedia('(prefers-reduced-motion: reduce)').matches)return;var o=new IntersectionObserver(function(es){es.forEach(function(e){var v=e.target;if(e.isIntersecting){if(!v.src)v.src=v.dataset.src;var p=v.play();if(p&&p.catch)p.catch(function(){})}else v.pause()})},{threshold:.3});vs.forEach(function(v){o.observe(v)})})();
(function(){function ga(n,p){if(typeof gtag==='function')gtag('event',n,p)}function promo(a){var d=a.dataset,i={promotion_id:d.promo,promotion_name:d.nome,creative_name:d.criativo,creative_slot:d.slot};return{promotion_id:i.promotion_id,promotion_name:i.promotion_name,creative_name:i.creative_name,creative_slot:i.creative_slot,post_slug:d.post,items:[i]}}var as=document.querySelectorAll('.lse-ad[data-promo]');if('IntersectionObserver' in window){var o=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){o.unobserve(e.target);ga('view_promotion',promo(e.target))}})},{threshold:.5});as.forEach(function(a){o.observe(a)})}as.forEach(function(a){a.addEventListener('click',function(ev){var l=ev.target.closest('a');if(!l)return;var p=promo(a);p.link_url=l.href;ga('select_promotion',p)})});var post=(location.pathname.match(/^\\/blog\\/([^\\/]+)\\//)||[])[1]||'';document.querySelectorAll('.lse-rel a.lse-c').forEach(function(c,i){c.addEventListener('click',function(){ga('select_content',{content_type:'continue_lendo',content_id:c.getAttribute('href'),post_slug:post,index:i+1})})});document.querySelectorAll('.lse-leia a.lse-leia-i').forEach(function(c,i){c.addEventListener('click',function(){ga('select_content',{content_type:'leia_tambem',content_id:c.getAttribute('href'),post_slug:post,index:i+1})})})})();</script>"""

ICONES = [
    ("/aprender-libras/", "Aprenda Libras", "Comece por aqui", '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M22 10 12 5 2 10l10 5 10-5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/></svg>'),
    ("/sinal/", "Sinais em vídeo", "Vocabulário", '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="2" y="5" width="15" height="14" rx="2"/><path d="m17 10 5-3v10l-5-3"/></svg>'),
    ("/aprender-libras/alfabeto-em-libras/", "Alfabeto", "Seu nome em Libras", '<span class="lse-dat" aria-hidden="true">A</span>'),
    ("/jogos/", "Jogos", "Sinal do dia e quiz", '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="2" y="6" width="20" height="12" rx="4"/><path d="M6 12h4M8 10v4M15 11h.01M18 13h.01"/></svg>'),
    ("/materiais/", "Materiais", "PDFs grátis", '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M12 18v-6M9 15l3 3 3-3"/></svg>'),
    ("/glossario/", "Glossário", "Termos da área", '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V3H6.5A2.5 2.5 0 0 0 4 5.5z"/><path d="M4 19.5A2.5 2.5 0 0 0 6.5 22H20v-5"/></svg>'),
]


MINI = ROOT / "assets/videos/sinais/mini"


def mini(val):
    """Versão 360x270 (o quadro do banner tem 118 px) do vídeo do sinal, com o mesmo recorte que o CSS
    mostrava (4:3, foco em 20% da largura). Gerada uma vez; o original segue servindo /sinal/ e os jogos."""
    src, mp4, webp = ROOT / f"assets/videos/sinais/{val}.mp4", MINI / f"{val}.mp4", MINI / f"{val}.webp"
    if not src.exists():
        return False
    MINI.mkdir(parents=True, exist_ok=True)
    corte = "crop=ih*4/3:ih:(iw-ih*4/3)*0.2:0,scale=360:270:flags=lanczos"
    if not mp4.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", corte, "-c:v", "libx264", "-crf", "27", "-preset", "slow",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", str(mp4)], check=True)
    if not webp.exists():
        from PIL import Image
        with Image.open(src.with_suffix(".webp")) as im:
            w = round(im.height * 4 / 3)
            x = round((im.width - w) * 0.2)
            im.convert("RGB").crop((x, 0, x + w, im.height)).resize((360, 270), Image.LANCZOS).save(webp, "WEBP", quality=80, method=6)
    return True


def visual(v):
    tipo, val = v.split(":", 1)
    if tipo == "video":
        base = "/assets/videos/sinais/mini" if mini(val) else "/assets/videos/sinais"
        return (f'<video muted loop playsinline preload="none" aria-hidden="true" width="360" height="270" poster="{base}/{val}.webp" '
                f'data-src="{base}/{val}.mp4"></video><span class="lse-ad-w">{esc(SINAIS.get(val, val))}</span>')
    if tipo == "capa":
        from PIL import Image
        with Image.open(ROOT / f"assets/materiais/capas/{val}.webp") as im:
            w, h = im.size
        return (f'<img class="lse-capa" src="/assets/materiais/capas/{val}.webp" alt="" width="{w}" height="{h}" '
                f'loading="lazy" decoding="async">')
    return f'<span class="lse-dat" aria-hidden="true">{esc(val)}</span>'


def utm(href, bid, slug):
    """Links para a plataforma (huet.libras.se) levam a origem, para o GA4 juntar a visita à conversão."""
    if not href.startswith("https://huet.libras.se") or not slug:
        return href
    return href + ("&" if "?" in href else "?") + f"utm_source=blog&amp;utm_medium=banner&amp;utm_campaign={bid}&amp;utm_content={slug}"


def banner(bid, slug=None, slot=None):
    b = L["banners"][bid]
    href, href2 = utm(b["href"], bid, slug), utm(b.get("href2", ""), bid, slug)
    extra = (f'<a class="lse-btn2" href="{href2}">{esc(b["cta2"])}</a>' if b.get("cta2") else "")
    medida = (f' data-promo="{bid}" data-nome="{esc(b["titulo"])}" data-criativo="{esc(b["visual"].split(":", 1)[1])}"'
              f' data-slot="{slot}" data-post="{slug}"') if slug else ""
    return (f'<!-- LSE:BANNER (gerado por tools/seo/links.py) -->\n<aside class="lse-ad{" lse-ad--escuro" if b.get("escuro") else ""}" '
            f'aria-label="{esc(b["rotulo"])}"{medida}>'
            f'<a class="lse-ad-v" href="{href}" tabindex="-1" aria-hidden="true">{visual(b["visual"])}</a>'
            f'<div class="lse-ad-t"><span class="lse-ad-l">{esc(b["rotulo"])}</span><b>{esc(b["titulo"])}</b><p>{esc(b["texto"])}</p></div>'
            f'<div class="lse-ad-b"><a class="lse-btn" href="{href}">{esc(b["cta"])}</a>{extra}</div></aside>\n<!-- /LSE:BANNER -->')


def card(p):
    t = TEMAS[p["tema"]]
    return (f'<a class="lse-c" href="/blog/{p["slug"]}/"><span class="lse-ci">{home.img(p, (480,), "(max-width:640px) 104px, 260px", alt="")}</span>'
            f'<span class="lse-ck" style="--c:{t["cor"]}">{esc(t["curto"])}</span><b>{esc(p["titulo"])}</b></a>')


def leia(slugs, posts):
    itens = []
    for x in slugs:
        p, t = posts[x], TEMAS[posts[x]["tema"]]
        itens.append(f'<a class="lse-leia-i" href="/blog/{p["slug"]}/"><span class="lse-leia-img">{home.img(p, (480,), "96px", alt="")}</span>'
                     f'<span><small style="--c:{t["cor"]}">{esc(t["curto"])}</small><b>{esc(p["titulo"])}</b></span></a>')
    return (f'<!-- LSE:LEIA (gerado por tools/seo/links.py) -->\n<aside class="lse-leia" aria-label="Leia também">'
            f'<span class="lse-leia-l">Leia também</span><div class="lse-leia-g">{"".join(itens)}</div></aside>\n<!-- /LSE:LEIA -->')


def icones():
    return "".join(f'<a class="lse-i" href="{u}"><span class="lse-ii">{svg}</span><b>{esc(n)}</b><small>{esc(s)}</small></a>' for u, n, s, svg in ICONES)


def solucao(slug):
    for g in L["solucoes"].values():
        if slug in g["posts"]:
            links = " · ".join(f'<a href="{u}">{esc(n)}</a>' for n, u in g["links"])
            return f'<div class="lse-sol"><strong>{esc(g["titulo"])}:</strong> {links}</div>'
    return ""


def modulo_post(slug, rel, posts, grifo=False):
    js_grifo = '<script src="/assets/js/grifo.js" defer></script>\n' if grifo else ""
    return f"""<!-- LSE:MAIS (gerado por tools/seo/links.py) -->
<section class="lse-mais" aria-labelledby="lse-mais-t">
  <div class="lse-w">
    <div class="lse-hd"><h2 id="lse-mais-t">Continue lendo</h2><a href="/blog/">Mais notícias no blog →</a></div>
    <div class="lse-rel">{"".join(card(posts[s]) for s in rel)}</div>
    {solucao(slug)}
    <div class="lse-hd lse-hd2"><h2 id="lse-ap-t">Aprenda e jogue com a LIBRAS.SE</h2><a href="/aprender-libras/">Aprenda Libras →</a></div>
    <nav class="lse-ic" aria-labelledby="lse-ap-t">{icones()}</nav>
    <p class="lse-sobre">A LIBRAS.SE traduz vídeos para Libras com intérpretes de verdade. <a href="/proposito/">Conheça o nosso propósito</a></p>
  </div>
</section>
{js_grifo}{JS}
<!-- /LSE:MAIS -->"""


CHIPS_COMERCIAL = (("/assets/materiais/checklist-video-acessivel-em-libras.pdf", "Checklist de vídeo acessível (PDF)"),
                   ("/assets/materiais/guia-como-se-comunicar-com-pessoas-surdas.pdf", "Guia de comunicação com surdos (PDF)"),
                   ("/aprender-libras/", "Aprenda Libras"), ("/cultura-surda/", "Cultura surda"))
CHIPS_GLOSSARIO = (("/aprender-libras/", "Aprenda Libras"), ("/sinal/", "Sinais em vídeo"),
                   ("/aprender-libras/alfabeto-em-libras/", "Alfabeto em Libras"), ("/jogos/", "Jogos"),
                   ("/materiais/", "Materiais grátis"))


def modulo_pagina(slugs, posts, titulo="Conteúdo relacionado no blog", chips=CHIPS_COMERCIAL, rotulo="Grátis da LIBRAS.SE:"):
    links = "\n      ".join(f'<a href="{u}">{esc(n)}</a>' for u, n in chips)
    return f"""<!-- LSE:DOBLOG (gerado por tools/seo/links.py) -->
<section class="lse-mais" aria-labelledby="lse-db-t">
  <div class="lse-w">
    <div class="lse-hd"><h2 id="lse-db-t">{esc(titulo)}</h2><a href="/blog/">Ver o blog →</a></div>
    <div class="lse-rel lse-rel3">{"".join(card(posts[s]) for s in slugs if s in posts)}</div>
    <div class="lse-chips">{esc(rotulo)}
      {links}
    </div>
  </div>
</section>
<!-- /LSE:DOBLOG -->"""


def modulo_icones():
    return f"""<!-- LSE:APRENDA (gerado por tools/seo/links.py) -->
<section class="lse-mais" aria-labelledby="lse-ap-t">
  <div class="lse-w">
    <div class="lse-hd"><h2 id="lse-ap-t">Aprenda e jogue com a LIBRAS.SE</h2><a href="/aprender-libras/">Aprenda Libras →</a></div>
    <nav class="lse-ic" aria-labelledby="lse-ap-t">{icones()}</nav>
    <p class="lse-sobre">A LIBRAS.SE traduz vídeos para Libras com intérpretes de verdade. <a href="/proposito/">Conheça o nosso propósito</a></p>
  </div>
</section>
<!-- /LSE:APRENDA -->"""


# ------------------------------------------------------------------ edição dos arquivos

def antes_do_rodape(t, bloco, f):
    """Insere o bloco logo antes do rodapé canônico (<footer id="foot">)."""
    alvo = t.find('<footer id="foot"')
    if alvo < 0:
        raise SystemExit(f'{f}: sem <footer id="foot">; não sei onde pôr o bloco gerado')
    return t[:alvo] + "\n" + bloco + "\n" + t[alvo:]


def tira(t, nome):
    """Remove o bloco gerado junto com as quebras de linha que a inserção acrescentou."""
    t = re.sub(rf"\n<!-- LSE:{nome} [^>]*-->[\s\S]*?<!-- /LSE:{nome} -->\n", "", t)
    return re.sub(rf"<!-- LSE:{nome} [^>]*-->[\s\S]*?<!-- /LSE:{nome} -->\n?", "", t)


def remove_por_classe(t, classe):
    """Remove o elemento (com filhos) cuja classe contém o token dado, contando a profundidade da tag."""
    while True:
        m = re.search(rf'<([a-z]+)\b[^>]*\bclass="(?:[^"]*\s)?{re.escape(classe)}(?:\s[^"]*)?"[^>]*>', t)
        if not m:
            return t
        tag, pos, prof = m.group(1), m.end(), 1
        for mm in re.finditer(rf"<(/?){tag}\b[^>]*>", t[pos:]):
            prof += -1 if mm.group(1) else 1
            if prof == 0:
                fim = pos + mm.end()
                ini = t.rfind("\n", 0, m.start()) + 1
                t = t[:ini] + t[fim:].lstrip(" ")
                break
        else:
            return t


def filhos(t, ini):
    """Posições (início, fim, tag, classe) dos filhos diretos do elemento que abre em t[ini]."""
    abre = re.match(r"<([a-z]+)\b[^>]*>", t[ini:])
    pos, prof, atual, out = ini + abre.end(), 0, None, []
    VOID = {"br", "img", "source", "input", "meta", "link", "hr", "path", "circle", "line", "rect", "polyline", "polygon", "ellipse", "use"}
    for mm in re.finditer(r"<(/?)([a-z0-9]+)\b[^>]*?(/?)>", t[pos:]):
        nome, fecha = mm.group(2), mm.group(1) == "/"
        if nome in VOID or mm.group(3) == "/":
            continue
        a = pos + mm.start()
        if not fecha:
            if prof == 0:
                cls = re.search(r'class="([^"]*)"', mm.group(0))
                atual = [a, None, nome, cls.group(1) if cls else ""]
            prof += 1
        else:
            if prof == 0:
                return out
            prof -= 1
            if prof == 0 and atual:
                atual[1] = pos + mm.end()
                out.append(tuple(atual))
                atual = None
    return out


def pontos_banner(t):
    """Fronteiras entre blocos do corpo do artigo: [(índice do bloco, posição)] e o total de blocos."""
    m = re.search(r'<div class="pa-body">', t) or re.search(r'<main\b[^>]*class="article-wrapper[^"]*"[^>]*>', t)
    if not m:
        return [], 0
    ks = [k for k in filhos(t, m.start()) if not re.search(r"tags|cta|acts|actions|faq|references|post-", k[3])]
    cand = []
    for i in range(1, len(ks)):
        ant, prox = ks[i - 1], ks[i]
        if ant[2] in ("p", "div", "figure", "ul", "blockquote") and (prox[2] in ("h2", "p") or prox[3].strip() == "reveal"):
            if prox[2] == "p" and ant[2] != "p":
                continue
            cand.append((i, ant[1]))
    return cand, len(ks)


def banner_fixo(slug, posts):
    """O banner do serviço no meio do texto: banner_fixo_por_post > banner_fixo_por_editoria > banner_fixo."""
    return (L.get("banner_fixo_por_post", {}).get(slug)
            or L.get("banner_fixo_por_editoria", {}).get(posts[slug]["tema"])
            or L["banner_fixo"])


def segundo_banner(slug, posts):
    """Banner do assunto (banner_por_post ou rodízio da editoria) que não repete o banner fixo nem o vídeo dele."""
    fixo = banner_fixo(slug, posts)
    op = L["banner_por_editoria"][posts[slug]["tema"]]
    ordem = [L["banner_por_post"].get(slug)] + [op[(h(slug) + i) % len(op)] for i in range(len(op))]
    return next((b for b in ordem if b and b != fixo and L["banners"][b]["visual"] != L["banners"][fixo]["visual"]), None)


def injeta_css(t):
    t = tira(t, "CSS")
    return t.replace("</head>", "\n" + CSS + "\n</head>", 1)


def fim_do_texto(t):
    """Posição logo depois do último bloco de texto do corpo (antes de tags, créditos, FAQ e CTA)."""
    m = re.search(r'<div class="pa-body">', t) or re.search(r'<main\b[^>]*class="article-wrapper[^"]*"[^>]*>', t)
    if not m:
        return None
    ks = [k for k in filhos(t, m.start()) if k[2] in ("p", "ul", "ol", "div", "figure", "blockquote")
          and not re.search(r"tags|cta|acts|actions|faq|references|refs|update|post-|lse-", k[3])]
    return ks[-1][1] if ks else None


def processa_post(slug, rel, leia_slugs, posts):
    f = ROOT / "blog" / slug / "index.html"
    t = f.read_text()
    original = t
    t = tira(tira(tira(t, "BANNER"), "MAIS"), "LEIA")
    for c in ANTIGOS:
        t = remove_por_classe(t, c)
    cand, n = pontos_banner(t)
    usados = []
    idx = []
    if cand:
        i1, p1 = min(cand, key=lambda c: abs(c[0] - max(2, round(n * 0.4))))
        usados.append((p1, banner_fixo(slug, posts)))
        idx.append(i1)
        seg = segundo_banner(slug, posts)
        longe = [c for c in cand if c[0] - i1 >= L["distancia_minima"]]
        if seg and longe:
            i2, p2 = min(longe, key=lambda c: abs(c[0] - round(n * 0.78)))
            usados.append((p2, seg))
            idx.append(i2)
    slots = dict(zip((p for p, _ in sorted(usados)), ("meio", "fim")))
    # "Leia também": perto de 62% do texto, a pelo menos 2 blocos de qualquer banner; senão, no fim do texto
    livres = [c for c in cand if all(abs(c[0] - i) >= 2 for i in idx) and c[0] >= 2]
    pos_leia = min(livres, key=lambda c: abs(c[0] - round(n * 0.62)))[1] if livres else fim_do_texto(t)
    insercoes = [(p, banner(bid, slug, slots[p])) for p, bid in usados]
    if pos_leia is not None and leia_slugs:
        insercoes.append((pos_leia, leia(leia_slugs, posts)))
    for p, bloco in sorted(insercoes, key=lambda x: x[0], reverse=True):
        t = t[:p] + "\n" + bloco + "\n" + t[p:]
    t = antes_do_rodape(t, modulo_post(slug, rel, posts, grifo='<mark class="grifo"' in t), f)
    t = injeta_css(t)
    if t != original:
        f.write_text(t)
    return [b for _, b in sorted(usados)], pos_leia is not None


def processa_pagina(url, slugs, posts, **kw):
    f = ROOT / url.strip("/") / "index.html"
    t = f.read_text()
    original = t
    t = tira(t, "DOBLOG")
    t = antes_do_rodape(t, modulo_pagina(slugs, posts, **kw), f)
    t = injeta_css(t)
    if t != original:
        f.write_text(t)


def processa_icones(url):
    f = ROOT / url.strip("/") / "index.html"
    t = f.read_text()
    original = t
    t = tira(t, "APRENDA")
    t = antes_do_rodape(t, modulo_icones(), f)
    t = injeta_css(t)
    if t != original:
        f.write_text(t)


def main():
    posts = carregar()
    leias = leia_tambem(posts)
    rel, entrada = relacionados(posts, evitar=leias)
    banners = defaultdict(int)
    sem_banner, so_fixo, sem_leia = [], 0, []
    for s in sorted(posts):
        bs, tem_leia = processa_post(s, rel[s], leias[s], posts)
        for b in bs:
            banners[b] += 1
        if not bs:
            sem_banner.append(s)
        if not tem_leia:
            sem_leia.append(s)
        so_fixo += len(bs) == 1
    for url, slugs in L["do_blog"].items():
        processa_pagina(url, slugs, posts)
    for url in L.get("so_icones", []):
        processa_icones(url)
    glos = do_glossario(posts)
    for url, (slugs, _) in glos.items():
        processa_pagina(url, slugs, posts, titulo="Este termo no blog", chips=CHIPS_GLOSSARIO, rotulo="Aprenda mais:")
    pontes = sum(1 for a, (_, b) in leias.items() if posts[a]["recente"] != posts[b]["recente"])
    print(f"ok  {len(posts)} posts com 'Leia também', 'Continue lendo' e ícones; {len(L['do_blog'])} páginas com 'Conteúdo relacionado no blog'")
    print(f"    'Leia também' com ponte entre post antigo e recente: {pontes}; sem lugar para o bloco: {sem_leia}")
    sem_cit = sorted(u for u, (_, c) in glos.items() if c == 0)
    print(f"    {len(glos)} verbetes do glossário com 'Este termo no blog'; sem post que cite o termo: {sem_cit}")
    print(f"    banners no texto: {dict(banners)}; só o banner fixo (post curto): {so_fixo}; sem lugar para banner: {sem_banner}")
    print(f"    links de entrada por post (posts relacionados): mínimo {min(entrada.values())}, máximo {max(entrada.values())}")
    home.novidades.main()  # faixa de inscrição por e-mail nos posts novos (tools/seo/novidades.py)
    home.novidades.a11y.main()  # barra de acessibilidade + VLibras em todas as páginas (tools/seo/acessibilidade.py)


if __name__ == "__main__":
    main()
