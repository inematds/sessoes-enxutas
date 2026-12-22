#!/usr/bin/env python3
"""Kit 3, modo sombra, na tradução: os mesmos pedidos reais em três braços, sem tocar no inema-traduz real.

  normal  = como o inema-traduz chama hoje: claude -p, Sonnet 5.5, conta inematds, --tools "", na pasta de quem chamou
            (carrega CLAUDE.md global e da pasta, hooks e plugins).
  enxuto  = igual, mas --setting-sources project,local + sem CLAUDE.md, numa pasta vazia fora da home.
  lote    = enxuto + os pedidos curtos juntos numa chamada só (resposta em JSON por id, conferida por script).
Qualidade: juiz cego (Opus 5.5, sessão enxuta) dá nota 0–10 a cada versão sem saber qual braço é qual.
Sem ferramentas em nenhum braço: nada executa. Sempre pela assinatura (chaves de API saem do ambiente).

Uso: python3 bancada/traducao.py --amostra bancada/resultados/amostra-traducao.json --saida bancada/resultados/traducao-<data>
"""
import argparse, concurrent.futures as cf, json, os, random, re, subprocess, time
from pathlib import Path

H = Path.home()
RAIZ = Path("/var/tmp/bancada-se")
CONTA = str(H / ".claude-inematds")
PESO = {"input_tokens": 1, "cache_creation_input_tokens": 2, "cache_read_input_tokens": 0.1, "output_tokens": 5}


def env(enxuto):
    e = {k: v for k, v in os.environ.items() if not re.search(r"API_KEY|TOKEN|SECRET", k)}
    for k in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT"):
        e.pop(k, None)
    e["CLAUDE_CONFIG_DIR"] = CONTA
    if enxuto:
        e.update(CLAUDE_CODE_DISABLE_CLAUDE_MDS="1", CLAUDE_CODE_DISABLE_AUTO_MEMORY="1")
    return e


def chamar(pedido, enxuto, cwd, modelo=os.environ.get("INEMA_CLAUDE_MENOR", "claude-sonnet-5-6")):
    args = ["claude", "-p", "--model", modelo, "--output-format", "json", "--tools", ""]
    if enxuto:
        args += ["--setting-sources", "project,local"]
    t0 = time.time()
    r = subprocess.run(args, input=pedido, cwd=cwd, env=env(enxuto), capture_output=True, text=True, timeout=900)
    d = json.loads(r.stdout)
    u = d.get("usage", {})
    return {"texto": d.get("result", ""), "equiv": round(sum(u.get(k, 0) * p for k, p in PESO.items())),
            "entrada": u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0),
            "tempo": round(time.time() - t0, 1)}


def pasta_normal(cwd):
    p = Path(cwd)
    return str(p) if p.is_dir() and str(p).startswith(str(H)) else str(RAIZ / "A")


def lote(itens):
    partes = [f'<pedido id="{x["id"]}">\n{x["pedido"]}\n</pedido>' for x in itens]
    pedido = ("Abaixo há pedidos de tradução independentes, cada um entre <pedido id=...> e </pedido>. Faça cada um "
              "seguindo só as instruções dele. Responda SÓ com um objeto JSON {\"<id>\": \"<resposta daquele pedido>\"}, "
              "com todos os ids, sem cercas de código.\n\n" + "\n\n".join(partes))
    r = chamar(pedido, True, str(RAIZ / "trad"))
    txt = re.sub(r"^```\w*\n|\n```$", "", r["texto"].strip())
    try:
        resp = json.loads(txt)
    except Exception:
        resp = {}
    faltam = [x["id"] for x in itens if x["id"] not in resp]
    n = len(itens)
    return {x["id"]: {"texto": resp.get(x["id"], ""), "equiv": round(r["equiv"] / n), "entrada": round(r["entrada"] / n),
                      "tempo": round(r["tempo"] / n, 1)} for x in itens}, {"faltam": faltam, "total": r}


