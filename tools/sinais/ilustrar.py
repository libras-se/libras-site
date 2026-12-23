"""Gera a ilustração de dicionário de cada sinal com o Codex (geração de imagem da conta ChatGPT).

Uso: uv run --python 3.12 --with numpy tools/sinais/ilustrar.py [slug ...] [--aprovados|--pendentes] [--nota "texto"] [--jobs 3]
     --aprovados  gera para todos os sinais com vídeo aprovado que ainda não têm ilustração
     --pendentes  idem + as pedidas de novo no app ("refazer", com a nota da revisora) + as desatualizadas
                  (o corte do vídeo mudou). Rode depois de `sincronizar.py baixar`.
     --estudio    os sinais gravados no Estúdio (estudio.json) sem ilustração para o vídeo publicado. A fonte é o
                  próprio assets/videos/sinais/<slug>.mp4 (mesmo quadro 1280x720 dos cortes do app) e a assinatura
                  do vídeo é o sha1 dele. Com slugs na linha de comando, gera de novo só esses (nota opcional).
                  A aprovação fica em estudio.json ("ilustracao": {"versao", "sha1_png"}), não no app.

Para cada sinal, a partir da tomada aprovada (revisao/<slug>/t<n>.mp4):
1. Acha o trecho ativo do sinal pela curva de movimento (motion/<arquivo>.npz) e extrai o quadro-chave (meio)
   e uma tira com 3 quadros (começo, meio e fim do movimento). A marca d'água é coberta.
2. Chama `codex exec` com o prompt (ilustracao-prompt.txt), os dois quadros e a referência de estilo
   (ilustracao-estilo.jpg) e salva em <WORKDIR>/ilustracoes/<slug>/v<k>.png + v<k>.json.
A nota (opcional) vira uma instrução extra para o Codex, usada no "gerar de novo" do app de aprovação.
"""
import argparse
import datetime
import json
import os
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
WORK = Path(os.environ.get("SINAIS_WORK", "/Volumes/Extreme Pro/LIBRAS.SE/TRABALHOS/VIDEOS GLOSSARIO/_processamento"))
ESTILO = HERE / "ilustracao-estilo.jpg"
PROMPT = HERE / "ilustracao-prompt.txt"
# personagem de cada intérprete do Estúdio (a referência manda no rosto, no cabelo e no estilo do desenho)
PERSONAGENS = {"Kathleen Rafaella": HERE / "ilustracao-kathleen.jpg"}
PROMPT_ESTUDIO = HERE / "ilustracao-prompt-estudio.txt"
FPS = 30000 / 1001
COBRE_MARCA = "drawbox=x=1020:y=15:w=250:h=70:color=0xF0FAFA:t=fill,crop=960:720:160:0"


def curva_do_clipe(video):
    """Distância de cada quadro do corte ao repouso (o corte começa e termina com as mãos paradas).
    Substitui a curva do bruto quando motion/ não está disponível (sem o SSD, o trabalho vem do servidor)."""
    w, h = 64, 36
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"scale={w}:{h},format=gray",
                          "-f", "rawvideo", "-"], check=True, capture_output=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
    return np.minimum(abs(f - f[0]).mean((1, 2)), abs(f - f[-1]).mean((1, 2)))


def trecho_ativo(meta, video):
    """Começo e fim (s, relativos ao clipe) do movimento do sinal, pela distância ao repouso."""
    npz = WORK / "motion" / f"{meta['arquivo']}.npz"
    pad = 0.1
    dur = meta["fim"] - meta["ini"] + 2 * pad
    if npz.exists():
        d = np.load(npz)["dist"]
        a, b = int((meta["ini"] - pad) * FPS), int((meta["fim"] + pad) * FPS)
        seg = d[a:b]
    else:
        seg = curva_do_clipe(video)
    on = np.flatnonzero(seg > seg.min() + 0.5 * (seg.max() - seg.min()))
    if len(on) < 3:
        return dur * 0.2, dur * 0.7
    return on[0] / FPS, on[-1] / FPS


