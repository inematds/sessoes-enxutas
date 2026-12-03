# Lean Sessions

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

[![Lean Sessions](guia/assets/banner-en.jpg)](https://inematds.github.io/sessoes-enxutas/guia/en/)

## What it is

An open INEMA study on why Claude's usage limit runs out early when automated routines are running (in INEMA's systems, they account for 60% of the week's spend). In the routines, each task opens a new Claude Code session, which writes about 21,000 tokens before it starts. We measured 4,426 sessions in one week, tested 11 ways of opening them with real tasks, and propose changes backed by numbers: group tasks into one request (batch), or open a base session and fork from it. It only needs Claude Code on a subscription; nothing uses the API.

## 📖 Guide

Full guide (the study explained, with the numbers): **https://inematds.github.io/sessoes-enxutas/guia/en/**

## To paste into your AI

```
Read the repository https://github.com/inematds/sessoes-enxutas (the README and the kit folder). Run medir.py on my Claude Code logs and tell me, in plain language, which routines open the most sessions, how much each one spends, and how much of that is just for opening the session. Then tell me, for each routine, whether it suits a batch (tasks that don't give opinions) or a base session with forks (opinions that need to stay independent), and how much I would save per week. Don't change any of my programs before I say yes. With my yes: run testar.py with texts from one of my tasks (options --textos and --pedido), estimate the week's savings using the spend that medir.py showed, and change one routine at a time, measuring before and after.
```

## The result in one table

Same task (translate 5 titles), Sonnet 5.5, subscription, 12/03/2026, each approach starting with an empty cache. Cost = the `total_cost_usd` that Claude Code reports (list price; the subscription doesn't charge per call).

| Approach (5 texts) | Sessions | Cost (US$) | Versus today |
|---|---|---|---|
| Today: 1 session per text, different folders | 5 | 0.42 to 0.46 | — |
| Same folder, sequential | 5 | 0.43 | same |
| All at the same time | 5 | 0.54 | 18% worse |
| Staircase (1st alone) | 5 | 0.44 | same |
| 10 s pause after the 1st | 5 | 0.43 | same |
| `--exclude-dynamic-system-prompt-sections` | 5 | 0.44 | same |
| Resume the same session (`--resume`) | 1 | 0.16 | 2.8× less |
| Base + forks (`--resume <base> --fork-session`) | 1 + 5 | 0.10 to 0.17 | 2.5× to 4.2× less |
| Batch (5 texts in one request) | 1 | 0.087 to 0.093 | 4.8× to 4.9× less |

On a single task, also no gain: `--disable-slash-commands` (0.0914 versus 0.0915) and a one-line `--system-prompt` (0.11).

**The measured cause:** in a new session, the task text enters before a fixed block of ~21,000 tokens. The same text in another folder writes 3.4 thousand; new text writes ~21,000. That's why queueing, staircase, and same folder don't help, while batch and forking do (the task comes after the input that has already been written).

## The proposal (INEMA routines, 7 days through 12/03/2026)

| Routine | Sessions | Equivalent (M) | % just opening | Change | Estimated cut (M/week) |
|---|---|---|---|---|---|
| Simulated readers (personas) | 1,292 | 198.7 | 95% | base + 5 forks | 117 |
| Video judge (viral QA, 3 votes) | 1,116 | 189.7 | 88% | base + 3 forks | 81 |
| Translation (`inema-traduz`) | 1,112 | 81.0 | 75% | batch of 5 | 49 |
| **Total** | | | | | **247 (22% of routines, 13% of total)** |

Equivalent = tokens weighted by relative price: input 1; writing to the 5-min cache 1.25; 1 h 2; reading from the cache 0.1; output 5. The cuts for readers and judge are estimates (fork/new-session ratio = 0.18, measured on translation) and need to be measured in the real system, because the base carries the script and the images. Ceiling: even if the opening cost of these three routines went to zero, the maximum gain is 22% of the total; 576 M of the routines are in long tasks not yet classified.

---

## What every session loads before it starts (measured on 12/03/2026)

New session, request "Reply only: ok", Sonnet 5.5, subscription account (`kit/medir-entrada.py`, `medicoes/entrada-config.json`):

| New session | Input tokens |
|---|---|
| With tools and skills (as in the terminal) | 47,482 |
| Without the skills list (`--disable-slash-commands`) | 34,880 |
| Without tools (`--tools ""`) | 33,309 |
| Without tools and without CLAUDE.md (`CLAUDE_CODE_DISABLE_CLAUDE_MDS=1`) | 12,959 |
| Without tools and without the personal configuration: global CLAUDE.md, hooks and plugins (`--setting-sources project,local`) | 3,069 |
| Lean routine: tools + only the security hook (`--settings seguranca.json`) | 16,328 |
| Lean routine: tools + only the security hook, no skills | 13,054 |
| Folder with large CLAUDE.md and memory, without tools | 45,377 |

Parts: **rules (CLAUDE.md and memory) ~20 thousand**, **skills list ~12.6 thousand**, **hooks and plugins ~10 thousand**, remainder ~5 thousand. Without tools the skills list doesn't even load; that is why `--disable-slash-commands` changed nothing in the tests without tools.

### What `/usage` points to

`claude -p "/usage"` runs outside the interactive screen (baseline in `medicoes/usage-2026-12-03.txt`). Whole machine, 7 days up to 12/03/2026, 2,030 sessions; the slices overlap:

| Usage slice | What it says | What the study proposes |
|---|---|---|
| 69% | many sessions at the same time (up to 60) | batch and branches |
| 60% | sessions that don't clear when switching topics | `/clear` when switching topics |
| 41% | global CLAUDE.md with 9 thousand tokens per request | lean CLAUDE.md, in a tree |
| 11% | `general-purpose` subagents | check their model |
| 5% | a guide skill (13% in the last 24 h) | parts on a cheaper model |

## Kits (under construction)

The kits measure and propose; nothing changes without the owner's yes and without measuring before and after.

1. **Weekly audit:** the accounts' `/usage` + the load of a new session + what grew (rules, global skills, new routines). It only reads and reports.
2. **Claude and Codex configuration:** measures rules and skills, separates skills into global, project and reserve, proposes the CLAUDE.md/AGENTS.md in a tree. **Security first: the security rules and hard locks stay in CLAUDE.md and AGENTS.md, and the security hooks never leave.** A test with each lock passes before and after, otherwise the swap doesn't happen.
3. **Systems optimizer:** finds where a system opens sessions (`claude -p`, `codex exec`, subagents), measures and classifies them as batch, branches or from scratch; proposes the change with an on/off switch.

Full explanation, in 9 sections: [FLUXO-E-PROPOSTA.md](FLUXO-E-PROPOSTA.md).

## Technical installation

**Prerequisites:** Linux or macOS, Python 3.10+, Claude Code (`claude`) logged in on the subscription. The tests call `claude -p` with `--tools ""` and remove `ANTHROPIC_API_KEY` from the environment.

**Files**

| File | What it does |
|---|---|
| `kit/medir.py` | Reads `~/.claude*/projects/*/*.jsonl`, sums the `usage` by project and type (routine = `sdk-cli`, terminal = `cli`) and shows how much was just opening (cache writing). The split by routine type used in the guide (translation, judge, readers) was done using the first message of each session (`medicoes/resumo-7d.json`); ask your AI to do the same with yours. |
| `kit/testar.py` | Runs scenarios A–G with real calls and writes `medicoes/testes.json`. Each scenario starts with a cold cache (unique marker in `--append-system-prompt`). `--textos arquivo.txt` (one text per line) and `--pedido "… {t}"` swap in your own task. Scenarios H–K from the study (resume, no skills, short instructions, base + forks) ran in verification scripts and are recorded in the same `testes.json`. |
| `kit/repetir.py` | Repeats today × batch × base+forks with new texts and accumulates into `medicoes/repeticoes.json`. Checks that the batch came back with 5 lines. |
| `medicoes/` | Raw numbers: `testes.json` (each call), `repeticoes.json`, `resumo-7d.json` (the week's base by routine type), `projecao.json`. |
| `kit/medir-entrada.py` | Measures how many tokens a new session loads in 6 variants (with and without CLAUDE.md, memory, hooks and plugins) and writes `medicoes/entrada-config.json`. |
| `kit/gerar-imagens.sh` | Generates the cover, banners, and photos for the guide using Codex (`image_gen`). |

**Commands**

```bash
python3 kit/medir.py --dias 7 --top 15              # where the limit goes
python3 kit/medir.py --sessao <arquivo.jsonl>        # a single session
python3 kit/testar.py --textos meus.txt --pedido "Traduza para o inglês, responda só a tradução: {t}"
python3 kit/repetir.py --rodadas 2
python3 kit/medir-entrada.py medicoes/entrada-config.json   # fixed load of a new session
claude -p "/usage"                                        # subscription limit, without the interactive screen
```

`testar.py` makes ~45 short calls; `repetir.py`, 12 per round. They use up subscription limit (list price: US$4.66 recorded in `medicoes/`; ~US$7 with the verification rounds).

**How to apply the batch** (translation): send N texts in one request, ask for one line per text in the same order, and check the line count; if it doesn't match, fall back to 1 per call.

**How to apply base + forks** (votes and personas):

```bash
base=$(echo "<fixed instructions + shared material>. Reply only: ready." \
  | claude -p --output-format json | jq -r .session_id)
echo "<task 1>" | claude -p --resume "$base" --fork-session --output-format json
echo "<task 2>" | claude -p --resume "$base" --fork-session --output-format json
```

The base stays in the cache for up to 1 h. A fork's `total_cost_usd` includes that of the inherited base: the fork's cost is the difference.

## The process, from start to finish

| # | Step | Command | Who does it |
|---|---|---|---|
| 1 | See the week's usage | `/usage` in Claude Code | 🧠 session with Nei |
| 2 | Measure by system and type | `python3 kit/medir.py --dias 7` | ⚙️ script |
| 3 | Test the ways of opening | `python3 kit/testar.py` | ⚙️ script (🤖 `claude -p`) |
| 4 | Repeat the ones that matter | `python3 kit/repetir.py --rodadas 2` | ⚙️ script (🤖 `claude -p`) |
| 4b | Measure the fixed load | `python3 kit/medir-entrada.py medicoes/entrada-config.json` | ⚙️ script (🤖 `claude -p`) |
| 5 | Project the cut | `medicoes/projecao.json` | 🧠 session with Nei |
| 6 | Apply to a routine | batch in `inema-traduz`; base + forks in explicavideo/rtex | 🧠 session with Nei |
| 7 | Measure the following week and publish before × after | `python3 kit/medir.py --dias 7` + guide | 🧠 session with Nei |

Today the study is at step 5, with the fixed load measured (4b) and the kits under construction. Steps 6 and 7 are waiting for Nei's yes.

## Three views

- **Roadmap:** the guide (what session opening is, why it costs, what to test).
- **Kit:** this repository (measure, test, repeat).
- **Playbook:** not applicable; this is a study, not a system to build.

## Self-learning

- 12/03/2026: the first round of tests reused texts that had already been used and showed a false 5× gain for "same folder". Every cache test starts with a cold cache and new text.

## Lessons

- What decides the cache writing in a new session is whether the task text is new, not the folder, the order, or the interval between calls.
- Skills tests must run with tools enabled: without the Skill tool the list doesn't load and the test shows a false zero gain.
