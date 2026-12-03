# Como as sessões gastam e o que muda — explicação simples

Texto para entender e explicar a outras pessoas. Números da semana até 03/12/2026, medidos nos registros das
duas contas Claude (`medicoes/projecao.json`, `medicoes/rotinas-por-tipo-7d.json`). Ainda é **proposta**: nada
foi aplicado nas rotinas.

## 1. A régua

Tudo vira uma unidade só, o "equivalente", pesada pelo preço de cada coisa:

| Coisa | Peso |
|---|---|
| Gravar no cache (entrada nova) | 2 |
| Ler do cache (entrada repetida) | 0,1 |
| Resposta do modelo | 5 |

Gravar custa 20× mais que reler. Por isso, abrir sessão nova para cada tarefa sai caro: a entrada é toda gravada de novo.

## 2. Para onde vai o gasto

| Onde | Quanto da semana | Por quê |
|---|---|---|
| Abrir sessão nas rotinas | ~1/3 | cada tarefa automática abre sessão nova e grava de novo ~21 mil tokens de entrada (CLAUDE.md, regras, ferramentas) |
| "Outros" das rotinas | ~1/3 | sessões longas de trabalho real (vídeo, publicação, curso); ainda não classificadas |
| Conversas longas no terminal | ~1/4 | a conversa inteira é relida a cada mensagem |
| Volta depois de pausa | ~8% | conversa parada mais de 1 hora regrava tudo |

Rotinas = 60% da semana (4.210 sessões); terminal = 40% (216 sessões).

## 3. Os casos, com exemplo

Exemplos com números redondos; o que foi medido está marcado.

1. **Tradução.** 5 textos = 5 sessões × 21 mil × 2 ≈ 210 mil só para abrir. Em **lote**, 1 sessão ≈ 42 mil + os
   textos. **Medido: 4,8× mais barato.**
2. **Leitores simulados e juiz do vídeo.** 4 leitores × (entrada + roteiro + imagens ≈ 40 mil) × 2 ≈ 320 mil. Em
   **galhos**: base 80 mil + 4 × 4 mil ≈ 96 mil. **Medido no teste: galho 5× mais barato que sessão nova.**
3. **Conversa longa no terminal.** 300 mil tokens de conversa: cada mensagem relê ≈ 30 mil. Depois de `/clear` ao
   trocar de assunto: ≈ 2 mil.
4. **Volta depois de pausa.** 200 mil de conversa parada > 1 h: regrava ≈ 400 mil numa mensagem. Com handoff antes
   e `/clear` + `/prime` na volta: ≈ 60 mil.
5. **"Outros".** O gasto ali é o trabalho em si. Falta classificar antes de propor algo.

## 4. Lote e galho

- **Lote**: vários textos numa sessão só. Serve para tarefa que **não opina** (tradução).
- **Galho**: uma cópia de uma conversa que já existe, que começa de onde ela parou e segue sozinha. Abre-se 1
  sessão **base** com o que é comum (regras, roteiro, imagens) e cada voto é um galho dela
  (`claude -p --resume <base> --fork-session`). Cada galho sai da base, não dos outros: o voto 2 não vê o voto 1.
  Serve para **opinião e voto**.
- **Sessão do zero**: quando o olhar precisa ser novo de verdade (revisor independente). Fica como está.

No Codex existe o mesmo: `codex exec fork <id>` (galho) e `codex exec resume <id>` (continuar a mesma sessão).
O ganho no Codex **não foi medido**: o cache e o limite da assinatura funcionam diferente.

## 5. O fluxo de um vídeo hoje (refazvideo / explicavideo)

1. A sessão do terminal faz o trabalho: roteiro, storyboard, scripts. É uma só e vai ficando longa.
2. Cada verificação abre sessões novas `claude -p`, sempre do zero:
   - crítico da chamada (`critico_chamada.py`): 3 votos = 3 sessões;
   - juiz viral (`qa_viral.py`): 3 votos com imagens = 3 sessões, até 6 turnos cada;
   - críticos de gancho e visual (`critico_gancho.py`, `critico_visual.py`): mais sessões.
