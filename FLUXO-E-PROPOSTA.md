# Como as sessões gastam e o que muda — explicação simples

Texto para entender e explicar a outras pessoas. Números da semana até 03/12/2026, medidos nos registros das
duas contas Claude (`medicoes/projecao.json`, `medicoes/rotinas-por-tipo-7d.json`) e no teste da carga fixa
(`medicoes/entrada-config.json`). Ainda é **proposta**: nada foi aplicado nas rotinas.

Seções:
1. Diagnóstico do gasto
2. Fluxo de um vídeo hoje
3. Otimização: lote e galhos
4. Otimização do CLAUDE.md (global e local), hooks e plugins
5. Proposta: CLAUDE.md em árvore (vantagens e riscos)
6. Hábitos no terminal
7. Codex
8. O que já se testou e não funciona
9. Em aberto

---

## 1. Diagnóstico do gasto

### A régua

Tudo vira uma unidade só, o "equivalente", pesada pelo preço de cada coisa:

| Coisa | Peso |
|---|---|
| Gravar no cache (entrada nova) | 2 |
| Ler do cache (entrada repetida) | 0,1 |
| Resposta do modelo | 5 |

Gravar custa 20× mais que reler. Por isso abrir sessão nova para cada tarefa sai caro: a entrada é toda gravada de novo.

### Para onde vai a semana

| Onde | Quanto da semana | Por quê |
|---|---|---|
| Abrir sessão nas rotinas | ~1/3 | cada tarefa automática abre sessão nova e grava de novo a entrada inteira |
| "Outros" das rotinas | ~1/3 | sessões longas de trabalho real (vídeo, publicação, curso); ainda não classificadas |
| Conversas longas no terminal | ~1/4 | a conversa inteira é relida a cada mensagem |
| Volta depois de pausa | ~8% | conversa parada mais de 1 hora regrava tudo |

Rotinas (`claude -p`) = 60% da semana em 4.210 sessões; terminal = 40% em 216 sessões.

| Rotina | Sessões na semana | Quanto do gasto dela é só abrir |
|---|---|---|
| Leitores simulados | 1.292 | 95% |
| Juiz do vídeo | 1.116 | 88% |
| Tradução | 1.112 | 75% |
| "Outros" | 648 | 29% |

### O medidor oficial: `/usage`

Os números acima vêm dos registros (tokens). O `/usage` do Claude Code mostra o **limite da assinatura** (quanto da
janela de 5 h e da semana já foi). Foi ele que deu a pista inicial (sessões simultâneas 66%, CLAUDE.md 9 mil por
pedido). Uso: anotar o `/usage` com data e hora **antes** e **depois** de cada mudança, para confirmar na régua da
assinatura o que os registros mostram em tokens.

Ele também roda sem a tela interativa: `CLAUDE_CONFIG_DIR=<conta> claude -p "/usage"` (é um comando local; não abre conversa com o modelo).
Linha de base em `medicoes/usage-2026-12-03.txt`:

| Conta | Semana | Janela de 5 h |
|---|---|---|
| inematds | 12% (renova 10/12) | 5% |
| nei | 27% (renova 07/12) | — |

O que o `/usage` aponta (máquina inteira, últimos 7 dias, 2.030 sessões; as fatias se sobrepõem):

| Fatia do uso | Sinal | Seção |
|---|---|---|
| 69% | muitas sessões ao mesmo tempo (até 60 juntas) | 3 (lote e galhos reduzem o número de sessões) |
| 60% | sessões que não limpam ao trocar de assunto | 6 |
| 41% | CLAUDE.md global com 9 mil tokens em cada pedido | 4 e 5 |
| 11% | subagentes `general-purpose` (conferir o modelo deles) | 9 |
| 5% (13% nas últimas 24 h) | skill `/projetos-landing-guia` (sugere modelo mais barato) | 9 |

Confirma o diagnóstico dos registros: número de sessões, conversa longa e CLAUDE.md. Traz duas pistas novas:
o modelo dos subagentes e o guia.

---

## 2. Fluxo de um vídeo hoje (refazvideo / explicavideo)

