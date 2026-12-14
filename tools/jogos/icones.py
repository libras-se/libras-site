#!/usr/bin/env python3
"""Ícones dos joguinhos da LIBRAS.SE.

Todos seguem o ícone do sinal de BRINCAR (assets/img/blog/logo/jogo.png): círculo com degradê
teal e desenho de traço branco arredondado. O ícone da plataforma (`joguinhos`) usa as duas mãos
do próprio PNG, separadas em assets/img/jogos/brincar-{esq,dir}.webp para poderem se mexer.

    python3 tools/jogos/icones.py      # gera assets/img/jogos/icones/*.svg e atualiza /jogo/ e /jogo/oi/

Nas páginas, o ícone entra inline (para animar e respeitar o "pausar animações" da barra de
acessibilidade) com as animações de assets/css/jogos-icones.css:
  - fontes de tools/aprender/paginas: marcador {{ICONE_JOGO:nome}} (o build.py chama svg());
  - /jogo/ e /jogo/oi/: trechos entre <!--ICONE_JOGO:nome--> e <!--/ICONE_JOGO--> (este script troca).
Os .svg soltos levam a própria animação, para uso em <img>.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets/img/jogos/icones"
CSS = ROOT / "assets/css/jogos-icones.css"

C1, C2 = "#2f798c", "#69b1a9"  # degradê do ícone original (cantos superior esquerdo e inferior direito)

# Mãos no traço da casa (mesmos desenhos usados nos ícones pequenos do site), em grade 24x24.
MAO = ("M18 11V6a2 2 0 0 0-4 0v4M14 10V4a2 2 0 0 0-4 0v7M10 10.5V6a2 2 0 0 0-4 0v8"
       "M18 8a2 2 0 1 1 4 0v6a8 8 0 0 1-8 8h-2c-2.8 0-4.5-.86-5.99-2.34l-3.6-3.6a2 2 0 0 1 2.83-2.82L7 15")
DEDO = ("M22 14a8 8 0 0 1-8 8M18 11v-1a2 2 0 0 0-4 0M14 10V9a2 2 0 0 0-4 0v1M10 9.5V4a2 2 0 0 0-4 0v10"
        "M18 11a2 2 0 1 1 4 0v3a8 8 0 0 1-8 8h-2c-2.8 0-4.5-.86-5.99-2.34l-3.6-3.6a2 2 0 0 1 2.83-2.82L7 15")
BRILHO = "M0-6C.6-1.6 1.6-.6 6 0C1.6.6.6 1.6 0 6C-.6 1.6-1.6.6-6 0C-1.6-.6-.6-1.6 0-6Z"


def mao(path, x, y, s, cls="", origem=None):
    """Mão em grade 24 posta em (x,y) com escala s. origem: ponto do giro, em coordenadas do ícone."""
    o = f' style="transform-origin:{origem[0]}px {origem[1]}px"' if origem else ""
    c = f' class="{cls}"' if cls else ""
    return f'<g{c}{o}><path d="{path}" transform="translate({x} {y}) scale({s})" stroke-width="{round(4.4 / s, 3)}"/></g>'


def brilho(x, y, s=1.0, cheio=True):
    """Brilho de quatro pontas que pisca. A animação fica no grupo, a posição no path."""
    f = ' fill="#fff" stroke="none"' if cheio else ""
    return (f'<g class="ji-pisca" style="transform-origin:{x}px {y}px">'
            f'<path d="{BRILHO}" transform="translate({x} {y}) scale({s})"{f}/></g>')


def tracos(x, y, lado=1):
    """Três tracinhos de movimento, como os do ícone de brincar."""
    d = lado
    return (f'<path class="ji-tr" d="M{x} {y-7}q{4*d} -1 {6*d} 1M{x-1*d} {y}h{7*d}M{x} {y+7}q{4*d} 1 {6*d} -1"/>')


ICONES = {
    # Plataforma: as duas mãos do sinal de BRINCAR, balançando.
    "joguinhos": lambda: (
        '<image class="ji-be" href="/assets/img/jogos/brincar-esq.webp" width="120" height="120" style="transform-origin:38px 84px"/>'
        '<image class="ji-bd" href="/assets/img/jogos/brincar-dir.webp" width="120" height="120" style="transform-origin:82px 84px"/>'
    ),
    "sinal-do-dia": lambda: (
        '<g class="ji-cal"><rect x="22" y="30" width="42" height="40" rx="8"/><path d="M22 43h42M33 25v9M53 25v9"/>'
        + brilho(43, 56, 1.05) + '</g>'
        + mao(MAO, 54, 44, 2.0, "ji-acena", (78, 88))
        + tracos(100, 46)
    ),
    "jogo-da-memoria": lambda: (
        '<g class="ji-ca" style="transform-origin:42px 62px"><rect x="25" y="38" width="34" height="46" rx="7" transform="rotate(-12 42 61)"/>'
        '<path d="M37 55a5.5 5.5 0 1 1 7.6 5.1c-1.4.6-2.1 1.8-2.1 3.2v1.2M42.4 71.5h.1" transform="rotate(-12 42 61)"/></g>'
        '<g class="ji-cb" style="transform-origin:78px 61px"><rect x="61" y="38" width="34" height="46" rx="7" transform="rotate(10 78 61)"/>'
        f'<path d="{MAO}" transform="rotate(10 78 61) translate(66.5 50) scale(.98)" stroke-width="3.6"/></g>'
    ),
    "quiz-de-libras": lambda: (
        '<g class="ji-bal" style="transform-origin:46px 62px"><path d="M30 24h34a12 12 0 0 1 12 12v18a12 12 0 0 1-12 12H40l-11 9v-9.6A12 12 0 0 1 18 54V36a12 12 0 0 1 12-12Z"/>'
        '<path class="ji-q" style="transform-origin:47px 45px" d="M40.5 40a7 7 0 1 1 9.6 6.5c-1.8.8-3 2.4-3 4.4v1.3M47.1 59.5h.1"/></g>'
        + mao(DEDO, 66, 56, 1.7, "ji-ergue", (88, 96))
    ),
    "desafio-da-datilologia": lambda: (
        '<g class="ji-letras" font-family="M,system-ui,sans-serif" font-weight="900" font-size="15" text-anchor="middle" stroke="none" fill="#fff">'
        '<g class="ji-l1"><rect x="20" y="24" width="22" height="22" rx="6" fill="none" stroke="#fff"/><text x="31" y="40.5">L</text></g>'
        '<g class="ji-l2"><rect x="49" y="24" width="22" height="22" rx="6" fill="none" stroke="#fff"/><text x="60" y="40.5">I</text></g>'
        '<g class="ji-l3"><rect x="78" y="24" width="22" height="22" rx="6" fill="none" stroke="#fff"/><text x="89" y="40.5">B</text></g></g>'
        + mao(DEDO, 40, 54, 1.75, "ji-ergue", (63, 96))
    ),
    "jogo-do-oi": lambda: (
        '<path class="ji-mira" d="M24 40v-8a8 8 0 0 1 8-8h8M80 24h8a8 8 0 0 1 8 8v8M96 80v8a8 8 0 0 1-8 8h-8M40 96h-8a8 8 0 0 1-8-8v-8"/>'
        + mao(MAO, 36, 35, 2.0, "ji-acena", (60, 79))
        + brilho(88, 33, 1.1)
    ),
    # Em breve, no /jogo/
    "expressoes": lambda: (
        '<g class="ji-rosto" style="transform-origin:60px 62px"><circle cx="60" cy="62" r="27"/><path d="M47 46.5q4-3 8 0M65 44.5q4-3 8 1"/>'
        '<path d="M50 54.5h.1M70 54.5h.1"/><path d="M47 68q13 13 26 0"/></g>'
        + tracos(101, 40)
    ),
    "verbos": lambda: (
        mao(MAO, 30, 46, 1.9, "ji-vai", (52, 88))
        + '<path class="ji-seta" d="M64 36q14-10 28 0M86 29l6 7-8 3"/>'
    ),
    "cultura-surda": lambda: (
        '<path class="ji-bate" style="transform-origin:60px 64px" d="M60 88S30 71 30 51a14 14 0 0 1 30-6a14 14 0 0 1 30 6c0 20-30 37-30 37Z"/>'
        + brilho(94, 32)
    ),
    "ranking": lambda: (
        '<g class="ji-taca" style="transform-origin:60px 92px"><path d="M44 28h32v18a16 16 0 0 1-32 0Z"/><path d="M44 34H34a10 10 0 0 0 11 14M76 34h10a10 10 0 0 1-11 14"/>'
        '<path d="M60 62v12M48 92h24M51 92l2-18h14l2 18"/></g>'
        + brilho(60, 41, .9)
    ),
    # Para imprimir
    "bingo": lambda: (
        '<g class="ji-cartela" style="transform-origin:60px 60px"><rect x="28" y="28" width="64" height="64" rx="10"/><path d="M28 49.3h64M28 70.6h64M49.3 28v64M70.6 28v64"/></g>'
        '<circle class="ji-marca" style="transform-origin:60px 60px" cx="60" cy="60" r="6.5" fill="#fff" stroke="none"/>'
        '<circle cx="38.6" cy="81.3" r="4" fill="#fff" stroke="none"/><circle cx="81.3" cy="38.6" r="4" fill="#fff" stroke="none"/>'
    ),
    "caca-palavras": lambda: (
        '<path d="M26 34h30M26 48h22M26 62h26M26 76h18" opacity=".55"/>'
        '<g class="ji-lupa" style="transform-origin:70px 62px"><circle cx="68" cy="58" r="17"/><path d="M80.5 70.5l13 13"/><path d="M61 58h14"/></g>'
    ),
    "fichas": lambda: (
        '<g class="ji-folha" style="transform-origin:60px 60px"><path d="M36 22h32l16 16v52a8 8 0 0 1-8 8H36a8 8 0 0 1-8-8V30a8 8 0 0 1 8-8Z"/><path d="M68 22v16h16"/>'
        '<path d="M38 82h14M58 82h16" /></g>'
        + mao(DEDO, 40, 40, 1.35, "ji-ergue", (57, 70))
    ),
    "memoria-pdf": lambda: (
        '<rect x="26" y="34" width="32" height="44" rx="7" transform="rotate(-10 42 56)"/><rect x="58" y="30" width="32" height="44" rx="7" transform="rotate(8 74 52)"/>'
        '<g class="ji-baixa"><path d="M60 72v20M51 84l9 9 9-9"/></g>'
    ),
}

ANIM = """
.ji{display:block;width:100%;height:auto;aspect-ratio:1;overflow:visible}
.ji *{transform-box:view-box}
@keyframes jiBalE{0%,100%{transform:rotate(0)}25%{transform:rotate(-9deg)}75%{transform:rotate(5deg)}}
@keyframes jiBalD{0%,100%{transform:rotate(0)}25%{transform:rotate(9deg)}75%{transform:rotate(-5deg)}}
@keyframes jiAcena{0%,60%,100%{transform:rotate(0)}10%,30%{transform:rotate(-14deg)}20%,40%{transform:rotate(10deg)}}
@keyframes jiPisca{0%,100%{transform:scale(1);opacity:1}50%{transform:scale(.55);opacity:.55}}
@keyframes jiVira{0%,35%,100%{transform:scaleX(1)}45%{transform:scaleX(0)}55%{transform:scaleX(1)}}
@keyframes jiFlut{0%,100%{transform:translateY(0)}50%{transform:translateY(-3px)}}
@keyframes jiPulo{0%,55%,100%{transform:translateY(0) rotate(0)}65%{transform:translateY(-6px) rotate(-8deg)}75%{transform:translateY(0) rotate(4deg)}}
@keyframes jiErgue{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}
@keyframes jiLetra{0%,100%{transform:translateY(0)}12%{transform:translateY(-5px)}24%{transform:translateY(0)}}
@keyframes jiMira{0%,100%{transform:scale(1)}50%{transform:scale(.93)}}
@keyframes jiVai{0%,100%{transform:translateX(0) rotate(0)}50%{transform:translateX(7px) rotate(8deg)}}
@keyframes jiBate{0%,40%,100%{transform:scale(1)}15%{transform:scale(1.1)}28%{transform:scale(.97)}}
@keyframes jiLupa{0%,100%{transform:translate(0,0)}33%{transform:translate(-8px,-6px)}66%{transform:translate(-4px,8px)}}
@keyframes jiMarca{0%,100%{transform:scale(1)}50%{transform:scale(1.35)}}
@keyframes jiBaixa{0%,100%{transform:translateY(-3px)}50%{transform:translateY(3px)}}
@keyframes jiTr{0%,100%{opacity:1}50%{opacity:.35}}
.ji-be{animation:jiBalE 1.6s ease-in-out infinite}
.ji-bd{animation:jiBalD 1.6s ease-in-out infinite .2s}
.ji-acena{animation:jiAcena 2.6s ease-in-out infinite}
.ji-pisca{animation:jiPisca 1.8s ease-in-out infinite}
.ji-tr{animation:jiTr 1.3s ease-in-out infinite}
.ji-cal,.ji-ca,.ji-cartela,.ji-folha,.ji-rosto{animation:jiFlut 3.2s ease-in-out infinite}
.ji-cb{animation:jiVira 3.4s ease-in-out infinite}
.ji-q{animation:jiPulo 2.4s ease-in-out infinite}
.ji-bal{animation:jiFlut 3s ease-in-out infinite}
.ji-ergue{animation:jiErgue 1.6s ease-in-out infinite}
.ji-l1,.ji-l2,.ji-l3{animation:jiLetra 2.4s ease-in-out infinite}
.ji-l2{animation-delay:.25s}.ji-l3{animation-delay:.5s}
.ji-mira{transform-origin:60px 60px;animation:jiMira 2.2s ease-in-out infinite}
.ji-vai{animation:jiVai 1.8s ease-in-out infinite}
.ji-seta{animation:jiTr 1.8s ease-in-out infinite}
.ji-bate{animation:jiBate 1.6s ease-in-out infinite}
.ji-lupa{animation:jiLupa 3.6s ease-in-out infinite}
.ji-marca{animation:jiMarca 1.4s ease-in-out infinite}
.ji-baixa{animation:jiBaixa 1.4s ease-in-out infinite}
.ji-calmo *{animation-play-state:paused!important}
@media (prefers-reduced-motion:reduce){.ji *{animation:none!important}}
""".strip()


def svg(nome, cls="", titulo=None, solto=False):
    """SVG inline do ícone. solto=True devolve o arquivo .svg completo, com a animação dentro."""
    corpo = ICONES[nome]()
    gid = f"jg-{nome}"
    a11y = (f'role="img" aria-label="{titulo}"' if titulo else 'aria-hidden="true" focusable="false"')
    estilo = f"<style>{ANIM}</style>" if solto else ""
    xmlns = ' xmlns="http://www.w3.org/2000/svg"' if solto else ""
    classe = f"ji ji--{nome} {cls}".strip()
    return (
        f'<svg{xmlns} class="{classe}" viewBox="-14 -14 148 148" {a11y}>{estilo}'
        f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{C1}"/><stop offset="1" stop-color="{C2}"/></linearGradient></defs>'
        f'<circle cx="60" cy="60" r="74" fill="url(#{gid})"/>'
        f'<g fill="none" stroke="#fff" stroke-width="4.4" stroke-linecap="round" stroke-linejoin="round">{corpo}</g></svg>'
    )


def trocar_marcadores(texto):
    """Troca o conteúdo entre <!--ICONE_JOGO:nome[|classe]--> e <!--/ICONE_JOGO-->."""
    def sub(m):
        nome, _, cls = m.group(1).partition("|")
        return f"<!--ICONE_JOGO:{m.group(1)}-->{svg(nome, cls)}<!--/ICONE_JOGO-->"
    return re.sub(r"<!--ICONE_JOGO:([a-z\-|]+)-->.*?<!--/ICONE_JOGO-->", sub, texto, flags=re.S)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for nome in ICONES:
        (OUT / f"{nome}.svg").write_text(svg(nome, solto=True).replace('href="/assets', 'href="https://libras.se/assets') + "\n")
    CSS.write_text("/* Gerado por tools/jogos/icones.py. Animações dos ícones dos joguinhos. */\n" + ANIM + "\n")
    for pagina in ("jogo/index.html", "jogo/oi/index.html"):
        p = ROOT / pagina
        antes = p.read_text()
        depois = trocar_marcadores(antes)
        if depois != antes:
            p.write_text(depois)
            print("atualizado", pagina)
    print(f"{len(ICONES)} ícones em {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
