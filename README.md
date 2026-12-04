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
python main.py                   # abre el menú de niveles
python main.py --level 3         # salta el menú
pytest -q                        # tests del modelo y del solver
python docs/build_document.py    # regenera el documento Word
```

### Controles

| Tecla | Acción |
|---|---|
| Flechas (menú) | Elegir nivel |
| Enter / Espacio (menú) | Jugar el nivel |
| Flechas | Mover al patinador |
| Z / Backspace | Deshacer |
| R | Reiniciar nivel |
| S | Mostrar/ocultar solución óptima |
| N / P | Nivel siguiente / anterior |
| Esc | Volver al menú (en el menú: salir) |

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
│   ├── level_01.json
│   ├── level_02.json
│   └── level_03.json
├── frozen_paths/
│   ├── graph.py                # WeightedGraph: G = (V, E, w)
│   ├── level.py                # JSON -> Level (grilla, rocas, inicio, grafo)
│   ├── analysis.py             # conectividad, bipartición, condición de paridad
│   ├── solver.py               # backtracking: camino hamiltoniano de peso máximo
│   └── game/
│       ├── app.py              # loop, reglas R1-R4, HUD, overlay de solución
│       ├── menu.py             # selector de niveles con miniatura
│       ├── config.py           # paleta, tamaño de tile, escala
│       ├── pixel_art.py        # sprites procedurales (patinador, roca, hielo)
│       └── pixel_font.py       # fuente bitmap 3x5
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

`.` hielo, `#` roca, `S` inicio. `weights` sobrescribe el peso de aristas existentes.
Las celdas con preguntas se configuran opcionalmente con `questions`, cada una
con `cell` (fila y columna), `question` y `bonus`. Una respuesta correcta suma
la bonificación indicada; cada pregunta se activa una sola vez por partida.
El popup bloquea el movimiento hasta responder con clic o con las teclas `1`/`2`.
El nivel demostrativo 6x6 está en `levels/level_04.json`.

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
- [ ] Más niveles con dificultad creciente (incluir uno *Imposible* por paridad)
- [ ] Movimientos especiales (saltos/piruetas) como aristas extra con peso propio
- [ ] Sonidos y animación de deslizamiento
- [ ] Migrar a pygbag (loop `async`) y desplegar en GitHub Pages
- [ ] Declarar uso de herramientas de IA en el documento final
