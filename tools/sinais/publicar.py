"""Publica os sinais no site a partir do que JÁ ESTÁ no site: só acrescenta; trocar ou tirar, só pedindo pelo nome.

Uso: python3 tools/sinais/publicar.py [--simular] [--work <WORKDIR>]
                                      [--atualizar slug,slug|todos] [--remover slug,slug] [--preview-ilustracoes]

O site é a referência. `tools/sinais/publicados.json` (versionado) registra cada arquivo no ar: de onde veio (app de
aprovação, Estúdio ou "site", quando já estava lá antes do registro), o sha1 e desde quando. Na primeira vez o registro
nasce do que está no ar, sem mexer em nada.

Fontes:
- App de aprovação (aprovacoes.json + <WORKDIR>/revisao): sinal "aprovado" cujo corte ainda tem a assinatura aprovada.
  Ilustração: a versão aprovada no app, gerada do corte aprovado (<WORKDIR>/ilustracoes).
- Estúdio (estudio.json, escrito por producao-conteudo/sinais-estudio/exportar_site.py, que já copia os arquivos):
  vale o arquivo no ar se confere com o sha1 de lá.

O que acontece com cada sinal:
- Aprovado e fora do site: entra (vídeo/poster ou ilustração).
- Aprovado e igual ao do site: nada (só atualiza o registro).
- Aprovado e DIFERENTE do que está no ar: não troca. Aparece em "divergentes"; troca com --atualizar <slug> (ou todos).
- No ar sem aprovação nenhuma (nem app, nem Estúdio): não tira. Aparece em "no ar sem aprovação"; tira com --remover.
- Aprovado no app sem página (sem entrada em sinal/sinais.json): não entra; aparece no relatório.
- Sem o SSD (<WORKDIR> ausente), os aprovados no app aparecem como "sem fonte" e nada do que está no ar muda.
Ilustração trocada apaga o cartão (figurinha) antigo, que precisa ser refeito (o comando sai no fim).

Depois: o campo `video` dos desafios em jogo/index.html acompanha os vídeos no ar, e o script roda build_pages.py
(/sinal/ e sitemap.xml) e tools/aprender/build.py (jogos, atividades, contagens).
"""
import argparse
import datetime
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
DEST = ROOT / "assets" / "videos" / "sinais"
DEST_ILU = ROOT / "assets" / "img" / "sinais"
DEST_CART = DEST_ILU / "cartoes"  # ilustração + figurinha, montado por figurinhas.py
JOGO = ROOT / "jogo" / "index.html"
REGISTRO = HERE / "publicados.json"

p = argparse.ArgumentParser()
p.add_argument("--work", default="/Volumes/Extreme Pro/LIBRAS.SE/TRABALHOS/VIDEOS GLOSSARIO/_processamento")
p.add_argument("--simular", action="store_true", help="só mostra o que mudaria")
p.add_argument("--aprovacoes", default=str(HERE / "aprovacoes.json"))
p.add_argument("--atualizar", default="", help="slugs (vírgula) ou 'todos': troca o que está no ar pelo aprovado")
p.add_argument("--remover", default="", help="slugs (vírgula): tira do ar vídeo e ilustração")
p.add_argument("--preview-ilustracoes", action="store_true",
               help="usa a última ilustração gerada mesmo sem aprovação (para ver no site local; não commitar)")
args = p.parse_args()
work = Path(args.work)
tem_work = work.exists()
ap = json.loads(Path(args.aprovacoes).read_text()) if Path(args.aprovacoes).exists() else {"itens": {}}
ESTUDIO = json.loads((HERE / "estudio.json").read_text())["sinais"] if (HERE / "estudio.json").exists() else {}
ATUALIZAR = set(filter(None, args.atualizar.split(",")))
REMOVER = set(filter(None, args.remover.split(",")))
HOJE = datetime.date.today().isoformat()


