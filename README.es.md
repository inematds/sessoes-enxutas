# Sesiones ligeras

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

[![Sesiones ligeras](guia/assets/banner-es.jpg)](https://inematds.github.io/sessoes-enxutas/guia/es/)

## Qué es

Un estudio abierto de INEMA sobre por qué el límite de Claude se agota antes de tiempo cuando hay rutinas automáticas (en los sistemas de INEMA, representan el 60% del gasto de la semana). En las rutinas, cada tarea abre una sesión nueva de Claude Code, que escribe unos 21 mil tokens antes de empezar. Medimos 4426 sesiones en una semana, probamos 11 maneras de abrir con tareas reales y proponemos los cambios con números: juntar tareas en una sola solicitud (lote) o abrir una sesión base y bifurcarla. Solo necesita Claude Code con la suscripción; nada usa API.

## 📖 Guía

Guía completa (el estudio explicado, con los números): **https://inematds.github.io/sessoes-enxutas/guia/es/**

## Para pegar en tu IA

```
Lee el repositorio https://github.com/inematds/sessoes-enxutas (el README y la carpeta kit). Ejecuta medir.py sobre los registros de mi Claude Code y dime, en lenguaje sencillo, qué rutinas abren más sesiones, cuánto gasta cada una y cuánto de eso es solo para abrir la sesión. Después dime, para cada rutina, si sirve para lote (tareas que no opinan) o para sesión base con bifurcaciones (opiniones que deben permanecer independientes), y cuánto ahorraría por semana. No cambies ningún programa mío antes de mi sí. Con mi sí: ejecuta testar.py con textos de una tarea mía (opciones --textos y --pedido), estima el ahorro de la semana con el gasto que mostró medir.py, y cambia una rutina a la vez, midiendo antes y después.
```

## El resultado en una tabla

Misma tarea (traducir 5 títulos), Sonnet 5.5, suscripción, 03/12/2026, cada forma empezando con el caché vacío. Costo = `total_cost_usd` que informa Claude Code (precio de lista; la suscripción no cobra por llamada).

| Forma (5 textos) | Sesiones | Costo (US$) | Frente a hoy |
|---|---|---|---|
| Hoy: 1 sesión por texto, carpetas distintas | 5 | 0.42 a 0.46 | — |
| Misma carpeta, secuencial | 5 | 0.43 | igual |
| Todas al mismo tiempo | 5 | 0.54 | 18% peor |
| En escalera (la 1.ª sola) | 5 | 0.44 | igual |
| Pausa de 10 s después de la 1.ª | 5 | 0.43 | igual |
| `--exclude-dynamic-system-prompt-sections` | 5 | 0.44 | igual |
| Retomar la misma sesión (`--resume`) | 1 | 0.16 | 2.8× menos |
| Base + bifurcaciones (`--resume <base> --fork-session`) | 1 + 5 | 0.10 a 0.17 | 2.5× a 4.2× menos |
| Lote (5 textos en una solicitud) | 1 | 0.087 a 0.093 | 4.8× a 4.9× menos |

En una sola tarea, tampoco hubo ganancia con: `--disable-slash-commands` (0.0914 contra 0.0915) y `--system-prompt` de una línea (0.11).

**La causa medida:** en una sesión nueva, el texto de la tarea entra antes de un bloque fijo de ~21 mil tokens. El mismo texto en otra carpeta escribe 3.4 mil; un texto nuevo escribe ~21 mil. Por eso la fila, la escalera y la misma carpeta no ayudan, y el lote y la bifurcación sí ayudan (la tarea entra después de la entrada ya escrita).

## La propuesta (rutinas INEMA, 7 días hasta el 03/12/2026)

| Rutina | Sesiones | Equivalente (M) | % solo abrir | Cambio | Recorte estimado (M/semana) |
|---|---|---|---|---|---|
| Lectores simulados (personas) | 1292 | 198.7 | 95% | base + 5 ramas | 117 |
| Juez del video (QA viral, 3 votos) | 1116 | 189.7 | 88% | base + 3 ramas | 81 |
| Traducción (`inema-traduz`) | 1112 | 81.0 | 75% | lote de 5 | 49 |
| **Total** | | | | | **247 (22% de las rutinas, 13% del total)** |

Equivalente = tokens ponderados por el precio relativo: entrada 1; escribir en el caché de 5 min 1.25; de 1 h 2; leer del caché 0.1; salida 5. Los recortes de lectores y juez son estimaciones (razón rama/sesión nueva = 0.18, medida en la traducción) y deben medirse en el sistema real, porque la base lleva el guion y las imágenes. Techo: aunque se elimine la apertura de estas tres rutinas, la ganancia máxima es 22% del total; 576 M de las rutinas están en tareas largas aún sin clasificar.

---

## Lo que carga toda sesión antes de empezar (medido el 03/12/2026)

Sesión nueva, pedido "Responda só: ok", Sonnet 5.5, cuenta de la suscripción (`kit/medir-entrada.py`, `medicoes/entrada-config.json`):

| Sesión nueva | Tokens en la entrada |
|---|---|
| Con herramientas y skills (como en la terminal) | 47.482 |
| Sin la lista de skills (`--disable-slash-commands`) | 34.880 |
| Sin herramientas (`--tools ""`) | 33.309 |
| Sin herramientas y sin CLAUDE.md (`CLAUDE_CODE_DISABLE_CLAUDE_MDS=1`) | 12.959 |
| Sin herramientas y sin la configuración personal: CLAUDE.md global, hooks y plugins (`--setting-sources project,local`) | 3.069 |
| Rutina liviana: herramientas + solo el hook de seguridad (`--settings seguranca.json`) | 16.328 |
| Rutina liviana: herramientas + solo el hook de seguridad, sin skills | 13.054 |
| Carpeta con CLAUDE.md y memoria grandes, sin herramientas | 45.377 |

Partes: **reglas (CLAUDE.md y memoria) ~20 mil**, **lista de skills ~12,6 mil**, **hooks y plugins ~10 mil**, resto ~5 mil. Sin herramientas la lista de skills ni siquiera entra; por eso `--disable-slash-commands` no cambiaba nada en las pruebas sin herramientas.

### Lo que señala `/usage`

`claude -p "/usage"` se ejecuta fuera de la pantalla interactiva (línea base en `medicoes/usage-2026-12-03.txt`). Máquina entera, 7 días hasta el 03/12/2026, 2.030 sesiones; las franjas se superponen:

| Franja del uso | Lo que dice | Lo que propone el estudio |
|---|---|---|
| 69% | muchas sesiones al mismo tiempo (hasta 60) | lote y ramas |
| 60% | sesiones que no se limpian al cambiar de tema | `/clear` al cambiar de tema |
| 41% | CLAUDE.md global con 9 mil tokens por pedido | CLAUDE.md liviano, en árbol |
| 11% | subagentes `general-purpose` | revisar el modelo de ellos |
| 5% | una skill de guía (13% en las últimas 24 h) | partes en un modelo más barato |

## Kits (en construcción)

Los kits miden y proponen; nada cambia sin el sí del dueño y sin medir antes y después.

1. **Auditoría semanal:** `/usage` de las cuentas + carga de una sesión nueva + lo que creció (reglas, skills globales, rutinas nuevas). Solo lee y reporta.
2. **Configuración de Claude y de Codex:** mide reglas y skills, separa las skills en global, proyecto y reserva, propone el CLAUDE.md/AGENTS.md en árbol. **Seguridad primero: las reglas de seguridad y los bloqueos duros quedan en el CLAUDE.md y en el AGENTS.md, y los hooks de seguridad nunca se quitan.** Una prueba con cada bloqueo pasa antes y después, si no, no se cambia.
3. **Optimizador de sistemas:** encuentra dónde un sistema abre sesiones (`claude -p`, `codex exec`, subagentes), mide y clasifica en lote, ramas o desde cero; propone el cambio con una llave de encendido y apagado.

Explicación completa, en 9 secciones: [FLUXO-E-PROPOSTA.md](FLUXO-E-PROPOSTA.md).

## Instalación técnica

**Requisitos previos:** Linux o macOS, Python 3.10+, Claude Code (`claude`) con sesión iniciada en la suscripción. Las pruebas llaman a `claude -p` con `--tools ""` y quitan `ANTHROPIC_API_KEY` del entorno.

**Archivos**

| Archivo | Qué hace |
|---|---|
| `kit/medir.py` | Lee `~/.claude*/projects/*/*.jsonl`, suma el `usage` por proyecto y tipo (rutina = `sdk-cli`, terminal = `cli`) y muestra cuánto fue solo abrir (escritura en el caché). La separación por tipo de rutina usada en la guía (traducción, juez, lectores) se hizo por el primer mensaje de cada sesión (`medicoes/resumo-7d.json`); pide a tu IA que haga lo mismo con las tuyas. |
| `kit/testar.py` | Ejecuta los escenarios A–G con llamadas reales y guarda `medicoes/testes.json`. Cada escenario empieza con el caché frío (marca única en `--append-system-prompt`). `--textos arquivo.txt` (un texto por línea) y `--pedido "… {t}"` cambian la tarea por la tuya. Los escenarios H–K del estudio (retomar, sin skills, instrucciones cortas, base + bifurcaciones) se ejecutaron en scripts de verificación y están guardados en el mismo `testes.json`. |
| `kit/repetir.py` | Repite hoy × lote × base+bifurcaciones con textos nuevos y acumula en `medicoes/repeticoes.json`. Verifica que el lote haya vuelto con 5 líneas. |
| `medicoes/` | Números en bruto: `testes.json` (cada llamada), `repeticoes.json`, `resumo-7d.json` (base de la semana por tipo de rutina), `projecao.json`. |
| `kit/medir-entrada.py` | Mide cuántos tokens carga una sesión nueva en 6 variantes (con y sin CLAUDE.md, memoria, hooks y plugins) y graba `medicoes/entrada-config.json`. |
| `kit/gerar-imagens.sh` | Genera portada, banners y fotos de la guía con Codex (`image_gen`). |

**Comandos**

```bash
python3 kit/medir.py --dias 7 --top 15              # adónde va el límite
python3 kit/medir.py --sessao <arquivo.jsonl>        # una sola sesión
python3 kit/testar.py --textos meus.txt --pedido "Traduce al inglés, responde solo la traducción: {t}"
python3 kit/repetir.py --rodadas 2
python3 kit/medir-entrada.py medicoes/entrada-config.json   # carga fija de una sesión nueva
claude -p "/usage"                                        # límite de la suscripción, sin pantalla interactiva
```

`testar.py` hace ~45 llamadas cortas; `repetir.py`, 12 por ronda. Gastan límite de la suscripción (precio de lista: US$ 4.66 registrados en `medicoes/`; ~US$ 7 con las rondas de verificación).

**Cómo aplicar el lote** (traducción): enviar N textos en una solicitud, pedir una línea por texto en el mismo orden y verificar el conteo de líneas; si no coincide, volver a 1 por llamada.

**Cómo aplicar base + bifurcaciones** (votos y personas):

```bash
base=$(echo "<instrucciones fijas + material común>. Responde solo: listo." \
  | claude -p --output-format json | jq -r .session_id)
echo "<tarea 1>" | claude -p --resume "$base" --fork-session --output-format json
echo "<tarea 2>" | claude -p --resume "$base" --fork-session --output-format json
```

La base permanece en el caché hasta 1 h. El `total_cost_usd` de una rama incluye el de la base heredada: el costo de la rama es la diferencia.

## El proceso, de principio a fin

| # | Paso | Comando | Quién lo hace |
|---|---|---|---|
| 1 | Ver el uso de la semana | `/usage` en Claude Code | 🧠 sesión con Nei |
| 2 | Medir por sistema y tipo | `python3 kit/medir.py --dias 7` | ⚙️ script |
| 3 | Probar las formas de abrir | `python3 kit/testar.py` | ⚙️ script (🤖 `claude -p`) |
| 4 | Repetir las que importan | `python3 kit/repetir.py --rodadas 2` | ⚙️ script (🤖 `claude -p`) |
| 4b | Medir la carga fija | `python3 kit/medir-entrada.py medicoes/entrada-config.json` | ⚙️ script (🤖 `claude -p`) |
| 5 | Proyectar el recorte | `medicoes/projecao.json` | 🧠 sesión con Nei |
| 6 | Aplicar en una rutina | lote en `inema-traduz`; base + ramas en explicavideo/rtex | 🧠 sesión con Nei |
| 7 | Medir la semana siguiente y publicar antes × después | `python3 kit/medir.py --dias 7` + guía | 🧠 sesión con Nei |

Hoy el estudio está en el paso 5, con la carga fija medida (4b) y los kits en construcción. Los pasos 6 y 7 esperan el sí de Nei.

## Tres visiones

- **Roadmap:** la guía (qué es la apertura de sesión, por qué cuesta, qué probar).
- **Kit:** este repositorio (medir, probar, repetir).
- **Playbook:** no aplica; es un estudio, no un sistema para construir.

## Self-learning

- 03/12/2026: la primera ronda de pruebas reutilizó textos ya usados y mostró una ganancia falsa de 5× para "misma carpeta". Toda prueba de caché empieza con el caché frío y con texto nuevo.

## Lessons

- Lo que decide la escritura en el caché en una sesión nueva es que el texto de la tarea sea nuevo, no la carpeta, el orden ni el intervalo entre llamadas.
- La prueba de skills tiene que correr con las herramientas encendidas: sin la herramienta Skill la lista no entra y la prueba muestra una ganancia cero falsa.
