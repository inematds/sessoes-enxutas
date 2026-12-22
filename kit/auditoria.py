#!/usr/bin/env python3
"""Auditoria semanal das sessões (kit 1 do sessoes-enxutas). Só lê e relata; não muda nada.

O que mede, por conta do Claude Code (pasta de configuração) e no Codex:
  - limite da assinatura (`claude -p "/usage"`, comando local, sem conversa com o modelo);
  - carga fixa: tokens de entrada de uma sessão nova com pedido de uma linha (1 chamada curta por conta, opcional);
  - peso das regras (CLAUDE.md / AGENTS.md), número de skills globais e de hooks por evento;
  - sessões abertas nos últimos 7 dias (arquivos .jsonl da conta), separando rotina (sdk-cli) e terminal (cli).
Compara com a auditoria anterior e aponta o que cresceu.

Uso:
  python3 kit/auditoria.py                       # contas ~/.claude e ~/.claude-*, sem a chamada de carga
  python3 kit/auditoria.py --carga               # mede a carga fixa (1 chamada curta por conta)
  python3 kit/auditoria.py --contas ~/.claude-x --saida auditorias/
Sempre pela assinatura: tira ANTHROPIC_API_KEY do ambiente das chamadas.
"""
import argparse, glob, json, os, re, subprocess, tempfile, time
from datetime import datetime
from pathlib import Path

H = Path.home()


def env_conta(conta):
    e = dict(os.environ, CLAUDE_CONFIG_DIR=str(conta))
    e.pop("ANTHROPIC_API_KEY", None)
    return e


def usage(conta):
    with tempfile.TemporaryDirectory() as d:
        try:
            r = subprocess.run(["claude", "-p", "/usage", "--setting-sources", "project,local"], cwd=d,
                               env=env_conta(conta), capture_output=True, text=True, timeout=90)
        except Exception as ex:
            return {"erro": str(ex)[:200]}
    t = r.stdout
    out = {"texto": t.strip()}
    for chave, rx in (("sessao_pct", r"Current session:\s*(\d+)%"), ("semana_pct", r"Current week \(all models\):\s*(\d+)%")):
        m = re.search(rx, t)
        if m:
            out[chave] = int(m.group(1))
    m = re.search(r"Last 7d[^\n]*?(\d+)\s+sessions", t)
    if m:
        out["sessoes_7d_maquina"] = int(m.group(1))
    out["dicas_7d"] = re.findall(r"^\s+(\d+)%\s+(.+)$", t.split("Last 7d", 1)[-1], re.M)[:6]
    return out


def carga(conta):
    with tempfile.TemporaryDirectory() as d:
        try:
            r = subprocess.run(["claude", "-p", "--model", os.environ.get("INEMA_CLAUDE_MENOR", "claude-sonnet-5-6"), "--output-format", "json"],
                               input="Responda só: ok", cwd=d, env=env_conta(conta), capture_output=True, text=True,
                               timeout=180)
            u = json.loads(r.stdout)["usage"]
            return u["cache_creation_input_tokens"] + u["cache_read_input_tokens"] + u["input_tokens"]
        except Exception as ex:
            return {"erro": str(ex)[:200]}


def tamanho(p):
    p = Path(p)
    return p.stat().st_size if p.exists() else 0


def hooks(conta):
    try:
        s = json.load(open(Path(conta) / "settings.json"))
    except Exception:
        return {}
    return {ev: sum(len(h.get("hooks", [])) for h in lista) for ev, lista in s.get("hooks", {}).items()}


def plugins(conta):
    try:
        s = json.load(open(Path(conta) / "settings.json"))
        return sorted(k for k, v in s.get("enabledPlugins", {}).items() if v)
    except Exception:
        return []


def sessoes_7d(conta):
    limite = time.time() - 7 * 86400
    rot = term = 0
    for f in glob.glob(str(Path(conta) / "projects" / "*" / "*.jsonl")):
        if "-bancada-se" in f:  # sessões de teste da bancada A/B não contam
            continue
        try:
            if os.path.getmtime(f) < limite:
                continue
            ent = None
            with open(f, errors="ignore") as fh:
                for i, linha in enumerate(fh):
                    if '"entrypoint"' in linha:
                        m = re.search(r'"entrypoint"\s*:\s*"([^"]+)"', linha)
                        ent = m.group(1) if m else None
                        break
                    if i > 200:
                        break
            if ent == "sdk-cli":
                rot += 1
            elif ent:
                term += 1
        except OSError:
            pass
    return {"rotina": rot, "terminal": term}


_vistos = {}


def _uma_vez(chave, f):
    """Contas que compartilham arquivos por link simbólico não são contadas duas vezes."""
    if chave not in _vistos:
        _vistos[chave] = f()
        return _vistos[chave]
    return {"igual_a_outra_conta": True}


def auditar_conta(conta, com_carga):
    conta = Path(conta).expanduser()
    skills = [p.name for p in (conta / "skills").glob("*") if (p / "SKILL.md").exists()]
    out = {
        "conta": str(conta).replace(str(H), "~"),
        "claude_md_bytes": tamanho(conta / "CLAUDE.md"),
        "skills_globais": len(skills),
        "hooks_por_evento": hooks(conta),
        "plugins": plugins(conta),
        "sessoes_7d": _uma_vez(("proj", os.path.realpath(conta / "projects")), lambda: sessoes_7d(conta)),
        "usage": usage(conta),
    }
    if com_carga:
        out["carga_tokens"] = carga(conta)
    return out


