# Frozen Paths: el desafío del patinador

Juego de pistas de hielo en pixel art (inspirado en los acertijos de hielo de Pokémon) donde el patinador debe visitar **cada celda exactamente una vez** maximizando la puntuación. Proyecto final de Matemáticas Discretas I: el motor del juego es un **camino hamiltoniano de peso máximo** sobre un grafo ponderado.

![screenshot](docs/screenshot.png)

> Estado: **juego publicado y funcional en escritorio y navegador**. Versión web:
> [Abrir Frozen Paths](https://daramirezf88.github.io/Frozen-paths-unal/).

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
python main.py                   # abre el título; START -> Tutorial 1
python main.py --show-intro      # reproduce el intro de DALIDI GAMES antes del título
python main.py --level 3         # entra directo al nivel 3
pytest -q                        # tests del modelo y del solver
python docs/build_document.py    # regenera el documento Word
```

### Controles

| Tecla | Acción |
|---|---|
| Cualquier tecla / clic (intro) | Saltar el intro |
| Enter / Espacio / clic en START | Empezar (abre el Tutorial 1) |
| I (pantalla de título) | Ver el intro de DALIDI GAMES |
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

Por defecto el juego abre directamente la pantalla de título, con un botón START que lleva al
primer tutorial. El intro animado de DALIDI GAMES (Dani, Lia y Diego: fondo negro, logo de bloques
de hielo y sonido chiptune original) se conserva: pulsa **I** en el título o ejecuta
`python main.py --show-intro` para verlo. El pingüino guía (inspirado en Piplup) y el
patinador comparten estilo (contorno oscuro, dos tonos por color, ojos grandes). El pingüino
explica cada paso con globos de diálogo que salen de él, hace las preguntas de los
icebergs y avisa si aciertas o fallas. Al completar un nivel aparece un popup con
estrellas (1 a 3 según tu puntaje frente al máximo posible). Un nivel suele tener
**varias** rutas con el puntaje máximo: con S se muestra una de ellas, y cualquier ruta
que iguale ese puntaje cuenta como perfecta. Todo el texto usa una fuente
arcade propia de 5x7 y las teclas en pantalla también se pueden pulsar con el ratón.
Los sonidos y gráficos se generan por código: no hay archivos de imagen ni de audio.

## Modelo matemático (resumen)

- Tablero `T = [R] x [C]`, casillas bloqueadas `B ⊆ T` (rocas y agua).
- Grafo `G = (V, E, w)` con `V = T \ B`, `E` = pares de celdas a distancia Manhattan 1 y `w: E → ℤ⁺` (pesos por nivel).
- Jugada válida: avanzar a un vecino no visitado. Victoria: el camino es hamiltoniano. Puntaje: suma de pesos.
- **Prop. 1**: `G` es bipartito (coloración `(r + c) mod 2`).
- **Prop. 2**: si hay camino hamiltoniano desde `s ∈ A`, entonces `|A| - |B| ∈ {0, 1}` (se usa para marcar niveles como *Viable/Imposible*).
- **Prop. 3**: el backtracking termina y encuentra el óptimo usando podas estructurales y una cota superior.

Desarrollo matemático en [`docs/Frozen_Paths_Documento.docx`](docs/Frozen_Paths_Documento.docx).
Es un borrador de trabajo: falta adaptarlo a la plantilla del curso, completar los datos del
grupo y compartir la versión final en Google Docs.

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
├── pygbag.ini                  # excluye el entorno virtual del paquete web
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

## Estado de entrega

| Fase | Entrega | Contenido |
|---|---|---|
| Aplicación | Implementada para escritorio | Juego Pygame, dos tutoriales, tres niveles, lógica de icebergs, puntaje y ruta óptima |
| Publicación web | Publicada en GitHub Pages | [Abrir Frozen Paths](https://daramirezf88.github.io/Frozen-paths-unal/) |
| Documento | Formato actual, 2 páginas | Nombre agregado; confirmar declaración de IA y compartir copia en Google Docs |
| Video | Pendiente | Video de 3–4 minutos según las instrucciones del curso |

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
- [x] Aplicación de escritorio con cinco niveles (dos tutoriales y tres niveles de juego)
- [x] Modelo matemático, reglas formales y demostraciones en el borrador del documento
- [x] Usar el formato actual y verificar que el documento tenga 2 páginas
- [x] Agregar el nombre proporcionado para el integrante
- [ ] Confirmar la declaración de uso de IA
- [x] Crear y probar localmente la versión web; el equipo confirma que el juego funciona en navegador
- [x] Publicar en GitHub Pages y comprobar el enlace funcional
- [ ] Compartir el documento final en Google Docs
- [ ] Video (3 a 4 min, todos los integrantes)

## TODOs

- [x] Añadir un ciclo asíncrono para navegador y ejecutar allí el solver sin hilos
- [x] Dividir la búsqueda web en lotes para que el ciclo de pantalla siga respondiendo
- [x] Generar localmente el paquete web con `pygbag`
- [x] Confirmar que el build web carga y que el equipo puede jugarlo en navegador
- [x] Desplegar en GitHub Pages y verificar el enlace público
- [ ] Conectar el callback `on_step` del solver a una visualización paso a paso (el callback existe, pero el juego todavía no lo usa)
- [ ] Completar integrantes, plantilla y declaración final de uso de IA en el documento
- [ ] Compartir la versión final del documento en Google Docs y grabar el video requerido

Las mejoras opcionales que no bloquean por sí solas la entrega incluyen agregar movimientos especiales
y niveles adicionales, o mostrar lado a lado la ruta del jugador y una ruta óptima.

## Solver

El solver explora caminos hamiltonianos mediante backtracking y devuelve una ruta de puntaje máximo.
Además de la cota superior basada en la suma de las aristas más pesadas que aún podrían usarse,
descarta prefijos si las celdas restantes quedan desconectadas o si más de una tiene como máximo
un vecino disponible: solo una puede ser el extremo y una celda sin vecinos no puede visitarse.
`Solution.explored` registra los nodos explorados; `on_step` permite
recibir cada estado de búsqueda, pero aún no está conectado a una animación. En escritorio el
juego calcula la ruta óptima en segundo plano; en navegador la búsqueda cede el control entre
lotes de nodos para no congelar la pantalla. En ambos modos, **S** muestra una ruta óptima cuando
está lista.

## Publicación web: estado y pasos pendientes

El repositorio contiene el código fuente público y ya incluye un ciclo asíncrono para navegador
(`Game.run_web()`), seleccionado en la plataforma `emscripten`. El build local se probó en navegador
y el equipo confirmó que el juego funciona. Aún falta desplegarlo y comprobar el enlace público.
Si el build WASM no tiene `pygame.mixer`, el juego continúa sin sonido.

El workflow `.github/workflows/deploy-pages.yml` construye la versión web con Pygbag y la publica
automáticamente al actualizar `main`. GitHub Pages está configurado y la aplicación publicada se
verificó en [este enlace](https://daramirezf88.github.io/Frozen-paths-unal/). Cada actualización
integrada en `main` genera una nueva versión en el mismo enlace.

Para una prueba local, con el entorno Python activado, ejecuta `pygbag main.py`. El archivo
`pygbag.ini` excluye `.venv`: aunque Git lo ignore, Pygbag también inspecciona archivos ignorados por
Git y puede intentar empaquetar WAV de los ejemplos de Pygame. La compilación crea `build/web`;
generar esos archivos por sí solo no confirma que el juego cargue y funcione.

`main.py` importa Pygame directamente para que Pygbag detecte y descargue `pygame-ce` para WASM,
incluso cuando el resto de imports del juego están en otros módulos. En la página local, espera a
que termine la carga y pulsa **AIO ▶** o haz clic en el juego para iniciarlo.
