#!/usr/bin/env python3
"""Bloco "Novidades": captação de e-mail para o e-mail marketing da LIBRAS.SE.

Põe uma faixa de inscrição (e-mail) no fim das páginas de conteúdo: blog (posts, home, listas e autores),
sinais (/sinal/), glossário e a área de aprender (aprender-libras, cultura-surda, jogos, atividades, materiais).
Nos posts ela fica logo depois do texto, antes do "Continue lendo"; nas demais, antes do rodapé.

  - <!-- LSE:NEWSHEAD --> no <head>: o CSS do bloco e /assets/js/novidades.js (e o libras-lead.js, se faltar);
  - <!-- LSE:NEWS --> no corpo: a faixa com o formulário.

O envio vai ao CRM pelo LibrasLead.send (formType "waitlist", serviço "Novidades Libras"): o contato entra
com a tag waitlist-novidades-libras e o consentimento de e-mail marketing, que é o que a campanha de e-mail
da api (agentes/marketing) usa para escolher quem recebe.

Os geradores (sinais, glossário, aprender, home do blog, autores) chamam aplica() antes de gravar, e o
links.py roda main() no fim, então os posts novos ganham o bloco sem passo extra. Idempotente.

Uso:  python3 tools/seo/novidades.py            # aplica em todas as páginas de conteúdo
      python3 tools/seo/novidades.py --remover  # tira o bloco de todas elas
"""
import html
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent

_a11y = importlib.util.spec_from_file_location("acessibilidade", Path(__file__).with_name("acessibilidade.py"))
a11y = importlib.util.module_from_spec(_a11y)
_a11y.loader.exec_module(a11y)  # barra de acessibilidade + VLibras (LSE:A11Y)

# Pastas que recebem o bloco (todas as index.html dentro delas, menos redirecionamentos e páginas sem rodapé).
PASTAS = ("blog", "autor", "autora", "sinal", "glossario",
          "aprender-libras", "cultura-surda", "jogos", "atividades", "materiais")

# ------------------------------------------------------------------ textos (mude aqui)

TEXTO = {
    "rotulo": "Em breve",
    "titulo": 'Estamos criando algo <span class="lse-news-gt">muito legal</span> em Libras.',
    "texto": "Quer ver antes de todo mundo? Deixe seu e-mail e receba a novidade em primeira mão, "
             "além de dicas de Libras e sinais novos.",
    "placeholder": "Seu melhor e-mail",
    "botao": "Quero receber",
    "enviando": "Enviando...",
    "legal": 'Só e-mails da LIBRAS.SE, sem spam. Você cancela quando quiser. Ao se inscrever, você concorda com a '
             '<a href="/politica/">Política de Privacidade</a>.',
    "ok": "Pronto, você está na lista! Assim que a novidade sair, você fica sabendo primeiro.",
    "ja": "Você já está na lista. Assim que a novidade sair, você fica sabendo primeiro.",
    "invalido": "Confira o e-mail: parece que falta alguma coisa.",
    "falha": "Não conseguimos registrar agora. Tente de novo em instantes.",
    "sinal": "surpresa",  # vídeo do sinal ao lado do formulário (assets/videos/sinais/mini/<sinal>.mp4)
    "sinal_nome": "Surpresa",
}

# ------------------------------------------------------------------ CSS e HTML

