# Sessões enxutas

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

[![Sessões enxutas](guia/assets/banner.jpg)](https://inematds.github.io/sessoes-enxutas/guia/)

## O que é

Um estudo aberto do INEMA sobre por que o limite do Claude acaba antes da hora quando há rotinas automáticas (nos sistemas do INEMA, elas são 60% do gasto da semana). Nas rotinas, cada tarefa abre uma sessão nova do Claude Code, que grava uns 21 mil tokens antes de começar. Medimos 4.426 sessões numa semana, testamos 11 jeitos de abrir com tarefas de verdade e propomos as mudanças com número: juntar tarefas num pedido (lote) ou abrir uma sessão base e bifurcar dela. Precisa só do Claude Code pela assinatura; nada usa API.

## 📖 Guia

Guia completo (o estudo explicado, com os números): **https://inematds.github.io/sessoes-enxutas/guia/**

## Para colar na sua IA

```
Leia o repositório https://github.com/inematds/sessoes-enxutas (o README e a pasta kit). Rode o medir.py nos registros do meu Claude Code e me diga, em linguagem simples, quais rotinas abrem mais sessões, quanto cada uma gasta e quanto disso é só para abrir a sessão. Depois me diga, para cada rotina, se ela serve para lote (tarefas que não opinam) ou para sessão base com bifurcações (opiniões que precisam ficar independentes), e quanto eu economizaria por semana. Não mude nenhum programa meu antes do meu sim. Com o meu sim: rode o testar.py com textos de uma tarefa minha (opções --textos e --pedido), estime a economia da semana com o gasto que o medir.py mostrou, e mude uma rotina por vez, medindo antes e depois.
```

## O resultado em uma tabela

Mesma tarefa (traduzir 5 títulos), Sonnet 5.5, assinatura, 03/12/2026, cada jeito começando com o cache vazio. Custo = `total_cost_usd` que o Claude Code informa (preço de tabela; a assinatura não cobra por chamada).

| Jeito (5 textos) | Sessões | Custo (US$) | Contra hoje |
|---|---|---|---|
| Hoje: 1 sessão por texto, pastas diferentes | 5 | 0,42 a 0,46 | — |
| Mesma pasta, sequencial | 5 | 0,43 | igual |
| Todas ao mesmo tempo | 5 | 0,54 | 18% pior |
| Em escada (1ª sozinha) | 5 | 0,44 | igual |
| Pausa de 10 s depois da 1ª | 5 | 0,43 | igual |
| `--exclude-dynamic-system-prompt-sections` | 5 | 0,44 | igual |
| Retomar a mesma sessão (`--resume`) | 1 | 0,16 | 2,8× menos |
| Base + bifurcações (`--resume <base> --fork-session`) | 1 + 5 | 0,10 a 0,17 | 2,5× a 4,2× menos |
| Lote (5 textos num pedido) | 1 | 0,087 a 0,093 | 4,8× a 4,9× menos |

Numa tarefa só, também sem ganho: `--disable-slash-commands` (0,0914 contra 0,0915) e `--system-prompt` de uma linha (0,11).

**A causa medida:** numa sessão nova, o texto da tarefa entra antes de um bloco fixo de ~21 mil tokens. Mesmo texto em outra pasta grava 3,4 mil; texto novo grava ~21 mil. Por isso fila, escada e mesma pasta não ajudam, e o lote e a bifurcação ajudam (a tarefa entra depois da entrada já gravada).

## A proposta (rotinas INEMA, 7 dias até 03/12/2026)

| Rotina | Sessões | Equivalente (mi) | % só abrir | Mudança | Corte estimado (mi/semana) |
|---|---|---|---|---|---|
| Leitores simulados (personas) | 1.292 | 198,7 | 95% | base + 5 galhos | 117 |
| Juiz do vídeo (QA viral, 3 votos) | 1.116 | 189,7 | 88% | base + 3 galhos | 81 |
| Tradução (`inema-traduz`) | 1.112 | 81,0 | 75% | lote de 5 | 49 |
| **Total** | | | | | **247 (22% das rotinas, 13% do total)** |

Equivalente = tokens ponderados pelo preço relativo: entrada 1; gravar no cache 5 min 1,25; 1 h 2; ler do cache 0,1; saída 5. Os cortes de leitores e juiz são estimativa (razão galho/sessão nova = 0,18, medida na tradução) e precisam ser medidos no sistema de verdade, porque a base leva o roteiro e as imagens. Teto: mesmo zerando a abertura dessas três rotinas, o ganho máximo é 22% do total; 576 mi das rotinas estão em tarefas longas ainda não classificadas.

---

## O que toda sessão carrega antes de começar (medido em 03/12/2026)

Sessão nova, pedido "Responda só: ok", Sonnet 5.5, conta da assinatura (`kit/medir-entrada.py`, `medicoes/entrada-config.json`):

| Sessão nova | Tokens na entrada |
|---|---|
| Com ferramentas e skills (como no terminal) | 47.482 |
| Sem a lista de skills (`--disable-slash-commands`) | 34.880 |
| Sem ferramentas (`--tools ""`) | 33.309 |
| Sem ferramentas e sem CLAUDE.md (`CLAUDE_CODE_DISABLE_CLAUDE_MDS=1`) | 12.959 |
| Sem ferramentas e sem a configuração pessoal: CLAUDE.md global, hooks e plugins (`--setting-sources project,local`) | 3.069 |
| Rotina enxuta: ferramentas + só o hook de segurança (`--settings seguranca.json`) | 16.328 |
| Rotina enxuta: ferramentas + só o hook de segurança, sem skills | 13.054 |
| Pasta com CLAUDE.md e memória grandes, sem ferramentas | 45.377 |

Partes: **regras (CLAUDE.md e memória) ~20 mil**, **lista de skills ~12,6 mil**, **hooks e plugins ~10 mil**, resto ~5 mil. Sem ferramentas a lista de skills nem entra; por isso `--disable-slash-commands` não mudava nada nos testes sem ferramentas.

### O que o `/usage` aponta

`claude -p "/usage"` roda fora da tela interativa (linha de base em `medicoes/usage-2026-12-03.txt`). Máquina inteira, 7 dias até 03/12/2026, 2.030 sessões; as fatias se sobrepõem:

| Fatia do uso | O que ele diz | O que o estudo propõe |
|---|---|---|
| 69% | muitas sessões ao mesmo tempo (até 60) | lote e galhos |
| 60% | sessões que não limpam ao trocar de assunto | `/clear` ao trocar de assunto |
| 41% | CLAUDE.md global com 9 mil tokens por pedido | CLAUDE.md enxuto, em árvore |
| 11% | subagentes `general-purpose` | conferir o modelo deles |
| 5% | uma skill de guia (13% nas últimas 24 h) | partes num modelo mais barato |

## Kits (em construção)

Os kits medem e propõem; nada muda sem o sim do dono e sem medir antes e depois.

1. **Auditoria semanal:** `/usage` das contas + carga de uma sessão nova + o que cresceu (regras, skills globais, rotinas novas). Só lê e relata.
2. **Configuração do Claude e do Codex:** mede regras e skills, separa skills em global, projeto e reserva, propõe o CLAUDE.md/AGENTS.md em árvore. **Segurança primeiro: as regras de segurança e as travas duras ficam no CLAUDE.md e no AGENTS.md, e os hooks de segurança nunca saem.** Um teste com cada trava passa antes e depois, senão não troca.
3. **Otimizador de sistemas:** acha onde um sistema abre sessões (`claude -p`, `codex exec`, subagentes), mede e classifica em lote, galhos ou do zero; propõe a mudança com chave de liga e desliga.

Explicação completa, em 9 seções: [FLUXO-E-PROPOSTA.md](FLUXO-E-PROPOSTA.md).

## Instalação técnica

**Pré-requisitos:** Linux ou macOS, Python 3.10+, Claude Code (`claude`) logado na assinatura. Os testes chamam o `claude -p` com `--tools ""` e tiram `ANTHROPIC_API_KEY` do ambiente.

**Arquivos**

| Arquivo | O que faz |
|---|---|
| `kit/medir.py` | Lê `~/.claude*/projects/*/*.jsonl`, soma o `usage` por projeto e tipo (rotina = `sdk-cli`, terminal = `cli`) e mostra quanto foi só abrir (gravação no cache). A separação por tipo de rotina usada no guia (tradução, juiz, leitores) foi feita pela primeira mensagem de cada sessão (`medicoes/resumo-7d.json`); peça à sua IA para fazer o mesmo com as suas. |
| `kit/testar.py` | Roda os cenários A–G com chamadas reais e grava `medicoes/testes.json`. Cada cenário começa com o cache frio (marca única em `--append-system-prompt`). `--textos arquivo.txt` (um texto por linha) e `--pedido "… {t}"` trocam a tarefa pela sua. Os cenários H–K do estudo (retomar, sem skills, instruções curtas, base + bifurcações) rodaram em scripts de conferência e estão gravados no mesmo `testes.json`. |
| `kit/repetir.py` | Repete hoje × lote × base+bifurcações com textos novos e acumula em `medicoes/repeticoes.json`. Confere se o lote voltou com 5 linhas. |
| `medicoes/` | Números brutos: `testes.json` (cada chamada), `repeticoes.json`, `resumo-7d.json` (base da semana por tipo de rotina), `projecao.json`. |
| `kit/medir-entrada.py` | Mede quantos tokens uma sessão nova carrega em 6 variantes (com e sem CLAUDE.md, memória, hooks e plugins) e grava `medicoes/entrada-config.json`. |
| `kit/gerar-imagens.sh` | Gera capa, banners e fotos do guia pelo Codex (`image_gen`). |

**Comandos**

```bash
python3 kit/medir.py --dias 7 --top 15              # onde o limite vai
python3 kit/medir.py --sessao <arquivo.jsonl>        # uma sessão só
python3 kit/testar.py --textos meus.txt --pedido "Traduza para o inglês, responda só a tradução: {t}"
python3 kit/repetir.py --rodadas 2
python3 kit/medir-entrada.py medicoes/entrada-config.json   # carga fixa de uma sessão nova
claude -p "/usage"                                        # limite da assinatura, sem tela interativa
```

`testar.py` faz ~45 chamadas curtas; `repetir.py`, 12 por rodada. Gastam limite da assinatura (preço de tabela: US$ 4,66 registrados em `medicoes/`; ~US$ 7 com as rodadas de conferência).

**Como aplicar o lote** (tradução): mandar N textos num pedido, pedir uma linha por texto na mesma ordem, e conferir a contagem de linhas; se não bater, cair para 1 por chamada.

**Como aplicar base + bifurcações** (votos e personas):

```bash
base=$(echo "<instruções fixas + material comum>. Responda só: pronto." \
  | claude -p --output-format json | jq -r .session_id)
echo "<tarefa 1>" | claude -p --resume "$base" --fork-session --output-format json
echo "<tarefa 2>" | claude -p --resume "$base" --fork-session --output-format json
```

A base fica no cache por até 1 h. O `total_cost_usd` de um galho inclui o da base herdada: o custo do galho é a diferença.

## O processo, do início ao fim

| # | Passo | Comando | Quem faz |
|---|---|---|---|
| 1 | Ver o uso da semana | `/usage` no Claude Code | 🧠 sessão com o Nei |
| 2 | Medir por sistema e tipo | `python3 kit/medir.py --dias 7` | ⚙️ script |
| 3 | Testar os jeitos de abrir | `python3 kit/testar.py` | ⚙️ script (🤖 `claude -p`) |
| 4 | Repetir os que importam | `python3 kit/repetir.py --rodadas 2` | ⚙️ script (🤖 `claude -p`) |
| 4b | Medir a carga fixa | `python3 kit/medir-entrada.py medicoes/entrada-config.json` | ⚙️ script (🤖 `claude -p`) |
| 5 | Projetar o corte | `medicoes/projecao.json` | 🧠 sessão com o Nei |
| 6 | Aplicar numa rotina | lote no `inema-traduz`; base + galhos no explicavideo/rtex | 🧠 sessão com o Nei |
| 7 | Medir a semana seguinte e publicar antes × depois | `python3 kit/medir.py --dias 7` + guia | 🧠 sessão com o Nei |

Hoje o estudo está no passo 5, com a carga fixa medida (4b) e os kits em construção. Os passos 6 e 7 esperam o sim do Nei.

## Três visões

- **Roadmap:** o guia (o que é a abertura de sessão, por que custa, o que testar).
- **Kit:** este repositório (medir, testar, repetir).
- **Playbook:** não se aplica; é um estudo, não um sistema para construir.

## Self-learning

- 03/12/2026: a primeira rodada de testes reaproveitou textos já usados e mostrou ganho falso de 5× para "mesma pasta". Todo teste de cache começa com o cache frio e com texto novo.

## Lessons

- O que decide a gravação no cache numa sessão nova é o texto da tarefa ser novo, não a pasta, a ordem ou o intervalo entre chamadas.
- Teste de skills tem de rodar com as ferramentas ligadas: sem a ferramenta Skill a lista não entra e o teste mostra ganho zero falso.
