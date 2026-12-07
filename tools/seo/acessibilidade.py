#!/usr/bin/env python3
"""Acessibilidade em todas as páginas do site LIBRAS.SE.

Coloca em cada página de verdade (com </head> e sem meta refresh):
  - <!-- LSE:A11Y --> no <head>: um trecho inline que aplica as escolhas salvas (alto contraste, texto
    maior etc.) antes da página aparecer, o /assets/css/a11y.css e o /assets/js/a11y.js (barra de
    acessibilidade, VLibras e descrição dos símbolos);
  - no rodapé canônico, o link "Acessibilidade" (declaração em /acessibilidade/) na coluna Empresa.

Os geradores passam pelo novidades.aplica(), que chama aplica() daqui no fim, e o links.py roda main(),
então páginas novas ganham o bloco sem passo extra. Idempotente.

Uso:  python3 tools/seo/acessibilidade.py            # aplica em todas as páginas
      python3 tools/seo/acessibilidade.py --remover  # tira o bloco e o link
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent

# Pastas que não são o site publicado (ferramentas, CRM, e-mails, materiais internos).
FORA = {"tools", "crm", "emails", "CLIENTES", "cogna 2026", "og", "node_modules", "scripts", ".worktrees",
        ".git", "assets", "blank", "assinatura"}

VERSAO = "2"
CABECA = (
    f'<!-- LSE:A11Y v{VERSAO} (tools/seo/acessibilidade.py) -->\n'
    "<script>try{var a=JSON.parse(localStorage.getItem('lse-a11y')||'{}')||{},c=document.documentElement.classList;"
    "['hc','links','esp','stop','desc'].forEach(function(k){a[k]&&c.add('a11y-'+k)});a.fs&&c.add('a11y-fs'+a.fs)}catch(e){}</script>\n"
    f'<link rel="stylesheet" href="/assets/css/a11y.css?v={VERSAO}">\n'
    f'<script src="/assets/js/a11y.js?v={VERSAO}" defer></script>\n'
    "<!-- /LSE:A11Y -->"
)

# Botão flutuante do WhatsApp dentro de um <aside> com nome (todo conteúdo dentro de uma área marcada).
WPP = re.compile(r'(?<!<aside class="wppf-area" aria-label="Atendimento pelo WhatsApp">\n)(<a [^>]*class="wppf"[^>]*>[\s\S]*?</a>)')
WPP_ABRE = '<aside class="wppf-area" aria-label="Atendimento pelo WhatsApp">\n'

POLITICA = '<li><a href="https://libras.se/politica/">Nossa Política</a></li>'
LINK = '<li><a href="/acessibilidade/">Acessibilidade</a></li>'


def remove(t):
    t = re.sub(r"\n<!-- LSE:A11Y [^>]*-->[\s\S]*?<!-- /LSE:A11Y -->\n", "\n", t)
    t = re.sub(r"<!-- LSE:A11Y [^>]*-->[\s\S]*?<!-- /LSE:A11Y -->\n?", "", t)
    t = re.sub(re.escape(WPP_ABRE) + r'(<a [^>]*class="wppf"[^>]*>[\s\S]*?</a>)\n</aside>', r"\1", t)
    return t.replace(POLITICA + "\n          " + LINK, POLITICA).replace(POLITICA + LINK, POLITICA)


def recebe(t):
    return "</head>" in t and 'http-equiv="refresh"' not in t


def aplica(t):
    """Devolve o HTML com o bloco no <head> e o link no rodapé (se houver o rodapé canônico)."""
    t = remove(t)
    if not recebe(t):
        return t
    # Logo depois do <meta viewport> (ou do <meta charset>): o trecho inline roda antes do CSS da página.
    m = re.search(r'<meta name="viewport"[^>]*>\n?', t) or re.search(r"<meta charset[^>]*>\n?", t, re.I)
    pos = m.end() if m else t.find("</head>")
    if m and not t[pos - 1:pos] == "\n":
        bloco = "\n" + CABECA + "\n"
    else:
        bloco = CABECA + "\n"
    t = t[:pos] + bloco + t[pos:]
    t = WPP.sub(lambda m: WPP_ABRE + m.group(1) + "\n</aside>", t, count=1)
    i = t.find(POLITICA)
    if i >= 0 and LINK not in t:
        fim = i + len(POLITICA)
        sep = "\n          " if t[fim:fim + 1] == "\n" else ""  # rodapé minificado fica numa linha só
        t = t[:fim] + sep + LINK + t[fim:]
    return t


def paginas():
    for f in sorted(ROOT.rglob("*.html")):
        rel = f.relative_to(ROOT)
        if rel.parts[0] in FORA or any(p.startswith(".") for p in rel.parts):
            continue
        if rel.name != "index.html" and rel.as_posix() != "404.html":
            continue
        yield f


def main(remover=False):
    mudou = com = 0
    for f in paginas():
        t = f.read_text()
        novo = remove(t) if remover else aplica(t)
        com += "<!-- LSE:A11Y " in novo
        if novo != t:
            f.write_text(novo)
            mudou += 1
    print(f"ok  acessibilidade {'removida' if remover else 'em ' + str(com) + ' páginas'}; arquivos alterados: {mudou}")


if __name__ == "__main__":
    main(remover="--remover" in sys.argv)