CSS = """<style id="lse-news-css">
@font-face{font-family:'LseM';src:url('/assets/fonts/museo-sans-rounded-300.woff2') format('woff2');font-weight:300;font-display:swap}
@font-face{font-family:'LseM';src:url('/assets/fonts/museo-sans-rounded-700.woff2') format('woff2');font-weight:700;font-display:swap}
@font-face{font-family:'LseM';src:url('/assets/fonts/museo-sans-rounded-900.woff2') format('woff2');font-weight:900;font-display:swap}
.lse-news{font-family:'LseM',system-ui,sans-serif;-webkit-font-smoothing:antialiased;background:#f0fafa;padding:56px 0;color:#fff;position:relative;z-index:1;text-align:left}
.lse-news *,.lse-news *::before,.lse-news *::after{box-sizing:border-box}
.lse-news-w{max-width:1140px;margin:0 auto;padding:0 40px}
.lse-news-card{position:relative;overflow:hidden;display:grid;grid-template-columns:minmax(0,1fr) 290px;gap:56px;align-items:center;padding:48px 56px;border-radius:32px;background:radial-gradient(ellipse 48% 95% at 86% 50%,rgba(79,209,197,.3),transparent 70%),linear-gradient(135deg,#0e3538 0%,#154245 55%,#2a6069 100%);box-shadow:0 20px 72px rgba(10,34,37,.14)}
.lse-news-card::before,.lse-news-card::after{content:'';position:absolute;border-radius:50%;border:1px solid rgba(129,230,217,.16);pointer-events:none}
.lse-news-card::before{right:-120px;top:-120px;width:380px;height:380px}
.lse-news-card::after{right:-50px;top:-50px;width:230px;height:230px;border-color:rgba(129,230,217,.1)}
.lse-news-t{position:relative;z-index:1;min-width:0}
.lse-news-l{display:inline-flex;align-items:center;gap:8px;font-size:.6875rem;font-weight:700;letter-spacing:.14em;text-transform:uppercase;line-height:1.2;color:#81e6d9;background:rgba(79,209,197,.12);border:1px solid rgba(79,209,197,.3);border-radius:999px;padding:6px 14px}
.lse-news-l i{flex:none;width:8px;height:8px;border-radius:50%;background:#4fd1c5;animation:lseNewsP 2s ease-out infinite}
@keyframes lseNewsP{0%{box-shadow:0 0 0 0 rgba(79,209,197,.6)}70%{box-shadow:0 0 0 9px rgba(79,209,197,0)}100%{box-shadow:0 0 0 0 rgba(79,209,197,0)}}
.lse-news h2{font-family:'LseM',system-ui,sans-serif!important;font-size:clamp(1.6rem,calc(3vw * var(--fz,1)),2.25rem)!important;font-weight:900!important;letter-spacing:-.03em!important;line-height:1.1!important;color:#fff!important;margin:18px 0 0!important;padding:0!important;border:0!important;text-transform:none!important;text-align:left!important;max-width:620px}
.lse-news h2::before,.lse-news h2::after{content:none!important;display:none!important}
.lse-news-gt{background:linear-gradient(130deg,#4fd1c5,#b2f5ea);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.lse-news-p{margin:14px 0 0!important;font-size:1rem!important;font-weight:300!important;line-height:1.6!important;color:rgba(255,255,255,.84)!important;max-width:560px}
.lse-news-f{display:flex;gap:10px;margin:26px 0 0;max-width:540px}
.lse-news-f input[type=email]{flex:1;min-width:0;height:54px;margin:0;padding:0 22px;border-radius:999px;border:2px solid transparent;background:#fff;color:#0e3538;font:700 15px/1 'LseM',system-ui,sans-serif;outline:none;box-shadow:none;transition:border-color .2s,box-shadow .2s}
.lse-news-f input[type=email]::placeholder{color:#477273;font-weight:300;opacity:1}
.lse-news-f input[type=email]:focus{border-color:#4fd1c5;box-shadow:0 0 0 4px rgba(79,209,197,.35)}
.lse-news-f input[type=email][aria-invalid=true]{border-color:#fca5a5;box-shadow:0 0 0 4px rgba(252,165,165,.28)}
.lse-news-b{flex:none;height:54px;margin:0;padding:0 28px;border:0;border-radius:999px;background:linear-gradient(130deg,#4fd1c5,#81e6d9);color:#0e3538;font:900 15px/1 'LseM',system-ui,sans-serif;letter-spacing:0;text-transform:none;cursor:pointer;white-space:nowrap;box-shadow:0 6px 22px rgba(79,209,197,.35);transition:transform .2s,box-shadow .2s}
.lse-news-b:hover{transform:translateY(-2px);box-shadow:0 10px 30px rgba(79,209,197,.45)}
.lse-news-b:focus-visible{outline:3px solid #fff;outline-offset:3px}
.lse-news-b[disabled]{opacity:.75;cursor:progress;transform:none}
.lse-news-hp{position:absolute!important;left:-9999px!important;top:auto;width:1px;height:1px;overflow:hidden;opacity:0}
.lse-news-sr{position:absolute!important;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}
.lse-news-err{margin:10px 0 0!important;font-size:.875rem!important;font-weight:700!important;line-height:1.4!important;color:#fecaca!important}
.lse-news-ok{display:flex;align-items:flex-start;gap:12px;margin:26px 0 0!important;padding:16px 20px;max-width:540px;border-radius:18px;background:rgba(79,209,197,.14);border:1px solid rgba(79,209,197,.38);font-size:1rem!important;font-weight:700!important;line-height:1.5!important;color:#fff!important}
.lse-news-ok svg{flex:none;width:22px;height:22px;margin-top:1px;color:#4fd1c5}
.lse-news-ok[hidden],.lse-news-err[hidden]{display:none!important}
.lse-news.is-ok .lse-news-f,.lse-news.is-ok .lse-news-legal{display:none}
.lse-news-legal{margin:12px 0 0!important;font-size:.7812rem!important;font-weight:300!important;line-height:1.55!important;color:rgba(255,255,255,.64)!important;max-width:540px}
.lse-news-legal a{color:#b2f5ea!important;font-weight:700;text-decoration:underline!important;text-underline-offset:2px}
.lse-news-v{position:relative;z-index:1;justify-self:center;width:100%;max-width:290px}
.lse-news-fr{position:relative;display:block;aspect-ratio:4/3;border-radius:24px;overflow:hidden;background:#fff;box-shadow:0 0 0 3px rgba(255,255,255,.92),0 24px 60px rgba(0,0,0,.28);transform:rotate(2.5deg)}
.lse-news-fr video,.lse-news-fr img{width:100%;height:100%;object-fit:cover;display:block;margin:0;border-radius:0}
.lse-news-w2{position:absolute;left:50%;bottom:10px;transform:translateX(-50%);background:#0e3538;color:#fff;border-radius:7px;padding:3px 10px;font-size:.6875rem;font-weight:900;letter-spacing:.12em;line-height:1.35;text-transform:uppercase;white-space:nowrap;pointer-events:none}
.lse-news-q{position:absolute;z-index:2;top:-16px;left:-16px;width:50px;height:50px;border-radius:50%;background:linear-gradient(130deg,#4fd1c5,#81e6d9);color:#0e3538;font-size:1.625rem;font-weight:900;line-height:1;display:flex;align-items:center;justify-content:center;box-shadow:0 8px 24px rgba(79,209,197,.4);transform:rotate(-10deg)}
.lse-news-cap{display:block;margin-top:18px;text-align:center;font-size:.7812rem;font-weight:700;color:rgba(255,255,255,.72)!important;text-decoration:none!important}
.lse-news-cap:hover{color:#fff!important;text-decoration:underline!important}
.lse-news a:focus-visible{outline:3px solid #4fd1c5;outline-offset:2px;border-radius:4px}
@media(max-width:860px){
  .lse-news{padding:40px 0}
  .lse-news-w{padding:0 18px}
  .lse-news-card{grid-template-columns:1fr;gap:28px;padding:32px 24px 30px;border-radius:26px}
  .lse-news-v{order:-1;justify-self:start;max-width:176px;margin:8px 0 0 10px}
  .lse-news-q{width:40px;height:40px;font-size:1.3125rem;top:-12px;left:-12px}
  .lse-news-cap{display:none}
}
@media(max-width:520px){
  .lse-news-f{flex-direction:column}
  .lse-news-f input[type=email],.lse-news-b{flex:none;width:100%}
}
@media(prefers-reduced-motion:reduce){.lse-news-l i{animation:none}.lse-news-b{transition:none}}
</style>"""

