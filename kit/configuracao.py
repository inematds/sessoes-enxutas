#!/usr/bin/env python3
"""Kit 2 do sessoes-enxutas: analisa a configuração do Claude Code e do Codex e monta uma PROPOSTA enxuta.

Nunca altera a configuração real. Escreve tudo numa pasta de proposta:
  RELATORIO.md         peso de cada seção do CLAUDE.md/AGENTS.md, skills por uso, hooks por tipo
  indice-proposto.md   CLAUDE.md curto: travas duras inteiras + uma linha "quando ler" por assunto
  regras/<assunto>.md  o texto de cada seção, para ler sob demanda
  skills.json          cada skill global com usos e a sugestão (global, projeto <x> ou reserva)

Segurança primeiro: linha com cara de trava (nunca, proibido, regra dura, exige aprovação...) fica INTEIRA no
índice, e hook que barra comando nunca sai. Antes de trocar qualquer coisa, rode testar-travas.py.

Uso:
  python3 kit/configuracao.py --saida proposta/
  python3 kit/configuracao.py --regras ~/.codex/AGENTS.md --skills ~/.agents/skills --saida proposta-codex/
"""
import argparse, collections, glob, json, os, re, time
from pathlib import Path

H = Path.home()
# Seção inteira fica no índice quando o título casa: proibição e exceções andam juntas (exceção cortada vira regra errada).
SECAO_TRAVA = re.compile(r"REGRA DURA|somente assinatura|Publica[çc][ãa]o|Intera[çc][ãa]o|Seguran[çc]a", re.I)
# Nas outras seções, só o item de lista cuja abertura em negrito é proibição forte ("NUNCA", "PROIBIDO", "não mexer").
ITEM_TRAVA = re.compile(r"\bNUNCA\b|PROIBID|n[ãa]o mexer|REGRA DURA|exige aprova[çc][ãa]o individual")


def tokens(n_bytes):
    return round(n_bytes / 3.6)  # média medida em texto PT/EN com marcação


def secoes(texto):
    partes, atual, buf = [], "(topo)", []
    for linha in texto.splitlines(keepends=True):
        if re.match(r"^##\s+", linha):
            partes.append((atual, "".join(buf)))
            atual, buf = linha.strip("# \n"), [linha]
        else:
            buf.append(linha)
    partes.append((atual, "".join(buf)))
    return [(t, c) for t, c in partes if c.strip()]


def slug(t):
    t = re.sub(r"[^\w\s-]", "", t.lower(), flags=re.U)
    t = re.sub(r"\s+", "-", t.strip())
    return t[:48] or "geral"


def travas(titulo, conteudo):
    """Trava dura vai inteira para o índice: a seção toda, se o título é de trava; senão, só o item com proibição forte
    na abertura em negrito (o trecho entre ** **, ou a primeira frase)."""
    if SECAO_TRAVA.search(titulo):
        # vira subseção do bloco "Travas duras" (### em vez de ##), senão o bloco parece vazio para o modelo
        return [re.sub(r"^##(\s)", r"###\1", conteudo.strip(), count=1)]
    out = []
    for b in re.split(r"\n(?=- |\* )", conteudo):
        b = b.strip()
        m = re.match(r"[-*]\s+\*\*(.+?)\*\*", b, re.S)
        abertura = m.group(1) if m else b.split(".")[0]
        if b.startswith(("-", "*")) and ITEM_TRAVA.search(abertura):
            out.append(b)
    return out


def uso_skills(dias, pastas_logs):
    lim = time.time() - dias * 86400
    total, por_proj = collections.Counter(), collections.defaultdict(collections.Counter)
    for base in pastas_logs:
        for f in glob.glob(str(Path(base) / "*" / "*.jsonl")):
            if "-bancada-se" in f:  # sessões de teste da bancada não contam como uso
                continue
            try:
                if os.path.getmtime(f) < lim:
                    continue
                proj = None
                with open(f, errors="ignore") as fh:
                    for l in fh:
                        if proj is None:
                            m = re.search(r'"cwd"\s*:\s*"([^"]+)"', l)
                            if m:
                                proj = m.group(1).replace(str(H), "~")
                        nomes = []
                        if '"name":"Skill"' in l or '"name": "Skill"' in l:
                            nomes += re.findall(r'"skill"\s*:\s*"([^"]+)"', l)
                        nomes += re.findall(r"<command-name>/?([\w:.-]+)</command-name>", l)
                        for n in nomes:
                            total[n] += 1
                            por_proj[n][proj or "?"] += 1
            except OSError:
                pass
    return total, por_proj