def sha1(f):
    return hashlib.sha1(Path(f).read_bytes()).hexdigest()


def fold(s):
    return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).strip("-")


def pode_trocar(slug):
    return "todos" in ATUALIZAR or slug in ATUALIZAR


# Sinal criado no app com "Usar como outro sinal…" ganha o slug da palavra digitada (ex.: "r"). Para publicar com o
# slug da página, a entrada de sinal/sinais.json aponta o corte: {"slug": "letra-r", "corte": "r"}.
_SINAIS = json.loads((ROOT / "sinal" / "sinais.json").read_text())["sinais"]
PAGINA = {s["corte"]: s["slug"] for s in _SINAIS if s.get("corte")}
COM_PAGINA = {s["slug"] for s in _SINAIS}

# ---------------------------------------------------------------- registro (nasce do que está no ar)
reg = json.loads(REGISTRO.read_text()) if REGISTRO.exists() else None
novo_registro = reg is None
if novo_registro:
    reg = {"_leia": "Gerado por tools/sinais/publicar.py: o que está no ar em assets/videos/sinais e assets/img/sinais, "
                    "de onde veio e o sha1. Não edite à mão.", "videos": {}, "ilustracoes": {}}
    for f in sorted(DEST.glob("*.mp4")):
        reg["videos"][f.stem] = {"origem": "site", "sha1": sha1(f), "desde": HOJE}
    for f in sorted(DEST_ILU.glob("*.webp")):
        reg["ilustracoes"][f.stem] = {"origem": "site", "sha1": sha1(f), "desde": HOJE}
    n_inicial = (len(reg["videos"]), len(reg["ilustracoes"]))

# ---------------------------------------------------------------- vídeos aprovados (app e Estúdio)
fontes, corte_de, barrados, ignorados, sem_pagina = {}, {}, [], [], []
for slug, d in sorted(ap["itens"].items()):
    if d.get("status") != "aprovado":
        continue
    if slug in PAGINA.values() and slug not in PAGINA:  # a página publica outro corte
        ignorados.append(slug)
        continue
    a = d.get("aprovado", {})
    base = work / "revisao" / slug / f"t{a.get('tomada')}"
    side = base.with_suffix(".json")
    pag = PAGINA.get(slug, slug)
    if pag not in COM_PAGINA:  # sem entrada em sinal/sinais.json o vídeo ficaria solto, sem página
        sem_pagina.append(pag)
        continue
    corte_de[pag] = slug
    meta = json.loads(side.read_text()) if side.exists() else None
    if not meta or meta["assinatura"] != a.get("assinatura"):
        barrados.append(pag)
        continue
    fontes[pag] = ("app", base)
estudio_ok, estudio_barrados = set(), []
for slug, e in ESTUDIO.items():
    ok = all((DEST / f"{slug}.{x}").exists() and sha1(DEST / f"{slug}.{x}") == e[f"sha1_{x}"] for x in ("mp4", "webp"))
    (estudio_ok.add if ok else estudio_barrados.append)(slug)

mudou, divergentes, sem_aprovacao = [], [], []


def copia(src, dst):
    mudou.append(f"{'~' if dst.exists() else '+'} {dst.relative_to(ROOT)}")
    if not args.simular:
        shutil.copyfile(src, dst)


DEST.mkdir(parents=True, exist_ok=True)
for slug, (origem, base) in sorted(fontes.items()):
    if slug in estudio_ok and not pode_trocar(slug):
        continue  # o vídeo do Estúdio está no ar; trocar pelo do app só pedindo
    src = base.with_suffix(".mp4")
    dst = DEST / f"{slug}.mp4"
    if dst.exists() and sha1(dst) != sha1(src) and not pode_trocar(slug):
        divergentes.append(f"{slug} (vídeo)")
        continue
    for x in ("mp4", "webp"):
        s, t = base.with_suffix("." + x), DEST / f"{slug}.{x}"
        if not t.exists() or sha1(t) != sha1(s):
            copia(s, t)
    reg["videos"][slug] = {"origem": f"app:{corte_de[slug]}#{base.name}", "sha1": sha1(src),
                           "desde": reg["videos"].get(slug, {}).get("desde", HOJE)}
