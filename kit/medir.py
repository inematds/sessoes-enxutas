#!/usr/bin/env python3
"""medir.py — quanto cada sistema gasta abrindo sessões do Claude Code.

Lê os logs locais (~/.claude*/projects/*/*.jsonl), soma o `usage` de cada resposta
e agrupa por projeto (pasta) e tipo de sessão (cli = terminal, sdk-cli = claude -p).

Peso (preço relativo da entrada normal = 1): escrita no cache 5 min = 1,25;
escrita no cache 1 h = 2; leitura do cache = 0,1; saída = 5.
"Equivalente" = tokens ponderados por esse peso; serve para comparar, não é fatura.

Uso:
  python3 medir.py [--dias 7] [--top 15] [--json saida.json]
  python3 medir.py --sessao <arquivo.jsonl>      # uma sessão só (para os testes)
"""
import argparse, collections, glob, json, os, sys, time

PESO = {"entrada": 1.0, "grava5m": 1.25, "grava1h": 2.0, "le": 0.1, "saida": 5.0}
BASES = ["~/.claude/projects", "~/.claude-inematds/projects"]


def soma_sessao(caminho):
    t = collections.Counter(); ent = "?"; modelo = "?"; pedidos = 0; vistos = set()
    with open(caminho, errors="replace") as fh:
        for linha in fh:
            try:
                d = json.loads(linha)
            except Exception:
                continue
            ent = d.get("entrypoint") or ent
            if d.get("type") != "assistant":
                continue
            m = d.get("message") or {}
            u = m.get("usage")
            mid = m.get("id")
            if not u or mid in vistos:  # a mesma resposta aparece em várias linhas
                continue
            vistos.add(mid); pedidos += 1
            modelo = m.get("model") or modelo
            cc = u.get("cache_creation") or {}
            g1h = cc.get("ephemeral_1h_input_tokens", 0) or 0
            g5m = cc.get("ephemeral_5m_input_tokens", 0) or 0
            if not cc:
                g5m = u.get("cache_creation_input_tokens", 0) or 0
            t["entrada"] += u.get("input_tokens", 0) or 0
            t["grava1h"] += g1h; t["grava5m"] += g5m
            t["le"] += u.get("cache_read_input_tokens", 0) or 0
            t["saida"] += u.get("output_tokens", 0) or 0
    t["pedidos"] = pedidos
    t["equiv"] = sum(t[k] * p for k, p in PESO.items())
    return t, ent, modelo


def nome_projeto(pasta):
    prefixo = os.path.expanduser("~/projetos/").replace("/", "-")
    n = os.path.basename(pasta).replace(prefixo, "")
    if n.startswith("output-explica"):
        return "output-explica-*"
    if n.startswith("output"):
        return "output-*"
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dias", type=float, default=7)
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--json")
    ap.add_argument("--sessao")
    a = ap.parse_args()

    if a.sessao:
        t, ent, modelo = soma_sessao(a.sessao)
        print(json.dumps({"entrypoint": ent, "modelo": modelo, **t}, ensure_ascii=False))
        return

    corte = time.time() - a.dias * 86400
    grupos = collections.defaultdict(collections.Counter)
    total = collections.Counter()
    for base in BASES:
        for f in glob.glob(os.path.expanduser(base) + "/*/*.jsonl"):
            if os.path.getmtime(f) < corte:
                continue
            t, ent, _ = soma_sessao(f)
            if not t["pedidos"]:
                continue
            g = grupos[(nome_projeto(os.path.dirname(f)), "rotina" if ent == "sdk-cli" else "terminal")]
            g.update(t); g["sessoes"] += 1
            total.update(t); total["sessoes"] += 1
            total["sessoes_" + ("rotina" if ent == "sdk-cli" else "terminal")] += 1

    linhas = sorted(grupos.items(), key=lambda kv: -kv[1]["equiv"])
    print(f"Últimos {a.dias:g} dias — {total['sessoes']} sessões "
          f"({total['sessoes_rotina']} rotina, {total['sessoes_terminal']} terminal), "
          f"{total['pedidos']} pedidos, equivalente {total['equiv']/1e6:.1f} mi")
    print(f"{'projeto':32} {'tipo':8} {'sessões':>7} {'equiv mi':>9} {'%':>5} "
          f"{'grava/sessão':>12} {'abertura %':>10}")
    for (proj, tipo), g in linhas[: a.top]:
        grava = g["grava1h"] * 2 + g["grava5m"] * 1.25
        print(f"{proj[:32]:32} {tipo:8} {g['sessoes']:7} {g['equiv']/1e6:9.1f} "
              f"{100*g['equiv']/total['equiv']:5.1f} {int((g['grava1h']+g['grava5m'])/g['sessoes']):12} "
              f"{100*grava/g['equiv']:10.0f}")
    if a.json:
        out = {"dias": a.dias, "total": dict(total),
               "grupos": [{"projeto": p, "tipo": ti, **dict(g)} for (p, ti), g in linhas]}
        json.dump(out, open(a.json, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
