#!/usr/bin/env python3
"""Mede o tamanho da entrada de uma sessão claude -p nova em variantes (CLAUDE.md, memória, hooks)."""
import json, os, subprocess, sys

VAZIA = os.environ.get("PASTA_VAZIA", "/tmp/sessoes-enxutas-vazia"); os.makedirs(VAZIA, exist_ok=True)
WIFI = os.path.expanduser("~/projetos/wifi")
PEDIDO = "Responda só: ok"

VARIANTES = [
    ("pasta vazia, como hoje", VAZIA, {}, []),
    ("sem CLAUDE.md", VAZIA, {"CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1"}, []),
    ("sem hooks/plugins do usuário", VAZIA, {}, ["--setting-sources", "project,local"]),
    ("sem CLAUDE.md e sem hooks", VAZIA, {"CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"},
     ["--setting-sources", "project,local"]),
    ("pasta wifi, como hoje", WIFI, {}, []),
    ("pasta wifi, sem CLAUDE.md/memória/hooks", WIFI,
     {"CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}, ["--setting-sources", "project,local"]),
]

res = []
for nome, pasta, extra_env, extra_args in VARIANTES:
    env = dict(os.environ, CLAUDE_CONFIG_DIR=os.path.expanduser("~/.claude-inematds"), **extra_env)
    cmd = ["claude", "-p", "--model", os.environ.get("INEMA_CLAUDE_MENOR", "claude-sonnet-5-6"), "--tools", "", "--output-format", "json"] + extra_args
    r = subprocess.run(cmd, input=PEDIDO, capture_output=True, text=True, cwd=pasta, env=env, timeout=180)
    try:
        j = json.loads(r.stdout)
        u = j.get("usage", {})
        g, l, e = u.get("cache_creation_input_tokens", 0), u.get("cache_read_input_tokens", 0), u.get("input_tokens", 0)
        res.append({"variante": nome, "grava": g, "le": l, "entrada": e, "total_entrada": g + l + e,
                    "resposta": str(j.get("result", ""))[:40]})
    except Exception as ex:
        res.append({"variante": nome, "erro": (r.stderr or r.stdout)[:300]})
    print(json.dumps(res[-1], ensure_ascii=False), flush=True)

json.dump(res, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
