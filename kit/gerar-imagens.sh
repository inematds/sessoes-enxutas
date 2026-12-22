#!/usr/bin/env bash
# Gera capa, banners (PT/EN/ES, live + grade) e fotos dos perfis do guia — Codex image_gen (assinatura).
set -u
R=~/projetos/sessoes-enxutas
G=~/.claude-inematds/skills/projetos-landing-guia/assets/gerar-banner.sh
mkdir -p $R/guia/assets $R/capa
LOG=$R/medicoes/imagens.log; : > $LOG

node ~/.claude/skills/capa-inema/assets/gerar-capa.cjs --repo $R \
  --title "Sessões enxutas" --cat "Claude Code" \
  --save-raw $R/guia/assets/hero.png --gerador auto >>$LOG 2>&1 &

SIDES="painel de controle de estúdio com dezenas de pequenas janelas de terminal acesas se abrindo ao mesmo tempo, algumas apagando, um medidor de combustível baixando; luz de estúdio limpa, contraluz azul e verde vivo, amarelo só como acento"
banner () { # lang title destaque sub line tiles
  local L=$1; local suf=""; [ "$L" != pt ] && suf="-$L"
  bash $G --repo $R --title "$2" --destaque "$3" --sub "$4" --line "$5" --tiles "$6" --sides "$SIDES" \
    $( [ "$L" != pt ] && echo "--lang $L" ) --saida banner$suf >>$LOG 2>&1 &
  bash $G --repo $R --title "$2" --destaque "$3" --sub "$4" --line "$5" --tiles "$6" --estilo grade \
    $( [ "$L" != pt ] && echo "--lang $L" ) --saida banner-grade$suf >>$LOG 2>&1 &
}
banner pt "SESSÕES ENXUTAS" "ENXUTAS" "O limite rende mais quando a rotina abre menos sessões" \
  "Medido nas rotinas reais: abrir sessão custa mais que a tarefa" \
  "Medir o gasto,O que custa abrir,11 jeitos testados,Lote e bifurcação,Proposta com números,Aplicar e medir de novo"
banner en "LEAN SESSIONS" "LEAN" "Your limit lasts longer when routines open fewer sessions" \
  "Measured on real routines: opening a session costs more than the task" \
  "Measure the spend,What opening costs,11 ways tested,Batch and fork,Proposal with numbers,Apply and measure again"
banner es "SESIONES LIGERAS" "LIGERAS" "El límite rinde más cuando la rutina abre menos sesiones" \
  "Medido en rutinas reales: abrir sesión cuesta más que la tarea" \
  "Medir el gasto,Lo que cuesta abrir,11 formas probadas,Lote y bifurcación,Propuesta con números,Aplicar y medir otra vez"

foto () { # nome prompt
  ( cd $R && echo "Gere UMA imagem com a ferramenta image_gen e salve em $R/guia/assets/$1.png. Proporção 3:2, sem NENHUM texto, letra ou logo na imagem. Estilo publicidade de impacto: herói nítido, luz de estúdio com contraluz, cor viva, amarelo só como acento, nada de banho âmbar ou sépia. Cena: $2" \
    | timeout 600 codex exec ${INEMA_CODEX_IMAGEM:+-m "$INEMA_CODEX_IMAGEM"} --skip-git-repo-check --sandbox workspace-write - >>$LOG 2>&1 ) &
}
foto quem-criador "criador de conteúdo brasileiro de 40 anos no estúdio caseiro, olhando o celular com aviso de limite atingido, atrás dele um monitor com vários vídeos renderizando sozinhos"
foto quem-dev "desenvolvedora de 30 anos diante de dois monitores com muitos terminais abertos em grade, organizando-os numa fila, expressão concentrada"
foto quem-gestor "gestor de equipe pequena numa sala de reunião clara, apontando para um gráfico de barras na tela que mostra um gasto caindo"
wait
for f in quem-criador quem-dev quem-gestor; do
  [ -f $R/guia/assets/$f.png ] && ffmpeg -y -loglevel error -i $R/guia/assets/$f.png -vf scale=760:-1 -q:v 4 $R/guia/assets/$f.jpg && rm $R/guia/assets/$f.png
done
[ -f $R/guia/assets/hero.png ] && ffmpeg -y -loglevel error -i $R/guia/assets/hero.png -vf scale=1000:-1 -q:v 4 $R/guia/assets/hero.jpg
echo FIM >>$LOG
ls -la $R/guia/assets $R/capa >>$LOG