1. **A sessão do terminal faz o trabalho**: roteiro, storyboard, scripts. É uma só e vai ficando longa.
2. **Cada verificação abre sessões novas `claude -p`, sempre do zero**:
   - crítico da chamada (`critico_chamada.py`): 3 votos = 3 sessões;
   - juiz viral (`qa_viral.py`): 3 votos com imagens = 3 sessões, até 6 turnos cada;
   - críticos de gancho e visual (`critico_gancho.py`, `critico_visual.py`): mais sessões.
3. **Retentativa**: se reprovar, o texto é reescrito e roda de novo, com mais 3 sessões do zero. A chamada tem até
   3 rodadas: até 9 sessões só ali. Se um modelo falha, o voto roda de novo no modelo de reserva, também do zero.
4. **Subagente**: só o revisor independente do guia (do zero de propósito).
5. **Espera longa (HeyGen)**: o vigia `continua` abre outra sessão nova que lê o bilhete `CONTINUAR.md`.

Na semana, leitores simulados + juiz = 2.408 sessões, e 88–95% do gasto delas é só abrir.

---

## 3. Otimização: lote e galhos

### O que é cada um

- **Lote**: vários textos numa sessão só. Serve para tarefa que **não opina** (tradução).
- **Galho**: cópia de uma conversa que já existe, que começa de onde ela parou e segue sozinha. Abre-se 1 sessão
  **base** com o que é comum (regras, roteiro, imagens) e cada voto é um galho dela
  (`claude -p --resume <base> --fork-session`). Cada galho sai da base, não dos outros: o voto 2 não vê o voto 1.
  Serve para **opinião e voto**.
- **Sessão do zero**: quando o olhar precisa ser novo de verdade (revisor independente). Fica como está.

Comparação: explicar um projeto por 1 hora a 4 colegas. Sem galho, você repete 4 vezes. Com galho, explica uma vez
e cada colega "clona" a memória de quem ouviu e só dá a opinião dele.

### Exemplos (números redondos; o medido está marcado)

1. **Tradução.** 5 textos = 5 sessões × 21 mil × 2 ≈ 210 mil só para abrir. Em lote, 1 sessão ≈ 42 mil + os
   textos. **Medido: 4,8× mais barato.**
2. **Leitores e juiz.** 4 leitores × (entrada + roteiro + imagens ≈ 40 mil) × 2 ≈ 320 mil. Em galhos: base 80 mil
   + 4 × 4 mil ≈ 96 mil. **Medido no teste: galho 5× mais barato que sessão nova.**

### O que mudaria

| Hoje | Proposta |
|---|---|
| 3 votos = 3 sessões do zero | 1 base por vídeo + 3 galhos |
| Reprovou → 3 sessões novas | nova rodada = galhos da mesma base com o texto novo |
| Texto da tarefa antes das regras fixas (`pedido + banco()` no `qa_viral.py`) | fixo primeiro, variável no fim, para o cache aproveitar |
| Reserva = sessão do zero | igual (raro, protege o vídeo) |
| Revisor independente do zero | igual (a independência é o objetivo) |
| Tradução: 1 sessão por texto | lote |

**Para quem pede o vídeo, nada muda.** Skills e playbooks (refazvideo, r7ex, rtex, explicavideo) ficam iguais.

### Onde mexe

1. `explicavideos/engine/v2/critico_motor.py`: o ponto central; ganha "abrir base" e "galho".
2. `qa_viral.py` e `critico_chamada.py`: votos e rodadas em galhos; inverter a ordem do pedido.
3. `critico_gancho.py` e `critico_visual.py`: passam a usar o `critico_motor.py`.
4. `~/projetos/wifi/scripts/inema-traduz`: modo lote; quem chama manda os textos juntos
   (`traduz-pagina-codex.py`, `traduzir.py` do formato-curso-v73, scripts dos guias).

### Como fica seguro

- Chave de liga/desliga (ex.: `CRITICO_GALHO=0` volta ao jeito de hoje).
- Medir num vídeo pronto antes de ligar: gasto e notas lado a lado; as notas têm de ficar parecidas.
- Ordem: `critico_motor.py` desligado → medir → ligar → tradução em lote. Versão nova do explicavideos com CHANGELOG.