def quadros(video, meta, pasta):
    t0, t1 = trecho_ativo(meta, video)
    chave = pasta / "chave.png"
    seq = pasta / "seq.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{(t0 + t1) / 2:.2f}", "-i", str(video), "-frames:v", "1",
                    "-vf", COBRE_MARCA, str(chave)], check=True)
    ts = [t0 + (t1 - t0) * f for f in (0.1, 0.5, 0.9)]
    ins = sum([["-ss", f"{t:.2f}", "-i", str(video)] for t in ts], [])
    fc = "".join(f"[{i}:v]{COBRE_MARCA},scale=480:360,trim=end_frame=1[v{i}];" for i in range(3)) + "[v0][v1][v2]hstack=3"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fc, "-frames:v", "1", str(seq)], check=True)
    return chave, seq


def movimento(video, meta, pasta):
    """Para os sinais do Estúdio: 6 momentos do movimento (3x2) e o close das mãos e do rosto (começo, meio, fim)."""
    t0, t1 = trecho_ativo(meta, video)

    def grade(nome, fracoes, filtro, colunas):
        ins = sum([["-ss", f"{t0 + (t1 - t0) * f:.2f}", "-i", str(video)] for f in fracoes], [])
        n = len(fracoes)
        fc = "".join(f"[{i}:v]{filtro},trim=end_frame=1,setpts=PTS-STARTPTS[v{i}];" for i in range(n))
        w, h = (640, 480) if colunas == 3 and n == 6 else (900, 780)
        lay = "|".join(f"{i % colunas * w}_{i // colunas * h}" for i in range(n))
        fc += "".join(f"[v{i}]" for i in range(n)) + f"xstack=inputs={n}:layout={lay}"
        subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fc, "-frames:v", "1",
                        str(pasta / nome)], check=True)
        return pasta / nome

    return (grade("seq.png", (0, .2, .4, .6, .8, 1), f"{COBRE_MARCA},scale=640:480", 3),
            grade("close.png", (.15, .5, .85), "crop=600:520:340:60,scale=900:780:flags=lanczos", 3))


def fonte_estudio(slug):
    """Vídeo publicado de um sinal do Estúdio e o meta mínimo que quadros() precisa (sem curva do bruto)."""
    e = json.loads((HERE / "estudio.json").read_text())["sinais"][slug]
    video = HERE.parents[1] / "assets" / "videos" / "sinais" / f"{slug}.mp4"
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                str(video)], capture_output=True, text=True, check=True).stdout)
    return video, {"arquivo": f"estudio:{slug}", "ini": 0.1, "fim": dur - 0.1, "assinatura": e["sha1_mp4"]}, "estudio"


