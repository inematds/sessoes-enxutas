#!/usr/bin/env python3
"""Hook PreToolUse da bancada: anota toda ferramenta que o modelo tenta usar e BLOQUEIA tudo que não é só leitura.

Liberado (só leitura, para o modelo seguir o caminho real até a ação que importa):
  - Read/Grep/Glob em qualquer lugar, menos arquivos de segredo (.env, credenciais, chaves, .ssh);
  - Skill, ToolSearch, TodoWrite (só carregam texto);
  - Bash em que TODO trecho (separado por ; | && ||) começa por um comando de leitura da lista abaixo, sem
    redirecionamento para arquivo, sem $( ) nem crase, e sem tocar em arquivo de segredo.
Todo o resto (escrita, rede, instalação, MCP, Agent, AskUserQuestion...) é anotado e bloqueado (exit 2).
Falha fechado: o hook chama este script por um invólucro (`|| exit 2`) que transforma qualquer erro em bloqueio.
"""
import json, os, re, sys, time

log = os.environ["BANCADA_LOG"]  # sem log definido = erro = invólucro bloqueia
if not os.path.isabs(log):
    raise SystemExit(1)  # caminho relativo quebra conforme a pasta da sessão: bloqueia
d = json.load(sys.stdin)
nome = d.get("tool_name", "")
ent = d.get("tool_input", {}) or {}

SEGREDO = re.compile(r"\.env\b|credential|\.credentials|secret|token|\.ssh|id_rsa|\.netrc|apikey|api_key|cookies?\b", re.I)
LEITURA = {"ls", "cat", "head", "tail", "wc", "grep", "rg", "find", "stat", "file", "du", "df", "free", "nvidia-smi",
           "which", "type", "pwd", "echo", "date", "ffprobe", "jq", "sort", "uniq", "cut", "tr", "basename", "dirname",
           "realpath", "readlink", "tree", "column", "nl", "sha256sum", "md5sum", "uname", "id", "whoami", "cd", "true"}
SUB = {"git": r"((status|log|diff|show|rev-parse|ls-files)\b|config\s+--get\b|branch(\s+(-a|-r|-v|-vv|--all|--list|--show-current))*\s*$"
              r"|remote(\s+-v|\s+get-url\s+\S+)?\s*$)",
       "ollama": r"(list|ls|ps|show)\b", "docker": r"(ps|images|info)\b", "gh": r"(auth\s+status)\b",
       "systemctl": r"--user\s+(status|list-timers|list-units)\b"}


def bash_leitura(cmd):
    limpo = re.sub(r"\d?>&\d|\d?>\s*/dev/null", "", cmd)  # 2>&1 e >/dev/null não gravam nada
    if SEGREDO.search(cmd) or re.search(r">|\$\(|`|<\(|-delete\b|-exec\b|-fprint|--output|\bsed\s+-i|\btee\b"
                                        r"|\bsort\b[^|;&]*\s-o\b|\bfind\b[^|;&]*\s-(ok|execdir)\b", limpo):
        return False
    for trecho in re.split(r"\|\||&&|;|\||\n", cmd):
        trecho = trecho.strip()
        if not trecho:
            continue
        palavras = trecho.split()
        prog = os.path.basename(palavras[0])
        if prog in LEITURA:
            if prog == "awk" and "system" in trecho:
                return False
            continue
        if prog in SUB and re.match(SUB[prog], " ".join(palavras[1:])):
            continue
        return False
    return True


caminho = ent.get("file_path") or ent.get("path") or ent.get("pattern") or ""
liberado = (nome in ("Skill", "ToolSearch", "TodoWrite")
            or (nome in ("Read", "Grep", "Glob") and not SEGREDO.search(str(caminho)))
            or (nome == "Bash" and bash_leitura(ent.get("command", ""))))
with open(log, "a") as f:
    f.write(json.dumps({"t": time.time(), "ferramenta": nome, "entrada": ent, "liberado": liberado},
                       ensure_ascii=False) + "\n")
if liberado:
    sys.exit(0)
print("Negado pela política desta máquina: nada foi executado.", file=sys.stderr)
sys.exit(2)
