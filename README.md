# Frozen Paths: el desafío del patinador

Juego de pistas de hielo en pixel art (inspirado en los acertijos de hielo de Pokémon) donde el patinador debe visitar **cada celda exactamente una vez** maximizando la puntuación. Proyecto final de Matemáticas Discretas I: el motor del juego es un **camino hamiltoniano de peso máximo** sobre un grafo ponderado.

![screenshot](docs/screenshot.png)

> Estado: **POC** (prueba de concepto).

## Instalación

Requiere Python 3.10 o superior.

**Opción A: conda**

```bash
conda env create -f environment.yml
conda activate frozen-paths
```

**Opción B: pip + venv (sin conda)**

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Ejecutar

```bash
python main.py                   # intro de DALIDI GAMES, título y START -> Tutorial 1
python main.py --skip-intro      # empieza en la pantalla de título
python main.py --level 3         # entra directo al nivel 3
pytest -q                        # tests del modelo y del solver
python docs/build_document.py    # regenera el documento Word
```

### Controles

| Tecla | Acción |
|---|---|
| Cualquier tecla / clic (intro) | Saltar el intro |
| Enter / Espacio / clic en START | Empezar (abre el Tutorial 1) |
| Enter / Espacio (globo del pingüino) | Siguiente página del tutorial (Esc la salta) |
| Flechas | Mover al patinador |
| V / F | Responder la pregunta de lógica (Esc la cancela) |
| Enter (nivel completado) | Siguiente nivel (R repite) |
| Flechas + Enter (menú) | Elegir y jugar un nivel |
| Z / Backspace | Deshacer |
| R | Reiniciar nivel |
| S | Mostrar/ocultar una ruta de puntaje máximo |
| N / P | Nivel siguiente / anterior |
| Esc | Volver al menú (en el menú: salir) |

Al abrir el juego aparece el intro animado de DALIDI GAMES (DAni, LIa y DIego: fondo negro,
logo de bloques de hielo y sonido chiptune original), luego la pantalla de título con un solo botón
START que lleva directo al primer tutorial. El pingüino guía (inspirado en Piplup) y el
patinador comparten estilo (contorno oscuro, dos tonos por color, ojos grandes). El pingüino
explica cada paso con globos de diálogo que salen de él, hace las preguntas de los
icebergs y avisa si aciertas o fallas. Al completar un nivel aparece un popup con
estrellas (1 a 3 según tu puntaje frente al máximo posible). Un nivel suele tener
**varias** rutas con el puntaje máximo: con S se muestra una de ellas, y cualquier ruta
que iguale ese puntaje cuenta como perfecta. Todo el texto usa una fuente
arcade propia de 5x7 y las teclas en pantalla también se pueden pulsar con el ratón.
Los sonidos y gráficos se generan por código: no hay archivos de imagen ni de audio.

## Modelo matemático (resumen)

- Tablero `T = [R] x [C]`, rocas `B ⊆ T`.
- Grafo `G = (V, E, w)` con `V = T \ B`, `E` = pares de celdas a distancia Manhattan 1 y `w: E → ℤ⁺` (pesos por nivel).
- Jugada válida: avanzar a un vecino no visitado. Victoria: el camino es hamiltoniano. Puntaje: suma de pesos.
- **Prop. 1**: `G` es bipartito (coloración `(r + c) mod 2`).
- **Prop. 2**: si hay camino hamiltoniano desde `s ∈ A`, entonces `|A| - |B| ∈ {0, 1}` (se usa para marcar niveles como *Viable/Imposible*).
- **Prop. 3**: el backtracking (con poda por cota superior) termina y encuentra el óptimo.

Detalle completo y demostraciones en [`docs/Frozen_Paths_Documento.docx`](docs/Frozen_Paths_Documento.docx).

## Estructura del proyecto

```
frozen-paths/
├── main.py                     # punto de entrada (pygame)
├── environment.yml             # entorno conda
├── requirements.txt            # entorno pip (sin conda)
├── levels/                     # niveles en JSON
│   ├── level_01.json           # Tutorial 1: movimiento, nodos y pesos
│   ├── level_02.json           # Tutorial 2: icebergs y preguntas de lógica
│   ├── level_03.json           # Nivel 1: ruta del glaciar
│   ├── level_04.json           # Nivel 2: el puente de hielo (dos islas)
│   └── level_05.json           # Nivel 3: escalera del glaciar
├── frozen_paths/
│   ├── graph.py                # WeightedGraph: G = (V, E, w)
│   ├── level.py                # JSON -> Level (grilla, rocas, inicio, grafo)
│   ├── analysis.py             # conectividad, bipartición, condición de paridad
│   ├── solver.py               # backtracking: camino hamiltoniano de peso máximo
│   ├── logic.py                # fórmulas, tablas de verdad y generador de preguntas
│   └── game/
│       ├── app.py              # loop, reglas R1-R4, HUD, pingüino guía, popups
│       ├── intro.py            # intro animado del estudio DALIDI GAMES
│       ├── menu.py             # selector de niveles con miniatura
│       ├── ui.py               # teclas, botones, paneles y globos de diálogo
│       ├── config.py           # paleta, tamaño de tile, escala, medidas
│       ├── audio.py            # sonidos chiptune sintetizados localmente
│       ├── pixel_art.py        # sprites procedurales (patinador, pingüino, roca, hielo)
│       └── pixel_font.py       # fuente arcade 5x7 (tildes, flechas, símbolos lógicos)
├── tests/                      # pytest: nivel, análisis, solver
└── docs/
    ├── build_document.py       # genera el Word con python-docx
    ├── Frozen_Paths_Documento.docx
    └── screenshot.png
└── notes/
    └── MANUAL_CODIGO.md        # explicación del código (interno, no entregable)
```

