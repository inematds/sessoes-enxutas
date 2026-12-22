#!/usr/bin/env python3
"""repetir.py — repete os 3 cenários que importam (A hoje, G lote, K base+forks) com TEXTOS NOVOS,
como na produção (todo texto é inédito). Grava em ../medicoes/repeticoes.json (acumula rodadas).
Uso: python3 repetir.py [--rodadas 2]"""
import argparse, json, os, subprocess, tempfile, time, uuid, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import testar as T
C, M = os.environ.get("CLAUDE_CONFIG_DIR", "~/.claude"), os.environ.get("TESTE_MODELO") or os.environ.get("INEMA_CLAUDE_MENOR", "claude-sonnet-5-6")
ENV = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "ANTHROPIC_API_KEY")}
ENV["CLAUDE_CONFIG_DIR"] = os.path.expanduser(C)

def run(pedido, pasta, extra=()):
    cmd = ["claude", "-p", "--model", M, "--tools", "", "--output-format", "json"] + list(extra)
    d = json.loads(subprocess.run(cmd, input=pedido, capture_output=True, text=True, cwd=pasta, env=ENV, timeout=180).stdout)
    return d

def rodada():
    sufixo = uuid.uuid4().hex[:6]
    titulos = [f"{t} (edição {sufixo}-{i})" for i, t in enumerate(T.TITULOS)]
    r = {"sufixo": sufixo}
    # A: hoje
    r["A_hoje"] = round(sum(run(T.PEDIDO_1.format(t=t), tempfile.mkdtemp(prefix="se-"), ["--no-session-persistence"])["total_cost_usd"] for t in titulos), 4)
    # G: lote (confere 5 linhas)
    d = run(T.PEDIDO_LOTE.format(ts="\n".join(titulos)), tempfile.mkdtemp(prefix="se-"), ["--no-session-persistence"])
    linhas = [l for l in d["result"].strip().splitlines() if l.strip()]
    r["G_lote"] = round(d["total_cost_usd"], 4); r["G_linhas_ok"] = len(linhas) == 5
    r["G_resposta"] = d["result"]
    # K: base + forks
    pasta = tempfile.mkdtemp(prefix="se-")
    b = run("Você vai receber, em mensagens separadas, títulos em português do Brasil para traduzir para o inglês. "
            "Para cada um, responda só a tradução. Agora responda apenas: pronto.", pasta)
    custo = b["total_cost_usd"]
    for t in titulos:
        f = run(t, pasta, ["--resume", b["session_id"], "--fork-session"])
        custo += f["total_cost_usd"] - b["total_cost_usd"]
    r["K_base_forks"] = round(custo, 4)
    return r

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--rodadas", type=int, default=2); a = ap.parse_args()
    arq = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "medicoes", "repeticoes.json")
    dados = json.load(open(arq)) if os.path.exists(arq) else []
    for _ in range(a.rodadas):
        r = rodada(); r["quando"] = time.strftime("%Y-%m-%d %H:%M"); dados.append(r)
        print({k: v for k, v in r.items() if k != "G_resposta"}, flush=True)
        json.dump(dados, open(arq, "w"), ensure_ascii=False, indent=1)
