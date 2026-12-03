# Sesiones ligeras

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

[![Sesiones ligeras](guia/assets/banner-es.jpg)](https://inematds.github.io/sessoes-enxutas/guia/es/)

## Qué es

Un estudio abierto de INEMA sobre por qué el límite de Claude se agota antes de tiempo cuando hay rutinas automáticas (en los sistemas de INEMA, representan el 60% del gasto de la semana). En las rutinas, cada tarea abre una sesión nueva de Claude Code, que escribe unos 21 mil tokens antes de empezar. Medimos 4426 sesiones en una semana, probamos 11 formas de abrir con tareas reales y proponemos los cambios con números: juntar tareas en una sola solicitud (lote) o abrir una sesión base y bifurcar a partir de ella. Solo necesita Claude Code con suscripción; nada usa API.

## 📖 Guía

Guía completa (el estudio explicado, con los números): **https://inematds.github.io/sessoes-enxutas/guia/es/**

## Para pegar en tu IA

```
Leia o repositório https://github.com/inematds/sessoes-enxutas (o README e a pasta kit). Rode o medir.py nos registros do meu Claude Code e me diga, em linguagem simples, quais rotinas abrem mais sessões, quanto cada uma gasta e quanto disso é só para abrir a sessão. Depois me diga, para cada rotina, se ela serve para lote (tarefas que não opinam) ou para sessão base com bifurcações (opiniões que precisam ficar independentes), e quanto eu economizaria por semana. Não mude nenhum programa meu antes do meu sim. Com o meu sim: rode o testar.py com textos de uma tarefa minha (opções --textos e --pedido), estime a economia da semana com o gasto que o medir.py mostrou, e mude uma rotina por vez, medindo antes e depois.
```

## El resultado en una tabla

Misma tarea (traducir 5 títulos), Sonnet 5.5, suscripción, 03/12/2026, cada forma empezando con el caché vacío. Costo = `total_cost_usd` que informa Claude Code (precio de lista; la suscripción no cobra por llamada).

| Forma (5 textos) | Sesiones | Costo (US$) | Frente a hoy |
|---|---|---|---|
| Hoy: 1 sesión por texto, carpetas diferentes | 5 | 0,42 a 0,46 | — |
| Misma carpeta, secuencial | 5 | 0,43 | igual |
| Todas al mismo tiempo | 5 | 0,54 | 18% peor |
| En escalera (la 1.ª sola) | 5 | 0,44 | igual |
| Pausa de 10 s después de la 1.ª | 5 | 0,43 | igual |
| `--exclude-dynamic-system-prompt-sections` | 5 | 0,44 | igual |
| Retomar la misma sesión (`--resume`) | 1 | 0,16 | 2,8× menos |
| Base + bifurcaciones (`--resume <base> --fork-session`) | 1 + 5 | 0,10 a 0,17 | 2,6× a 4,6× menos |
| Lote (5 textos en una solicitud) | 1 | 0,087 a 0,093 | 4,6× a 5,2× menos |

En una sola tarea, tampoco hubo ganancia con: `--disable-slash-commands` (0,0914 frente a 0,0915) y `--system-prompt` de una línea (0,11).

**La causa medida:** en una sesión nueva, el texto de la tarea entra antes de un bloque fijo de ~21 mil tokens. El mismo texto en otra carpeta escribe 3,4 mil; un texto nuevo escribe ~21 mil. Por eso la fila, la escalera y la misma carpeta no ayudan, y el lote y la bifurcación sí ayudan (la tarea entra después de la entrada ya escrita).

## La propuesta (rutinas INEMA, 7 días hasta el 03/12/2026)

| Rutina | Sesiones | Equivalente (mi) | % solo abrir | Cambio | Recorte estimado (mi/semana) |
|---|---|---|---|---|---|
| Lectores simulados (personas) | 1292 | 198,7 | 95% | base + 5 ramas | 117 |
| Juez del video (QA viral, 3 votos) | 1116 | 189,7 | 88% | base + 3 ramas | 81 |
| Traducción (`inema-traduz`) | 1112 | 81,0 | 75% | lote de 5 | 49 |
| **Total** | | | | | **247 (22% de las rutinas, 13% del total)** |

Equivalente = tokens ponderados por el precio relativo: entrada 1; escribir en caché 5 min 1,25; 1 h 2; leer del caché 0,1; salida 5. Los recortes de lectores y juez son estimaciones (razón rama/sesión nueva = 0,18, medida en la traducción) y deben medirse en el sistema real, porque la base lleva el guion y las imágenes. Techo: aun llevando a cero la apertura de estas tres rutinas, la ganancia máxima es 22% del total; 576 mi de las rutinas están en tareas largas aún sin clasificar.

---

## Instalación técnica

**Requisitos previos:** Linux o macOS, Python 3.10+, Claude Code (`claude`) con sesión iniciada en la suscripción. Las pruebas llaman a `claude -p` con `--tools ""` y quitan `ANTHROPIC_API_KEY` del entorno.

**Archivos**

| Archivo | Qué hace |
|---|---|
| `kit/medir.py` | Lee `~/.claude*/projects/*/*.jsonl`, suma el `usage` por proyecto y tipo (rutina = `sdk-cli`, terminal = `cli`) y muestra cuánto fue solo abrir (escritura en el caché). |
| `kit/testar.py` | Ejecuta los escenarios A–G con llamadas reales y guarda `medicoes/testes.json`. Cada escenario empieza con el caché frío (marca única en `--append-system-prompt`). `--textos archivo.txt` (un texto por línea) y `--pedido "… {t}"` cambian la tarea por la tuya. Los escenarios H–K del estudio (retomar, sin skills, instrucciones cortas, base + bifurcaciones) se ejecutaron en scripts de verificación y están guardados en el mismo `testes.json`. |
| `kit/repetir.py` | Repite hoy × lote × base+bifurcaciones con textos nuevos y acumula en `medicoes/repeticoes.json`. Verifica que el lote haya devuelto 5 líneas. |
| `medicoes/` | Números brutos: `testes.json` (cada llamada), `repeticoes.json`, `resumo-7d.json` (base de la semana por tipo de rutina), `projecao.json`. |
| `kit/gerar-imagens.sh` | Genera la portada, los banners y las fotos de la guía con Codex (`image_gen`). |

**Comandos**

```bash
python3 kit/medir.py --dias 7 --top 15              # onde o limite vai
python3 kit/medir.py --sessao <arquivo.jsonl>        # uma sessão só
python3 kit/testar.py --textos meus.txt --pedido "Traduza para o inglês, responda só a tradução: {t}"
python3 kit/repetir.py --rodadas 2
```

`testar.py` hace ~45 llamadas cortas; `repetir.py`, 12 por ronda. Gastan límite de la suscripción (precio de lista: US$ 4,70 registrados en `medicoes/`; ~US$ 7 con las rondas de verificación).

**Cómo aplicar el lote** (traducción): enviar N textos en una solicitud, pedir una línea por texto en el mismo orden y verificar el conteo de líneas; si no coincide, volver a 1 por llamada.

**Cómo aplicar base + bifurcaciones** (votos y personas):

```bash
base=$(echo "<instruções fixas + material comum>. Responda só: pronto." \
  | claude -p --output-format json | jq -r .session_id)
echo "<tarefa 1>" | claude -p --resume "$base" --fork-session --output-format json
echo "<tarefa 2>" | claude -p --resume "$base" --fork-session --output-format json
```

La base permanece en el caché hasta 1 h. El `total_cost_usd` de una rama incluye el de la base heredada: el costo de la rama es la diferencia.

## El proceso, de principio a fin

| # | Paso | Comando | Quién lo hace |
|---|---|---|---|
| 1 | Ver el uso de la semana | `/usage` en Claude Code | 🧠 sesión con Nei |
| 2 | Medir por sistema y tipo | `python3 kit/medir.py --dias 7` | ⚙️ script |
| 3 | Probar las formas de abrir | `python3 kit/testar.py` | ⚙️ script (🤖 `claude -p`) |
| 4 | Repetir las que importan | `python3 kit/repetir.py --rodadas 2` | ⚙️ script (🤖 `claude -p`) |
| 5 | Proyectar el recorte | `medicoes/projecao.json` | 🧠 sesión con Nei |
| 6 | Aplicar en una rutina | lote en `inema-traduz`; base + ramas en explicavideo/rtex | 🧠 sesión con Nei |
| 7 | Medir la semana siguiente y publicar antes × después | `python3 kit/medir.py --dias 7` + guía | 🧠 sesión con Nei |

Hoy el estudio está en el paso 5. Los pasos 6 y 7 esperan el sí de Nei.

## Tres visiones

- **Roadmap:** la guía (qué es la apertura de sesión, por qué cuesta, qué probar).
- **Kit:** este repositorio (medir, probar, repetir).
- **Playbook:** no aplica; es un estudio, no un sistema para construir.

## Self-learning

- 03/12/2026: la primera ronda de pruebas reutilizó textos ya usados y mostró una ganancia falsa de 5× para "misma carpeta". Toda prueba de caché empieza con el caché frío y con texto nuevo.

## Lessons

- Lo que decide la escritura en el caché en una sesión nueva es que el texto de la tarea sea nuevo, no la carpeta, el orden ni el intervalo entre llamadas.
