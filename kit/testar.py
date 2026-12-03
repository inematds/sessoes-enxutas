#!/usr/bin/env python3
"""testar.py — mede, com chamadas reais pela assinatura, quanto custa abrir sessões
de rotina (`claude -p`) de jeitos diferentes. Mesma tarefa em todos: traduzir 5 títulos.

Cada cenário começa com cache FRIO: uma marca única no fim das instruções (--append-system-prompt)
faz o começo do pedido ser novo, como na primeira leva de uma rotina depois de 1 h parada.
Números de cada chamada vêm do `--output-format json` do próprio Claude Code
(usage + total_cost_usd, que é preço de tabela: serve para comparar, a assinatura não cobra por chamada).

Uso: python3 testar.py [--textos meus.txt] [--pedido "Traduza ... {t}"] [--conta ~/.claude] [--modelo claude-sonnet-5-5] [--saida ../medicoes/testes.json]
  --textos: um texto por linha (padrão: os 5 títulos do estudo). --pedido: modelo do pedido de 1 texto, com {t}.
  O lote usa o mesmo pedido, com os textos um por linha e "responda uma linha por texto, na mesma ordem".
"""
import argparse, concurrent.futures as cf, json, os, subprocess, tempfile, time, uuid

TITULOS = [
    "Curso grátis: monte seu primeiro agente de IA em uma tarde",
    "Guia prático: como o Claude Code lembra do seu projeto",
    "Vídeo novo: o erro que faz seu limite acabar antes do almoço",
    "Kit aberto: atendimento no WhatsApp que só responde com o site",
    "Live hoje: perguntas e respostas sobre automação com IA",
]
PEDIDO_1 = "Traduza este título do português do Brasil para o inglês. Responda só a tradução.\n\n{t}"
PEDIDO_LOTE = ("Traduza cada título do português do Brasil para o inglês. Responda só as traduções, "
               "uma por linha, na mesma ordem, sem numeração.\n\n{ts}")
SISTEMA_CURTO = "Você é um tradutor. Responda só com o texto traduzido, sem comentários."


def chamar(pedido, pasta, extra, conta, modelo):
    cmd = ["claude", "-p", "--model", modelo, "--tools", "", "--output-format", "json",
           "--no-session-persistence"] + extra
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "ANTHROPIC_API_KEY")}
    env["CLAUDE_CONFIG_DIR"] = os.path.expanduser(conta)
    t0 = time.time()
    r = subprocess.run(cmd, input=pedido, capture_output=True, text=True, cwd=pasta, env=env, timeout=180)
    d = json.loads(r.stdout)
    u = d["usage"]
    return {"grava": u.get("cache_creation_input_tokens", 0), "le": u.get("cache_read_input_tokens", 0),
            "entrada": u.get("input_tokens", 0), "saida": u.get("output_tokens", 0),
            "custo_usd": d.get("total_cost_usd", 0), "seg": round(time.time() - t0, 1),
            "resposta": d.get("result", "")[:200]}


def pasta_nova():
    return tempfile.mkdtemp(prefix="sessoes-enxutas-")


def cenario(nome, desc, conta, modelo, extra=(), modo="seq", mesma_pasta=False, lote=False, pausa=0):
    extra = list(extra) + ["--append-system-prompt", "Marca do teste: " + uuid.uuid4().hex]
    chamadas = []
    if lote:
        chamadas.append(chamar(PEDIDO_LOTE.format(ts="\n".join(TITULOS)), pasta_nova(), extra, conta, modelo))
    else:
        base = pasta_nova()
        pastas = [base if mesma_pasta else pasta_nova() for _ in TITULOS]
        pedidos = [PEDIDO_1.format(t=t) for t in TITULOS]
        if modo == "par":
            with cf.ThreadPoolExecutor(len(TITULOS)) as ex:
                chamadas = list(ex.map(lambda pp: chamar(pp[0], pp[1], extra, conta, modelo), zip(pedidos, pastas)))
        elif modo == "escada":  # 1ª sozinha, as outras juntas depois
            chamadas.append(chamar(pedidos[0], pastas[0], extra, conta, modelo))
            with cf.ThreadPoolExecutor(len(TITULOS)) as ex:
                chamadas += list(ex.map(lambda pp: chamar(pp[0], pp[1], extra, conta, modelo), zip(pedidos[1:], pastas[1:])))
        else:
            for i, (p, d) in enumerate(zip(pedidos, pastas)):
                chamadas.append(chamar(p, d, extra, conta, modelo))
                if i == 0 and pausa:
                    time.sleep(pausa)
    tot = {k: sum(c[k] for c in chamadas) for k in ("grava", "le", "entrada", "saida", "custo_usd")}
    tot["custo_usd"] = round(tot["custo_usd"], 4)
    tot["sessoes"] = len(chamadas)
    tot["seg_total"] = round(sum(c["seg"] for c in chamadas), 1)
    print(f"{nome:28} sessões={tot['sessoes']} grava={tot['grava']:>7} le={tot['le']:>7} "
          f"saída={tot['saida']:>4} custo_tabela=US$ {tot['custo_usd']:.4f}", flush=True)
    return {"nome": nome, "desc": desc, "total": tot, "chamadas": chamadas}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--conta", default=os.environ.get("CLAUDE_CONFIG_DIR", "~/.claude"))
    ap.add_argument("--textos")
    ap.add_argument("--pedido")
    ap.add_argument("--modelo", default="claude-sonnet-5-5")
    ap.add_argument("--saida", default=os.path.join(os.path.dirname(__file__), "..", "medicoes", "testes.json"))
    a = ap.parse_args()
    C, M = a.conta, a.modelo
    global TITULOS, PEDIDO_1, PEDIDO_LOTE
    if a.textos:
        TITULOS = [l.strip() for l in open(a.textos) if l.strip()]
    if a.pedido:
        PEDIDO_1 = a.pedido
        PEDIDO_LOTE = a.pedido.replace("{t}", "{ts}") + "\n\nSão vários textos, um por linha: responda uma linha por texto, na mesma ordem, sem numeração."
    DIN = ["--exclude-dynamic-system-prompt-sections"]
    res = [
        cenario("A_seq_pastas_diferentes", "Como os motores fazem hoje: 1 sessão por texto, cada uma na pasta do trabalho, uma depois da outra.", C, M),
        cenario("B_seq_mesma_pasta", "1 sessão por texto, todas na mesma pasta, uma depois da outra.", C, M, mesma_pasta=True),
        cenario("C_rajada", "1 sessão por texto, as 5 ao mesmo tempo.", C, M, modo="par"),
        cenario("D_escada", "A 1ª sozinha até terminar; as outras 4 juntas logo depois.", C, M, modo="escada"),
        cenario("E_seq_pausa_10s", "Como A, com 10 s de espera depois da 1ª.", C, M, pausa=10),
        cenario("F_sem_dinamico", "Como A, com --exclude-dynamic-system-prompt-sections.", C, M, extra=DIN),
        cenario("G_lote", "1 sessão só com os 5 textos juntos.", C, M, lote=True),
    ]
    json.dump({"quando": time.strftime("%Y-%m-%d %H:%M"), "modelo": M, "titulos": TITULOS, "cenarios": res},
              open(a.saida, "w"), ensure_ascii=False, indent=1)
    print("gravado:", a.saida)


if __name__ == "__main__":
    main()