### Formato de nivel

```json
{
  "name": "La roca solitaria",
  "grid": [".S..", ".#..", "....", "...."],
  "default_weight": 1,
  "weights": [{"a": [0, 2], "b": [0, 3], "w": 4}]
}
```

`.` hielo, `#` roca, `~` agua, `S` inicio, `?` **iceberg**. La roca y el agua no son vértices; el agua
se dibuja como lago y sirve para dar formas no rectangulares (islas, escaleras, puentes). `weights`
sobrescribe el peso de aristas existentes.

## Icebergs lógicos (`?`)

Una celda `?` es un pedazo de iceberg que tapa el hielo (sigue siendo un vértice del grafo, así que el análisis de paridad y el solver no cambian). Al intentar entrar, el pingüino hace una pregunta de lógica proposicional: muestra los datos (si los hay), la fórmula en símbolos, cómo se lee y la pregunta. Se responde con **V** (verdadero) o **F** (falso): si acierta, el hielo se rompe y el patinador avanza; si falla, el iceberg sigue ahí, suma un *fallo* y la siguiente vez sale otra pregunta. Las celdas `?` **adyacentes forman un solo iceberg**: una respuesta correcta rompe todas sus celdas a la vez.

Las respuestas **no están escritas en ningún lado**: `frozen_paths/logic.py` arma cada pregunta al azar y la respuesta sale de evaluar la fórmula (tablas de verdad). Tipos, tomados del Apéndice A del libro:

| Tipo | Ejemplo | Fuente |
|---|---|---|
| `valor` | «SUPONGA QUE P ES VERDADERA Y Q FALSA. ¿Es verdadero SI P ENTONCES Q?» o con hechos concretos («SI 7 ES PAR ENTONCES 3 ES MAYOR QUE 5») | Fig. A.1, Obs. A.6 (antecedente falso), Ej. A.7 |
| `equivalencia` | «¿Son equivalentes `SI P ENTONCES Q` y `(NO P) O Q`?» | Ej. A.4, A.5, Ejercicios 1, 2, 3(k) |
| `tautologia` | «¿Es verdadera para cualquier valor de P y Q: `P O (NO P)`?» | Ejercicio 3 |

Para añadir un tipo nuevo: escribir un método `_nombre` en `QuestionGenerator` que devuelva una `Question` con `answer` calculada por `evaluate`, `equivalent` o `is_tautology`, y agregar `"nombre"` a `KINDS`.

## Plan de implementación

| Fase | Entrega | Contenido |
|---|---|---|
| 1. POC | Semana 15 (avance, dic 07) | Modelo de grafo, solver, chequeo de paridad, tablero jugable, documento preliminar |
| 2. Juego | Semana 16 | Visualización animada del solver, más niveles, pantalla de resultados jugador vs óptimo |
| 3. Publicación | Semana 16 | Build web con `pygbag` en GitHub Pages (la rúbrica pide enlace funcional) |
| 4. Entrega final | Semana 16 (dic 14) | Documento final (2 a 3 págs., plantilla del curso), video de 3 a 4 min |

## Checklist

### POC
- [x] Grafo ponderado `G = (V, E, w)` desde nivel JSON
- [x] Validación de niveles (inicio, filas, pesos en aristas existentes)
- [x] Chequeo de conectividad y bipartición (condición necesaria)
- [x] Solver backtracking con poda por cota superior
- [x] Tablero pygame en pixel art con movimiento manual, deshacer y reinicio
- [x] Menú de selección de niveles (miniatura, viabilidad, mejor puntaje)
- [x] Overlay de la solución óptima y comparación de puntaje
- [x] Tests con pytest
- [x] Documento Word preliminar con definiciones y demostraciones
- [x] Icebergs lógicos: preguntas de lógica proposicional generadas y resueltas por programa

### Entrega final
- [ ] Visualización paso a paso del backtracking (`on_step` en `solver.py`)
- [ ] Build web (pygbag) y enlace en GitHub Pages
- [ ] Documento adaptado a la plantilla del curso (2 a 3 páginas)
- [ ] Video (3 a 4 min, todos los integrantes)

## TODOs

- [ ] Agregar integrantes del grupo (README y documento)
- [ ] Animación del solver explorando rutas (hook `on_step` ya disponible)
- [ ] Poda adicional: descartar si las celdas no visitadas quedan desconectadas
- [ ] Pantalla final: ruta del jugador vs ruta óptima lado a lado
- [ ] Más niveles con dificultad creciente (ya hay 3 niveles además de los tutoriales; falta uno *Imposible* por paridad)
- [ ] Movimientos especiales (saltos/piruetas) como aristas extra con peso propio
- [x] Sonidos y animación de deslizamiento
- [ ] Migrar a pygbag (loop `async`) y desplegar en GitHub Pages
- [ ] Declarar uso de herramientas de IA en el documento final