CHECK = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" '
         'stroke-linejoin="round" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="10"/>'
         '<polyline points="7.5 12.5 10.5 15.5 16.5 9"/></svg>')


def esc(s):
    return html.escape(s, quote=True)


def cabeca(com_lead):
    lead = '<script src="/assets/js/libras-lead.js" defer></script>\n' if com_lead else ""
    return (f"<!-- LSE:NEWSHEAD (gerado por tools/seo/novidades.py) -->\n{CSS}\n{lead}"
            f'<script src="/assets/js/novidades.js" defer></script>\n<!-- /LSE:NEWSHEAD -->')


def bloco():
    t, s = TEXTO, TEXTO["sinal"]
    mini = f"/assets/videos/sinais/mini/{s}"
    return f"""<!-- LSE:NEWS (gerado por tools/seo/novidades.py) -->
<section class="lse-news" id="novidades" aria-labelledby="lse-news-t" data-ok="{esc(t['ok'])}" data-ja="{esc(t['ja'])}" data-invalido="{esc(t['invalido'])}" data-falha="{esc(t['falha'])}" data-enviando="{esc(t['enviando'])}">
  <div class="lse-news-w">
    <div class="lse-news-card">
      <div class="lse-news-t">
        <span class="lse-news-l"><i aria-hidden="true"></i>{esc(t['rotulo'])}</span>
        <h2 id="lse-news-t">{t['titulo']}</h2>
        <p class="lse-news-p">{esc(t['texto'])}</p>
        <form class="lse-news-f" novalidate>
          <label class="lse-news-sr" for="lse-news-e">Seu e-mail</label>
          <input id="lse-news-e" type="email" name="email" placeholder="{esc(t['placeholder'])}" autocomplete="email" inputmode="email" required aria-describedby="lse-news-err">
          <input class="lse-news-hp" type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
          <button class="lse-news-b" type="submit">{esc(t['botao'])}</button>
        </form>
        <p class="lse-news-err" id="lse-news-err" role="alert" hidden></p>
        <p class="lse-news-ok" role="status" aria-live="polite" hidden>{CHECK}<span></span></p>
        <p class="lse-news-legal">{t['legal']}</p>
      </div>
      <div class="lse-news-v">
        <span class="lse-news-q" aria-hidden="true">?</span>
        <span class="lse-news-fr" aria-hidden="true"><video muted loop playsinline preload="none" width="360" height="270" poster="{mini}.webp" data-src="{mini}.mp4"></video><span class="lse-news-w2">{esc(t['sinal_nome'])}</span></span>
        <a class="lse-news-cap" href="/sinal/{s}/">Veja o sinal de {esc(t['sinal_nome'].upper())} em Libras</a>
      </div>
    </div>
  </div>
</section>
<!-- /LSE:NEWS -->"""