for slug in estudio_ok:
    if slug in fontes and pode_trocar(slug):
        continue
    e = ESTUDIO[slug]
    atual = reg["videos"].get(slug, {})
    reg["videos"][slug] = {"origem": f"estudio:{e['origem']}", "sha1": e["sha1_mp4"],
                           "desde": atual.get("desde", HOJE) if atual.get("sha1") == e["sha1_mp4"] else HOJE}
aprovados_video = set(fontes) | estudio_ok | set(barrados)
for f in sorted(DEST.glob("*.mp4")):
    if f.stem in REMOVER:
        for x in ("mp4", "webp"):
            if (DEST / f"{f.stem}.{x}").exists():
                mudou.append(f"- {(DEST / f'{f.stem}.{x}').relative_to(ROOT)} (--remover)")
                if not args.simular:
                    (DEST / f"{f.stem}.{x}").unlink()
        reg["videos"].pop(f.stem, None)
    elif f.stem not in aprovados_video:
        sem_aprovacao.append(f"{f.stem} (vídeo)")

# ---------------------------------------------------------------- ilustrações
refazer_cartoes = []
DEST_ILU.mkdir(parents=True, exist_ok=True)
for slug in sorted(fontes):
    pasta = work / "ilustracoes" / corte_de[slug]
    versoes = sorted((int(f.stem[1:]) for f in pasta.glob("v*.json") if f.stem[1:].isdigit()), reverse=True)
    if not versoes:
        continue
    d = ap["itens"][corte_de[slug]].get("ilustracao", {})
    if d.get("status") == "aprovado":
        k = d["versao"]
    elif args.preview_ilustracoes:
        k = versoes[0]
    else:
        continue
    meta = json.loads((pasta / f"v{k}.json").read_text())
    if meta["assinatura_video"] != ap["itens"][corte_de[slug]]["aprovado"]["assinatura"]:
        continue  # o corte mudou depois da ilustração: gere de novo (ilustrar.py --pendentes)
    png = pasta / f"v{k}.png"
    origem = f"app:{corte_de[slug]}/v{k}"
    dst = DEST_ILU / f"{slug}.webp"
    atual = reg["ilustracoes"].get(slug)
    if dst.exists() and atual and atual["origem"] in (origem, "site") and not pode_trocar(slug):
        if atual["origem"] == "site":  # já estava no ar antes do registro: assume que é esta versão
            reg["ilustracoes"][slug] = {**atual, "origem": origem}
        continue
    if dst.exists() and not pode_trocar(slug):
        divergentes.append(f"{slug} (ilustração v{k} aprovada, no ar {atual['origem'] if atual else '?'})")
        continue
    mudou.append(f"{'~' if dst.exists() else '+'} {dst.relative_to(ROOT)}")
    if not args.simular:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td) / "i.webp"
            subprocess.run(["cwebp", "-quiet", "-q", "80", "-m", "6", "-resize", "960", "720", str(png), "-o", str(tmp)],
                           check=True)
            trocou = dst.exists()
            shutil.copyfile(tmp, dst)
        if trocou and (DEST_CART / dst.name).exists():
            (DEST_CART / dst.name).unlink()  # a ilustração mudou: o cartão antigo não vale mais
            refazer_cartoes.append(slug)
        reg["ilustracoes"][slug] = {"origem": origem, "sha1": sha1(dst), "desde": HOJE}