### Quanto volta

| Mudança | Corte por semana | Situação |
|---|---|---|
| Leitores em galhos | ~6% | estimado |
| Juiz em galhos | ~4% | estimado |
| Tradução em lote | ~3% | medido |
| **Total** | **~13%** | |

Esta conta foi feita com a entrada de ~21 mil por sessão. A seção 4 mostra que a entrada real hoje é maior;
os dois cortes se somam (menos sessões e cada uma mais leve).

---

## 4. Otimização do CLAUDE.md (global e local), hooks e plugins

Os testes de lote e galho já rodavam **sem ferramentas** (`--tools ""`), e tirar as skills
(`--disable-slash-commands`) não mudou nada. Faltava medir o texto que entra em toda sessão. Medido com
`kit/medir-entrada.py` (conta inematds, Sonnet 5.5, pedido "Responda só: ok", 1 sessão por variante):

| Variante | Entrada da sessão (tokens) |
|---|---|
| Pasta vazia, como hoje | 33.309 |
| Sem CLAUDE.md (`CLAUDE_CODE_DISABLE_CLAUDE_MDS=1`) | 12.959 |
| Sem a configuração do usuário (`--setting-sources project,local`: sem CLAUDE.md global, hooks e plugins) | 3.069 |
| Sem CLAUDE.md, memória e configuração do usuário | 2.276 |
| Pasta wifi, como hoje | 45.377 |
| Pasta wifi, sem CLAUDE.md, memória e configuração do usuário | 3.674 |

Leitura:
- **~20 mil tokens são CLAUDE.md** (global 38 KB + o da pasta + memória do projeto; na pasta wifi, mais 10 KB de
  CLAUDE.md e 17 KB de memória).
- **~10 mil são hooks e plugins** (context-mode, superpowers, claude-mem, avisos de fim...).
- Uma rotina que não precisa disso abriria com **~3 mil em vez de ~33–45 mil (10–15× menos)**.

### A lista de skills (medido em 03/12/2026, com as ferramentas normais)

O teste anterior de skills rodava sem ferramentas, e sem a ferramenta Skill a lista nem entra. Com as ferramentas
normais (como no terminal e nos críticos que leem imagens):

| Variante | Entrada (tokens) |
|---|---|
| Com as skills (72 globais + plugins) | 47.482 |
| Sem skills (`--disable-slash-commands`) | 34.880 |

**A lista de skills pesa ~12,6 mil tokens por sessão.** Toda skill global entra em toda sessão (o nome e a descrição).
Proposta: deixar global só o que se usa em qualquer projeto e levar o resto para a pasta do projeto que usa
(`<projeto>/.claude/skills/`) ou para o `~/projetos/skills-reserva` (que já existe e não carrega).

### Proposta: configuração enxuta para rotinas

As rotinas (`claude -p` dos críticos, tradução, juiz) rodam sem o CLAUDE.md global e sem hooks/plugins de sessão
interativa, cada uma levando no próprio pedido as regras de que precisa. O terminal com o Nei continua igual.

### Cuidados

- Os hooks de segurança (ex.: `modelo-local-sem-aprovacao`, gancho de lições) moram na configuração do usuário.
  A rotina enxuta tem de levar **só esses** de volta (`--settings` com os hooks de segurança).
- `--bare` não serve: exige API key (regra: só assinatura).
- A rotina perde as regras globais. Medir que notas e saídas não pioram antes de ligar.
- 1 medição por variante; repetir antes de usar o número no guia.

---

## 5. Proposta: CLAUDE.md em árvore

Hoje o CLAUDE.md global tem 38 KB e vai inteiro para toda sessão, inclusive o terminal. Proposta: virar um **índice
curto** com só as regras que valem sempre, e cada assunto num arquivo próprio que o agente lê **quando precisa**,
como os runbooks já fazem:

```
CLAUDE.md (índice, ~3–5 KB)
├── regras/apis-e-autorizacoes.md   (API, Telegram, HeyGen, Magnific, Kling...)
├── regras/publicacao.md            (git, Vercel, yt-pubx, fila ES, autor dos commits)
├── regras/video.md                 (explicavideo, tradução de vídeo, inemavox)
├── regras/cursos-e-guias.md        (formato-curso, guia, 3 visões, revisor)
├── regras/execucao-longa.md        (longrun, handoff, contexto)
└── runbooks/...                    (já existem)
```

Cada linha do índice diz **quando** ler o arquivo ("antes de publicar vídeo, leia regras/publicacao.md").

### Vantagens

- Toda sessão (rotina e terminal) abre mais leve; a volta depois de pausa também regrava menos.
- Regras ficam organizadas por assunto: mais fácil achar, atualizar e não repetir.
- O agente lê com atenção o que é do assunto da tarefa, em vez de 38 KB de tudo misturado.

### Riscos

- **O agente não ler a regra quando devia.** Por isso trava dura (só assinatura, nunca API sem autorização, autor
  dos commits, não mexer no Vercel, exclusão no Telegram) continua no índice ou num hook.
- **`@arquivo` dentro do CLAUDE.md carrega na hora** e não economiza nada: a árvore tem de ser por caminho que o
  agente abre sob demanda.
- Regras duplicadas ou desatualizadas entre os arquivos. Uma regra mora num lugar só.
- Mudança grande: fazer em paralelo (rascunho), comparar e só depois trocar.

### Como medir

Tamanho da entrada antes × depois (`kit/medir-entrada.py`), `/usage` antes × depois, e se as regras continuam sendo
seguidas (casos de teste com as travas duras).

---

## 6. Hábitos no terminal

| Hábito | Exemplo | Ganho |
|---|---|---|
| `/clear` ao trocar de assunto | conversa de 300 mil: cada mensagem relê ≈ 30 mil; depois do `/clear`, ≈ 2 mil | pega a releitura (~1/4 da semana) |
| Handoff antes de pausa > 1 h, `/clear` + `/prime` na volta | 200 mil parados regravam ≈ 400 mil numa mensagem; com handoff, ≈ 60 mil | pega a regravação (~8% da semana) |

O corte automático em 400 mil já está ligado. Ganho não medido.

---

## 7. Codex

O Codex tem os mesmos recursos (conferido no codex-cli 0.172.0):
- galho: `codex exec fork <id-da-sessão> "pergunta"`;
- continuar a mesma sessão: `codex exec resume <id>` ou `--last`;
- lote: mandar vários textos num pedido só.

O ganho no Codex **não foi medido**: o cache e o limite da assinatura funcionam diferente. Hoje o Codex aparece nas
rotinas sobretudo como gerador de imagem (`image_gen`) e no yt-pubx; a tradução saiu dele para o Sonnet.

---

## 8. O que já se testou e não funciona

| Ideia | Resultado |
|---|---|
| Mudar a pasta onde a sessão roda | não muda |
| Enfileirar ou espaçar as chamadas | não muda |
| Abrir em escada (1ª sozinha, depois as outras) | não muda |
| Rajada (todas ao mesmo tempo) | **piora** ~18% |
| `--exclude-dynamic-system-prompt-sections` | não muda |
| Tirar skills e comandos (`--disable-slash-commands`) | não muda |
| Prompt do sistema de uma linha | **piora** (perde o cache compartilhado) |
| `--bare` (modo mínimo) | economiza, mas exige API key: fora |

---

## 9. Em aberto

- Classificar o terço de "outros" (576 mi equivalente na semana): sessões longas de trabalho real.
- Medir galhos num vídeo pronto (juiz e chamada).
- Repetir a medição da carga fixa e testar uma rotina enxuta com os hooks de segurança.
- Rascunho do CLAUDE.md em árvore para discutir.
- Anotar o `/usage` antes e depois de cada mudança.
- Pistas do `/usage`: subagentes `general-purpose` são 11% da semana (ver qual modelo usam; o revisor independente é
  um deles); `/projetos-landing-guia` foi 13% das últimas 24 h (avaliar partes em modelo mais barato).
- O `/usage` conta 2.030 sessões em 7 dias; os registros contaram 4.426 (as duas contas). Entender a diferença.