# ------------------------------------------------------------------ aplicação

ANCORAS = ("<!-- LSE:MAIS ", "<!-- LSE:DOBLOG ", "<!-- LSE:APRENDA ", '<footer id="foot"')


def tira(t, nome):
    t = re.sub(rf"\n<!-- LSE:{nome} [^>]*-->[\s\S]*?<!-- /LSE:{nome} -->\n", "\n", t)
    return re.sub(rf"<!-- LSE:{nome} [^>]*-->[\s\S]*?<!-- /LSE:{nome} -->\n?", "", t)


def remove(t):
    return tira(tira(t, "NEWS"), "NEWSHEAD")


def recebe(t):
    """Só páginas de verdade: com o rodapé canônico e sem meta refresh (redirecionamento)."""
    return '<footer id="foot"' in t and 'http-equiv="refresh"' not in t and "</head>" in t


def aplica(t):
    """Devolve o HTML com o bloco Novidades e, em seguida, o de acessibilidade (tools/seo/acessibilidade.py),
    que vale para todas as páginas: assim os geradores, que já chamam aplica(), levam os dois."""
    return a11y.aplica(_aplica_news(t))


def _aplica_news(t):
    """Devolve o HTML com o bloco (CSS no <head>, faixa antes dos blocos finais ou do rodapé)."""
    t = remove(t)
    if not recebe(t):
        return t
    ini = min(i for i in (t.find(a) for a in ANCORAS) if i >= 0)
    t = t[:ini] + bloco() + "\n" + t[ini:]
    com_lead = "/assets/js/libras-lead.js" not in t
    # antes do CSS do links.py (LSE:CSS), que ele sempre recoloca junto do </head>: assim um não move o outro
    cab = t.find("<!-- LSE:CSS ", 0, t.find("</head>"))
    cab = cab if cab >= 0 else t.find("</head>")
    return t[:cab] + cabeca(com_lead) + "\n" + t[cab:]


def paginas():
    for pasta in PASTAS:
        yield from sorted((ROOT / pasta).rglob("index.html"))


def main(remover=False):
    mudou = com = 0
    for f in paginas():
        t = f.read_text()
        novo = remove(t) if remover else aplica(t)
        com += "<!-- LSE:NEWS " in novo
        if novo != t:
            f.write_text(novo)
            mudou += 1
    print(f"ok  bloco Novidades {'removido' if remover else 'em ' + str(com) + ' páginas'}; arquivos alterados: {mudou}")


if __name__ == "__main__":
    main(remover="--remover" in sys.argv)