ilu_estudio = set()
for slug in estudio_ok:
    il = ESTUDIO[slug].get("ilustracao")
    f = DEST_ILU / f"{slug}.webp"
    if il and f.exists() and sha1(f) == il["sha1_webp"]:
        ilu_estudio.add(slug)
        atual = reg["ilustracoes"].get(slug, {})
        reg["ilustracoes"][slug] = {"origem": f"estudio:v{il['versao']}", "sha1": il["sha1_webp"],
                                    "desde": atual.get("desde", HOJE) if atual.get("sha1") == il["sha1_webp"] else HOJE}
for f in sorted(DEST_ILU.glob("*.webp")):
    s = f.stem
    if s in REMOVER:
        mudou.append(f"- {f.relative_to(ROOT)} (--remover)")
        if not args.simular:
            f.unlink()
            (DEST_CART / f.name).unlink(missing_ok=True)
        reg["ilustracoes"].pop(s, None)
    elif s not in fontes and s not in ilu_estudio and s not in barrados:
        sem_aprovacao.append(f"{s} (ilustração)")

# ---------------------------------------------------------------- jogo: só referencia vídeo no ar
no_ar = {f.stem for f in DEST.glob("*.mp4")} - REMOVER
texto = JOGO.read_text()
novo = texto
for m in re.finditer(r"    word: '([A-Z]+)',\n(    video: '[^']*',\n)?", texto):
    slug = fold(m.group(1))
    linha = f"    video: '{slug}',\n" if slug in no_ar else ""
    novo = novo.replace(m.group(0), f"    word: '{m.group(1)}',\n{linha}", 1)
if novo != texto:
    mudou.append("~ jogo/index.html (vídeos dos desafios)")
    if not args.simular:
        JOGO.write_text(novo)

# ---------------------------------------------------------------- relatório
print(f"Vídeos no ar: {len(list(DEST.glob('*.mp4')))} · aprovados no app com fonte: {len(fontes)} · "
      f"do Estúdio: {len(estudio_ok)} (ilustrações do Estúdio: {len(ilu_estudio)})")
if novo_registro:
    print(f"Registro novo ({REGISTRO.name}): {n_inicial[0]} vídeos e {n_inicial[1]} ilustrações que já "
          "estavam no ar entram como origem 'site'.")
if not tem_work:
    print(f"SSD ausente ({work}): os aprovados no app ficam sem fonte e nada do que está no ar muda.")
if barrados:
    print(f"Aprovados no app sem fonte válida (corte mudou ou SSD ausente; o que está no ar fica): {', '.join(barrados)}")
if estudio_barrados:
    print(f"Do Estúdio, mas o arquivo no ar não confere com estudio.json (rode exportar_site.py): {', '.join(estudio_barrados)}")
if sem_pagina:
    print(f"Aprovados no app sem página em sinal/sinais.json (não publiquei; crie a entrada antes): {', '.join(sem_pagina)}")
if ignorados:
    print(f"Aprovados, mas a página publica outro corte (campo \"corte\" em sinal/sinais.json): {', '.join(ignorados)}")
if divergentes:
    print(f"Divergentes (aprovado ≠ no ar; não troquei, use --atualizar <slug>): {', '.join(divergentes)}")
if sem_aprovacao:
    print(f"No ar sem aprovação (não tirei, use --remover <slug>): {', '.join(sem_aprovacao)}")
print("\n".join(mudou) if mudou else "Nada mudou nos arquivos.")
if refazer_cartoes:
    print("Ilustração nova em sinal com figurinha. Refaça o cartão: uv run --python 3.12 --with numpy --with pillow "
          f"tools/sinais/figurinhas.py compor {' '.join(refazer_cartoes)}")
if args.simular:
    sys.exit(0)
reg["videos"] = dict(sorted(reg["videos"].items()))
reg["ilustracoes"] = dict(sorted(reg["ilustracoes"].items()))
REGISTRO.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
subprocess.run([sys.executable, str(HERE / "build_pages.py")], check=True, cwd=ROOT)
subprocess.run([sys.executable, str(ROOT / "tools" / "aprender" / "build.py")], check=True, cwd=ROOT)