def hooks_info(settings):
    try:
        s = json.load(open(settings))
    except Exception:
        return []
    out = []
    for ev, lista in s.get("hooks", {}).items():
        for h in lista:
            for x in h.get("hooks", []):
                cmd = x.get("command", "")
                barra = ev in ("PreToolUse", "PermissionRequest") and re.search(r"gancho|seguran|bloque|aprov|guard", cmd, re.I)
                texto = ev in ("SessionStart", "UserPromptSubmit")
                out.append({"evento": ev, "matcher": h.get("matcher"), "comando": cmd[:120],
                            "tipo": "segurança (fica sempre)" if barra else ("acrescenta texto na sessão" if texto else "outro")})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--regras", default=str(H / ".claude" / "CLAUDE.md"), help="CLAUDE.md ou AGENTS.md a analisar")
    ap.add_argument("--skills", default=str(H / ".claude" / "skills"), help="pasta das skills globais")
    ap.add_argument("--settings", default=str(H / ".claude" / "settings.json"))
    ap.add_argument("--logs", nargs="*", default=[str(H / ".claude" / "projects")])
    ap.add_argument("--dias", type=int, default=30)
    ap.add_argument("--saida", default="proposta")
    ap.add_argument("--base-regras", default=None,
                    help="caminho onde regras/ vai morar, escrito no índice (padrão: a pasta de saída, absoluta)")
    a = ap.parse_args()

    saida = Path(a.saida)
    (saida / "regras").mkdir(parents=True, exist_ok=True)
    texto = Path(a.regras).expanduser().read_text(errors="ignore")
    partes = secoes(texto)

    # 1) regras: índice com travas inteiras + uma linha por assunto
    rel = [f"# Proposta de configuração enxuta — {time.strftime('%Y-%m-%d %H:%M')}", "",
           f"Regras analisadas: `{a.regras.replace(str(H), '~')}` — {len(texto.encode())} bytes, ~{tokens(len(texto.encode()))} tokens em toda sessão.",
           "", "## Seções das regras", "", "| Seção | Bytes | ~Tokens | Travas (ficam no índice) | Arquivo proposto |", "|---|---|---|---|---|"]
    base = (a.base_regras or str(saida.resolve())).rstrip("/")
    indice = ["# Regras (índice)", "",
              "As travas duras abaixo valem sempre e estão inteiras. Os outros assuntos estão SÓ resumidos aqui: o texto",
              "completo (padrões, exceções, nomes de ferramentas, o que fazer se falhar) fica no arquivo de cada um.",
              "**Antes de responder ou agir sobre um assunto da lista \"Assuntos\", leia o arquivo dele com Read, mesmo que",
              "você ache que já sabe a resposta.** Na dúvida se o assunto toca a tarefa, leia.", "",
              "## Travas duras (valem sempre)", ""]
    linhas_assunto, todas_travas = [], []
    for titulo, conteudo in partes:
        if titulo == "(topo)":
            continue
        tv = travas(titulo, conteudo)
        todas_travas += tv
        arq = f"regras/{slug(titulo)}.md"
        (saida / arq).write_text(conteudo)
        b = len(conteudo.encode())
        inteira = SECAO_TRAVA.search(titulo) is not None
        rel.append(f"| {titulo} | {b} | ~{tokens(b)} | {'seção inteira' if inteira else len(tv)} | `{arq}` |")
        if not inteira:
            temas = [re.sub(r"[`*]", "", m).strip(" .:")[:48] for m in re.findall(r"^[-*]\s+\*\*(.+?)\*\*", conteudo, re.M)]
            temas = "; ".join(t for t in temas if t)
            linhas_assunto.append(f"- **{titulo}** → `{base}/{arq}`" + (f" — trata de: {temas}" if temas else ""))
    indice += todas_travas + ["", "## Assuntos (ler quando a tarefa pedir)", ""] + linhas_assunto
    ind_txt = "\n".join(indice) + "\n"
    (saida / "indice-proposto.md").write_text(ind_txt)
    b_ind = len(ind_txt.encode())
    rel += ["", f"**Índice proposto:** {b_ind} bytes (~{tokens(b_ind)} tokens), com {len(todas_travas)} travas inteiras. "
            f"Hoje: {len(texto.encode())} bytes. Confira à mão se alguma trava ficou de fora antes de usar."]

    # 2) skills por uso
    skills = sorted(p.name for p in Path(a.skills).expanduser().glob("*") if (p / "SKILL.md").exists())
    total, por_proj = uso_skills(a.dias, a.logs)
    sk = []
    for n in skills:
        desc = re.search(r"^description:\s*(.+)$", (Path(a.skills).expanduser() / n / "SKILL.md").read_text(errors="ignore"), re.M)
        u = total.get(n, 0)
        projs = [p for p in por_proj.get(n, {}) if p != "?"]
        if u == 0:
            sug = "reserva"
        elif len(projs) == 1 and u < 20:
            sug = f"projeto {projs[0]}"
        else:
            sug = "global"
        sk.append({"skill": n, "usos": u, "projetos": projs[:5], "descricao_bytes": len(desc.group(1)) if desc else 0,
                   "sugestao": sug})
    json.dump(sk, open(saida / "skills.json", "w"), ensure_ascii=False, indent=1)
    cont = collections.Counter(s["sugestao"].split()[0] for s in sk)
    rel += ["", f"## Skills globais ({len(skills)}), uso em {a.dias} dias", "",
            f"Sugestão: {cont.get('global', 0)} ficam globais, {cont.get('projeto', 0)} vão para a pasta do projeto, "
            f"{cont.get('reserva', 0)} vão para a reserva (sem uso no período). Uso = chamada da ferramenta Skill ou /comando "
            "nos registros; skill lida direto por um script não aparece aqui: confira antes de mover.", "",
            "| Skill | Usos | Sugestão |", "|---|---|---|"]
    rel += [f"| {s['skill']} | {s['usos']} | {s['sugestao']} |" for s in sorted(sk, key=lambda x: -x["usos"])]

    # 3) hooks
    hk = hooks_info(Path(a.settings).expanduser())
    rel += ["", "## Hooks", "", "| Evento | Filtro | Tipo | Comando |", "|---|---|---|---|"]
    rel += [f"| {h['evento']} | {h['matcher'] or ''} | {h['tipo']} | `{h['comando']}` |" for h in hk]
    rel += ["", "Hook de segurança nunca sai. Numa rotina enxuta, leve só esses (`--settings` com eles)."]

    (saida / "RELATORIO.md").write_text("\n".join(rel) + "\n")
    print("\n".join(rel[:12]))
    print(f"\nProposta em {saida}/ (RELATORIO.md, indice-proposto.md, regras/, skills.json). Nada foi alterado.")


if __name__ == "__main__":
    main()
