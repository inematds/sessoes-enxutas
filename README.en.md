# Lean Sessions

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

[![Lean Sessions](guia/assets/banner-en.jpg)](https://inematds.github.io/sessoes-enxutas/guia/en/)

## What it is

An open INEMA study on why your Claude limit runs out early when you have automated routines (in INEMA's systems, they account for 60% of the week's spending). In routines, each task opens a new Claude Code session, which writes about 21 thousand tokens before it even starts. We measured 4,426 sessions in one week, tested 11 ways of opening them with real tasks, and propose changes backed by numbers: group tasks into a single request (batch) or open a base session and fork from it. It only needs Claude Code on the subscription; nothing uses the API.

## 📖 Guide

Full guide (the study explained, with the numbers): **https://inematds.github.io/sessoes-enxutas/guia/en/**

## To paste into your AI

```
Leia o repositório https://github.com/inematds/sessoes-enxutas (o README e a pasta kit). Rode o medir.py nos registros do meu Claude Code e me diga, em linguagem simples, quais rotinas abrem mais sessões, quanto cada uma gasta e quanto disso é só para abrir a sessão. Depois me diga, para cada rotina, se ela serve para lote (tarefas que não opinam) ou para sessão base com bifurcações (opiniões que precisam ficar independentes), e quanto eu economizaria por semana. Não mude nenhum programa meu antes do meu sim. Com o meu sim: rode o testar.py com textos de uma tarefa minha (opções --textos e --pedido), estime a economia da semana com o gasto que o medir.py mostrou, e mude uma rotina por vez, medindo antes e depois.
```

## The result in one table

Same task (translating 5 titles), Sonnet 5.5, subscription, 12/03/2026, each approach starting with an empty cache. Cost = `total_cost_usd` as reported by Claude Code (list price; the subscription doesn't charge per call).

| Approach (5 texts) | Sessions | Cost (US$) | Vs. today |
|---|---|---|---|
| Today: 1 session per text, different folders | 5 | 0.42 to 0.46 | — |
| Same folder, sequential | 5 | 0.43 | same |
| All at the same time | 5 | 0.54 | 18% worse |
| Staircase (1st alone) | 5 | 0.44 | same |
| 10 s pause after the 1st | 5 | 0.43 | same |
| `--exclude-dynamic-system-prompt-sections` | 5 | 0.44 | same |
| Resume the same session (`--resume`) | 1 | 0.16 | 2.8× less |
| Base + forks (`--resume <base> --fork-session`) | 1 + 5 | 0.10 to 0.17 | 2.6× to 4.6× less |
| Batch (5 texts in one request) | 1 | 0.087 to 0.093 | 4.6× to 5.2× less |

On a single task, also no gain: `--disable-slash-commands` (0.0914 vs. 0.0915) and a one-line `--system-prompt` (0.11).

**The measured cause:** in a new session, the task text comes before a fixed block of ~21 thousand tokens. The same text in another folder writes 3.4 thousand; new text writes ~21 thousand. That's why queueing, staircase and same folder don't help, while batch and forking do (the task comes after the input that's already been written).

## The proposal (INEMA routines, 7 days through 12/03/2026)

| Routine | Sessions | Equivalent (M) | % just opening | Change | Estimated cut (M/week) |
|---|---|---|---|---|---|
| Simulated readers (personas) | 1,292 | 198.7 | 95% | base + 5 branches | 117 |
| Video judge (viral QA, 3 votes) | 1,116 | 189.7 | 88% | base + 3 branches | 81 |
| Translation (`inema-traduz`) | 1,112 | 81.0 | 75% | batch of 5 | 49 |
| **Total** | | | | | **247 (22% of routines, 13% of the total)** |

Equivalent = tokens weighted by relative price: input 1; writing to the 5-min cache 1.25; 1 h 2; reading from cache 0.1; output 5. The cuts for readers and judge are estimates (branch/new-session ratio = 0.18, measured on translation) and need to be measured on the real system, because the base carries the script and the images. Ceiling: even if you zeroed out the opening cost of these three routines, the maximum gain is 22% of the total; 576 M of the routines are in long tasks not yet classified.

---

## Technical installation

**Prerequisites:** Linux or macOS, Python 3.10+, Claude Code (`claude`) logged in to the subscription. The tests call `claude -p` with `--tools ""` and remove `ANTHROPIC_API_KEY` from the environment.

**Files**

| File | What it does |
|---|---|
| `kit/medir.py` | Reads `~/.claude*/projects/*/*.jsonl`, sums `usage` by project and type (routine = `sdk-cli`, terminal = `cli`) and shows how much was just opening (cache writes). |
| `kit/testar.py` | Runs scenarios A–G with real calls and saves `medicoes/testes.json`. Each scenario starts with a cold cache (unique marker in `--append-system-prompt`). `--textos arquivo.txt` (one text per line) and `--pedido "… {t}"` swap in your own task. The study's scenarios H–K (resume, no skills, short instructions, base + forks) ran in verification scripts and are saved in the same `testes.json`. |
| `kit/repetir.py` | Repeats today × batch × base+forks with new texts and accumulates in `medicoes/repeticoes.json`. Checks that the batch came back with 5 lines. |
| `medicoes/` | Raw numbers: `testes.json` (each call), `repeticoes.json`, `resumo-7d.json` (the week's baseline by routine type), `projecao.json`. |
| `kit/gerar-imagens.sh` | Generates the cover, banners and photos for the guide via Codex (`image_gen`). |

**Commands**

```bash
python3 kit/medir.py --dias 7 --top 15              # onde o limite vai
python3 kit/medir.py --sessao <arquivo.jsonl>        # uma sessão só
python3 kit/testar.py --textos meus.txt --pedido "Traduza para o inglês, responda só a tradução: {t}"
python3 kit/repetir.py --rodadas 2
```

`testar.py` makes ~45 short calls; `repetir.py`, 12 per round. They use up subscription limit (list price: US$4.70 recorded in `medicoes/`; ~US$7 with the verification rounds).

**How to apply the batch** (translation): send N texts in one request, ask for one line per text in the same order, and check the line count; if it doesn't match, fall back to 1 per call.

**How to apply base + forks** (votes and personas):

```bash
base=$(echo "<instruções fixas + material comum>. Responda só: pronto." \
  | claude -p --output-format json | jq -r .session_id)
echo "<tarefa 1>" | claude -p --resume "$base" --fork-session --output-format json
echo "<tarefa 2>" | claude -p --resume "$base" --fork-session --output-format json
```

The base stays in the cache for up to 1 h. A branch's `total_cost_usd` includes that of the inherited base: the branch's cost is the difference.

## The process, from start to finish

| # | Step | Command | Who does it |
|---|---|---|---|
| 1 | See the week's usage | `/usage` in Claude Code | 🧠 session with Nei |
| 2 | Measure by system and type | `python3 kit/medir.py --dias 7` | ⚙️ script |
| 3 | Test the ways of opening | `python3 kit/testar.py` | ⚙️ script (🤖 `claude -p`) |
| 4 | Repeat the ones that matter | `python3 kit/repetir.py --rodadas 2` | ⚙️ script (🤖 `claude -p`) |
| 5 | Project the cut | `medicoes/projecao.json` | 🧠 session with Nei |
| 6 | Apply to a routine | batch in `inema-traduz`; base + branches in explicavideo/rtex | 🧠 session with Nei |
| 7 | Measure the following week and publish before × after | `python3 kit/medir.py --dias 7` + guide | 🧠 session with Nei |

Today the study is at step 5. Steps 6 and 7 are waiting for Nei's go-ahead.

## Three views

- **Roadmap:** the guide (what session opening is, why it costs, what to test).
- **Kit:** this repository (measure, test, repeat).
- **Playbook:** not applicable; it's a study, not a system to build.

## Self-learning

- 12/03/2026: the first round of tests reused texts already used and showed a false 5× gain for "same folder". Every cache test starts with a cold cache and new text.

## Lessons

- What decides cache writing in a new session is the task text being new, not the folder, the order or the interval between calls.