3. **Retentativa**: se reprovar, o texto é reescrito e roda de novo, com mais 3 sessões do zero (a chamada tem até
   3 rodadas, ou seja, até 9 sessões). Se um modelo falha, o voto roda de novo no modelo de reserva, também do zero.
4. Subagente: só o revisor independente do guia (do zero de propósito).
5. Espera longa (HeyGen): o vigia `continua` abre outra sessão nova que lê o bilhete `CONTINUAR.md`.

Na semana: leitores simulados + juiz = 2.408 sessões; 88–95% do gasto delas é só abrir.

## 6. O que mudaria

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

## 7. Quanto volta

| Mudança | Corte por semana | Situação |
|---|---|---|
| Leitores em galhos | ~6% | estimado |
| Juiz em galhos | ~4% | estimado |
| Tradução em lote | ~3% | medido |
| **Total** | **~13%** | |

O que já se testou e **não** muda o gasto: mudar a pasta, enfileirar, espaçar as chamadas, desligar partes do
prompt do sistema. A versão enxuta `--bare` dá economia mas exige API key, então fica fora (regra: só assinatura).

Em aberto: classificar o terço de "outros"; hábito no terminal (`/clear` ao trocar de assunto, handoff antes de pausa).

## 8. A carga fixa: CLAUDE.md, hooks e plugins (medido em 03/12/2026)

Os testes anteriores já rodavam **sem ferramentas** (`--tools ""`), e tirar as skills (`--disable-slash-commands`)
não mudou nada. Faltava medir o texto que entra em toda sessão. Medido com `kit/medir-entrada.py`
(conta inematds, Sonnet 5.5, pedido "Responda só: ok", 1 sessão por variante; `medicoes/entrada-config.json`):

| Variante | Entrada da sessão (tokens) |
|---|---|
| Pasta vazia, como hoje | 33.309 |
| Sem CLAUDE.md (`CLAUDE_CODE_DISABLE_CLAUDE_MDS=1`) | 12.959 |
| Sem a configuração do usuário (`--setting-sources project,local`: sem CLAUDE.md global, hooks e plugins) | 3.069 |
| Sem CLAUDE.md, memória e configuração do usuário | 2.276 |
| Pasta wifi, como hoje | 45.377 |
| Pasta wifi, sem CLAUDE.md, memória e configuração do usuário | 3.674 |

Leitura: **~20 mil tokens são CLAUDE.md** e **~10 mil são hooks e plugins** (context-mode, superpowers, claude-mem,
avisos...). Uma rotina que não precisa disso abriria com **~3 mil em vez de ~33–45 mil (10–15× menos)**.
Juntando com galhos e lote: menos sessões e cada uma mais leve.

Cuidados antes de aplicar:
- Os hooks de segurança (ex.: `modelo-local-sem-aprovacao`, gancho de lições) moram na configuração do usuário.
  Uma rotina enxuta tem de levar **só esses** de volta (`--settings` com os hooks de segurança).
- A rotina perde as regras globais. Cada rotina precisa das suas regras no próprio pedido (os críticos já trazem).
  Medir que as notas e saídas não pioram antes de ligar.
- 1 medição por variante; o tamanho da entrada é estável, mas repetir antes de usar o número no guia.

## 9. CLAUDE.md em árvore (proposta)

Hoje o CLAUDE.md global tem 38 KB e vai inteiro para toda sessão, inclusive o terminal. Proposta: o CLAUDE.md vira um
**índice curto** (só as regras que valem sempre, como "só assinatura", autor dos commits, não mexer no Vercel) e
cada assunto vai para um arquivo próprio que o agente lê **quando precisa**, como já fazem os runbooks:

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
Cuidado: `@arquivo` dentro do CLAUDE.md **carrega na hora** (não economiza); a árvore tem de ser por caminho que o
agente lê sob demanda. O risco é o agente não ler a regra quando devia; por isso o que é trava dura continua no
índice ou num hook. Medir: tamanho da entrada antes × depois e se as regras continuam sendo seguidas.