def julgar(item, versoes):
    rot = list(versoes)
    random.shuffle(rot)
    letras = dict(zip("XYZ", rot))
    corpo = "\n\n".join(f"=== VERSÃO {l} ===\n{versoes[b]['texto']}" for l, b in letras.items())
    pedido = ("Você é um revisor de tradução exigente. Abaixo está um PEDIDO de tradução (instruções + texto original) e "
              f"{len(letras)} versões de resposta. Dê a cada versão uma nota de 0 a 10: tradução correta e natural, completa "
              "(nada faltando), no formato pedido, sem comentário extra. Responda SÓ JSON: "
              '{"notas": {"X": n, ...}, "problemas": {"X": "curto ou vazio", ...}}\n\n=== PEDIDO ===\n'
              + item["pedido"] + "\n\n" + corpo)
    r = chamar(pedido, True, str(RAIZ / "trad"), modelo=os.environ.get("INEMA_CLAUDE_TOPO", "claude-opus-5-6"))
    txt = re.sub(r"^```\w*\n|\n```$", "", r["texto"].strip())
    try:
        j = json.loads(txt[txt.find("{"): txt.rfind("}") + 1])
        return {letras[l]: {"nota": j["notas"].get(l), "problema": j.get("problemas", {}).get(l, "")} for l in letras}, r["equiv"]
    except Exception:
        return {"erro_juiz": r["texto"][:200]}, r["equiv"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--amostra", required=True)
    ap.add_argument("--saida", required=True)
    ap.add_argument("--paralelo", type=int, default=4)
    a = ap.parse_args()
    itens = json.load(open(a.amostra))
    saida = Path(a.saida)
    saida.mkdir(parents=True, exist_ok=True)
    (RAIZ / "trad").mkdir(parents=True, exist_ok=True)
    res = {x["id"]: {} for x in itens}
    with cf.ThreadPoolExecutor(a.paralelo) as ex:
        fut = {}
        for x in itens:
            fut[ex.submit(chamar, x["pedido"], False, pasta_normal(x["cwd"]))] = (x["id"], "normal")
            fut[ex.submit(chamar, x["pedido"], True, str(RAIZ / "trad"))] = (x["id"], "enxuto")
        curtos = [x for x in itens if x["grupo"] == "curto"]
        f_lote = ex.submit(lote, curtos) if curtos else None
        for f in cf.as_completed(fut):
            i, braco = fut[f]
            try:
                res[i][braco] = f.result()
            except Exception as e:
                res[i][braco] = {"erro": str(e)[:200], "texto": "", "equiv": 0, "entrada": 0, "tempo": 0}
            print("ok", i, braco, flush=True)
        info_lote = None
        if f_lote:
            por_id, info_lote = f_lote.result()
            for i, v in por_id.items():
                res[i]["lote"] = v
            print("ok lote", info_lote["faltam"], flush=True)
    random.seed(7)
    juiz_eq = 0
    with cf.ThreadPoolExecutor(a.paralelo) as ex:
        fut = {ex.submit(julgar, x, {b: v for b, v in res[x["id"]].items() if v.get("texto")}): x["id"] for x in itens}
        for f in cf.as_completed(fut):
            notas, eq = f.result()
            res[fut[f]]["_juiz"] = notas
            juiz_eq += eq
            print("julgado", fut[f], flush=True)
    json.dump({"itens": res, "lote": info_lote, "juiz_equiv": juiz_eq}, open(saida / "resultado.json", "w"),
              ensure_ascii=False, indent=1)
    relatorio(itens, res, info_lote, saida)


def relatorio(itens, res, info_lote, saida):
    L = ["# Kit 3 — tradução em modo sombra", "",
         "Equivalente por pedido (escrita de cache ×2, leitura ×0,1, saída ×5). Nota = juiz cego Opus 5.5, 0–10.", "",
         "| Grupo | Braço | Pedidos | Entrada média | Equivalente médio | Tempo médio | Nota média | Notas < 8 |",
         "|---|---|---|---|---|---|---|---|"]
    for g in ("curto", "medio", "longo"):
        ids = [x["id"] for x in itens if x["grupo"] == g]
        for b in ("normal", "enxuto", "lote"):
            v = [res[i][b] for i in ids if b in res[i] and not res[i][b].get("erro")]
            if not v:
                continue
            notas = [res[i]["_juiz"].get(b, {}).get("nota") for i in ids if isinstance(res[i].get("_juiz", {}).get(b), dict)]
            notas = [n for n in notas if isinstance(n, (int, float))]
            m = lambda k: round(sum(x[k] for x in v) / len(v))
            L.append(f"| {g} | {b} | {len(v)} | {m('entrada')} | {m('equiv')} | {round(sum(x['tempo'] for x in v) / len(v), 1)} s | "
                     f"{round(sum(notas) / len(notas), 1) if notas else '—'} | {sum(n < 8 for n in notas)} |")
    if info_lote:
        L += ["", f"Lote: {len(info_lote['faltam'])} ids faltando na resposta ({info_lote['faltam'] or 'nenhum'}); "
              f"chamada única de {info_lote['total']['tempo']} s."]
    probs = [(i, b, v["problema"]) for i in res for b, v in res[i].get("_juiz", {}).items()
             if isinstance(v, dict) and v.get("problema")]
    if probs:
        L += ["", "## Problemas apontados pelo juiz", ""] + [f"- {i} / {b}: {p[:160]}" for i, b, p in probs]
    (saida / "RELATORIO.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