def auditar_codex():
    base = H / ".codex"
    if not base.exists():
        return None
    skills = [p for p in (H / ".agents" / "skills").glob("*") if (p / "SKILL.md").exists()] if (H / ".agents" / "skills").exists() else []
    return {"agents_md_bytes": tamanho(base / "AGENTS.md"), "skills_globais": len(skills)}


def comparar(atual, anterior):
    avisos = []
    ant = {c["conta"]: c for c in anterior.get("contas", [])}
    for c in atual["contas"]:
        a = ant.get(c["conta"])
        if not a:
            continue
        for k, nome in (("claude_md_bytes", "CLAUDE.md (bytes)"), ("skills_globais", "skills globais")):
            if c[k] > a[k]:
                avisos.append(f"{c['conta']}: {nome} cresceu {a[k]} → {c[k]}")
        if sum(c["hooks_por_evento"].values()) > sum(a["hooks_por_evento"].values()):
            avisos.append(f"{c['conta']}: hooks cresceram {sum(a['hooks_por_evento'].values())} → {sum(c['hooks_por_evento'].values())}")
        if set(c["plugins"]) - set(a["plugins"]):
            avisos.append(f"{c['conta']}: plugins novos {sorted(set(c['plugins']) - set(a['plugins']))}")
        ca, cb = a.get("carga_tokens"), c.get("carga_tokens")
        if isinstance(ca, int) and isinstance(cb, int) and cb > ca * 1.05:
            avisos.append(f"{c['conta']}: carga de sessão nova cresceu {ca} → {cb} tokens")
        ra, rb = a["sessoes_7d"].get("rotina", 0), c["sessoes_7d"].get("rotina", 0)
        if rb > ra * 1.2 and rb - ra > 50:
            avisos.append(f"{c['conta']}: sessões de rotina em 7 dias subiram {ra} → {rb}")
    ca, cb = (anterior.get("codex") or {}), (atual.get("codex") or {})
    for k, nome in (("agents_md_bytes", "AGENTS.md do Codex (bytes)"), ("skills_globais", "skills globais do Codex")):
        if cb.get(k, 0) > ca.get(k, 0) and ca:
            avisos.append(f"Codex: {nome} cresceu {ca[k]} → {cb[k]}")
    return avisos


def _sess(c):
    s = c["sessoes_7d"]
    return "mesmas da conta acima" if s.get("igual_a_outra_conta") else f"{s['rotina']}/{s['terminal']}"


def relatorio_md(r):
    L = [f"# Auditoria de sessões — {r['quando']}", ""]
    L += ["| Conta | Semana | 5 h | CLAUDE.md | Skills globais | Hooks | Plugins | Sessões 7d (rotina/terminal) | Carga |",
          "|---|---|---|---|---|---|---|---|---|"]
    for c in r["contas"]:
        u = c["usage"]
        L.append(f"| {c['conta']} | {u.get('semana_pct', '—')}% | {u.get('sessao_pct', '—')}% | "
                 f"{c['claude_md_bytes'] // 1024} KB | {c['skills_globais']} | {sum(c['hooks_por_evento'].values())} | "
                 f"{len(c['plugins'])} | {_sess(c)} | "
                 f"{c.get('carga_tokens', '—')} |")
    if r.get("codex"):
        L += ["", f"Codex: AGENTS.md {r['codex']['agents_md_bytes'] // 1024} KB, {r['codex']['skills_globais']} skills globais."]
    dicas = next((c["usage"].get("dicas_7d") for c in r["contas"] if c["usage"].get("dicas_7d")), None)
    if dicas:
        L += ["", "## O que o /usage aponta (7 dias, máquina inteira)", ""] + [f"- {p}% — {t}" for p, t in dicas]
    L += ["", "## O que cresceu desde a última auditoria", ""]
    L += [f"- {a}" for a in r["avisos"]] or ["- nada"]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--contas", nargs="*", help="pastas de configuração do Claude Code (padrão: ~/.claude e ~/.claude-*)")
    ap.add_argument("--carga", action="store_true", help="mede a carga fixa (1 chamada curta por conta)")
    ap.add_argument("--saida", default="auditorias", help="pasta dos relatórios")
    a = ap.parse_args()
    contas = a.contas or sorted(p for p in glob.glob(str(H / ".claude")) + glob.glob(str(H / ".claude-*"))
                                if Path(p, "settings.json").exists() and (Path(p, "skills").exists() or Path(p, "CLAUDE.md").exists()))
    r = {"quando": datetime.now().strftime("%Y-%m-%d %H:%M"),
         "contas": [auditar_conta(c, a.carga) for c in contas], "codex": auditar_codex()}
    saida = Path(a.saida)
    saida.mkdir(parents=True, exist_ok=True)
    anteriores = sorted(saida.glob("auditoria-*.json"))
    r["avisos"] = comparar(r, json.load(open(anteriores[-1]))) if anteriores else []
    nome = "auditoria-" + datetime.now().strftime("%Y%m%d-%H%M")
    json.dump(r, open(saida / f"{nome}.json", "w"), ensure_ascii=False, indent=1)
    md = relatorio_md(r)
    open(saida / f"{nome}.md", "w").write(md)
    print(md)


if __name__ == "__main__":
    main()