def gerar(slug, nota="", tentativas=2, estudio=False):
    if estudio:
        video, meta, n = fonte_estudio(slug)
    else:
        ap = json.loads((HERE / "aprovacoes.json").read_text())
        d = ap["itens"][slug]
        n = d.get("aprovado", {}).get("tomada") or d.get("tomada", 1)
        meta = json.loads((WORK / "revisao" / slug / f"t{n}.json").read_text())
        video = WORK / "revisao" / slug / f"t{n}.mp4"
    destino = WORK / "ilustracoes" / slug
    destino.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        chave, seq = quadros(video, meta, td)
        ref, modelo, imgs = ESTILO, PROMPT, [chave, seq]
        if estudio:
            quem = json.loads((HERE / "estudio.json").read_text())["sinais"][slug]["interprete"]
            ref, modelo, imgs = PERSONAGENS[quem], PROMPT_ESTUDIO, [chave, *movimento(video, meta, td)]
        shutil.copy(ref, td / "estilo.jpg")
        extra = f"- Corrections requested by the reviewer (follow them strictly): {nota}\n" if nota else ""
        prompt = modelo.read_text().replace("{{NOTA}}", extra).replace("{{SAIDA}}", "ilustracao.png")
        for _ in range(tentativas):
            anexos = sum([["-i", str(i)] for i in (*imgs, td / "estilo.jpg")], [])
            m = ["-m", os.environ["CODEX_MODEL"]] if os.environ.get("CODEX_MODEL") else []
            subprocess.run(["codex", "exec", *m, "--skip-git-repo-check", "-C", str(td), "-s", "workspace-write",
                            *anexos, "-"],
                           input=prompt, text=True, capture_output=True, timeout=900)
            if (td / "ilustracao.png").exists():
                break
        else:
            raise RuntimeError(f"{slug}: o Codex não gerou a imagem")
        k = 1 + max([int(p.stem[1:]) for p in destino.glob("v*.png") if p.stem[1:].isdigit()] or [0])
        shutil.copy(td / "ilustracao.png", destino / f"v{k}.png")
        shutil.copy(chave, destino / f"v{k}-referencia.png")
        if estudio:
            shutil.copy(imgs[1], destino / f"v{k}-movimento.png")
    (destino / f"v{k}.json").write_text(json.dumps({
        "versao": k, "tomada": n, "assinatura_video": meta["assinatura"], "nota": nota, "referencia": ref.name,
        "gerado_em": datetime.datetime.now().astimezone().isoformat(timespec="seconds")}, ensure_ascii=False))
    return slug, k


def main():
    p = argparse.ArgumentParser()
    p.add_argument("slugs", nargs="*")
    p.add_argument("--aprovados", action="store_true")
    p.add_argument("--pendentes", action="store_true")
    p.add_argument("--nota", default="")
    p.add_argument("--jobs", type=int, default=3)
    p.add_argument("--estudio", action="store_true")
    args = p.parse_args()
    slugs = list(args.slugs)
    if args.estudio and not slugs:
        est = json.loads((HERE / "estudio.json").read_text())["sinais"]
        for s, e in est.items():
            feitas = [json.loads(f.read_text()) for f in (WORK / "ilustracoes" / s).glob("v*.json") if f.stem[1:].isdigit()]
            if not any(m["assinatura_video"] == e["sha1_mp4"] for m in feitas):
                slugs.append(s)
        print("do Estúdio sem ilustração:", len(slugs), flush=True)
    notas = {}
    if args.pendentes:
        ap = json.loads((HERE / "aprovacoes.json").read_text())
        for s, d in ap["itens"].items():
            if d.get("status") != "aprovado":
                continue
            il = d.get("ilustracao", {})
            versoes = sorted((json.loads(f.read_text()) for f in (WORK / "ilustracoes" / s).glob("v*.json")
                              if f.stem[1:].isdigit()), key=lambda m: m["versao"])
            pedido = il.get("pedido_em")
            novas = [m for m in versoes if not pedido or
                     datetime.datetime.fromisoformat(m.get("gerado_em")) > datetime.datetime.fromisoformat(pedido)]
            atual = [m for m in versoes if m["assinatura_video"] == d["aprovado"]["assinatura"]]
            if not versoes or not atual or (il.get("status") == "refazer" and not novas):
                slugs.append(s)
                notas[s] = il.get("nota", "") if il.get("status") == "refazer" else ""
        print("pendentes:", ", ".join(slugs) or "nenhuma", flush=True)
    if args.aprovados:
        ap = json.loads((HERE / "aprovacoes.json").read_text())
        slugs += [s for s, d in ap["itens"].items() if d.get("status") == "aprovado"
                  and not any((WORK / "ilustracoes" / s).glob("v[0-9]*.png"))]
    with ThreadPoolExecutor(args.jobs) as ex:
        futs = [ex.submit(gerar, s, notas.get(s) or args.nota, estudio=args.estudio) for s in dict.fromkeys(slugs)]
        for f in futs:
            try:
                slug, k = f.result()
                print(f"{slug}: v{k}", flush=True)
            except Exception as e:  # segue com os outros
                print(f"ERRO {e}", flush=True)


if __name__ == "__main__":
    main()
