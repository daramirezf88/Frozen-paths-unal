# Manual del código (uso interno, no entregable)

Guía para entender cómo está construido Frozen Paths y poder responder preguntas de verificación sobre el código. Está pensada para leerse de arriba hacia abajo con el proyecto abierto en PyCharm.

---

## 1. Idea general en una frase

Un nivel (archivo JSON) se convierte en un **grafo ponderado**; el jugador construye un **camino** moviéndose por ese grafo; gana si el camino es **hamiltoniano**; el solver busca el camino hamiltoniano de **peso máximo** con backtracking.

## 2. Arquitectura por capas

```
levels/*.json  ──►  level.py  ──►  graph.py (WeightedGraph)
                                         │
                       ┌─────────────────┼──────────────────┐
                       ▼                 ▼                  ▼
                 analysis.py        solver.py         game/app.py
                 (¿es posible?)     (óptimo)          (jugar y dibujar)
                                                          │
                     game/intro.py, menu.py, ui.py, pixel_art.py, pixel_font.py, audio.py, config.py
```

- **Capa matemática** (`graph.py`, `level.py`, `analysis.py`, `solver.py`): no importa pygame. Se puede usar y probar sin ventana. Es lo que se evalúa en "rigor" y "fidelidad al modelo".
- **Capa de juego** (`frozen_paths/game/`): solo dibuja y traduce teclas en operaciones sobre el modelo. No decide reglas por su cuenta: cada regla llama al grafo.

Esta separación es importante para la rúbrica: *"si se quita el modelo matemático, el juego no debe poder funcionar"*. Aquí, sin `WeightedGraph` no hay forma de validar un movimiento.

## 3. Flujo de ejecución

1. `python main.py` ejecuta `main()`.
2. `list_levels("levels")` devuelve los `level_*.json` ordenados.
3. `Game(...)` inicializa pygame, construye los sprites y **carga todos los niveles** (`load_level`) calculando su viabilidad (`hamiltonian_path_feasible`).
4. Si no se pasó `--level`, reproduce el intro de DALIDI GAMES (DAni, LIa, DIego) (`mode = "intro"`, se salta con cualquier tecla o clic), luego la pantalla de título (`mode = "splash"`) con un solo botón START que abre directamente el Tutorial 1. Con `--skip-intro` empieza en el título; con `--level N` entra directo al nivel.
5. `Game.run()` es el loop principal (30 FPS):
   - lee eventos de teclado y los manda a `handle_key`;
   - llama `draw()`;
   - `clock.tick(FPS)` limita la velocidad.

## 4. Módulos de la capa matemática

### 4.1 `graph.py`: el grafo `G = (V, E, w)`

```python
Cell = tuple[int, int]  # (fila, columna)
```

`WeightedGraph` guarda:
- `vertices`: conjunto `V`.
- `adjacency`: diccionario de diccionarios, `adjacency[u][v] = w(u, v)`. Es una **lista de adyacencia con pesos**.

Métodos clave:

| Método | Significado matemático |
|---|---|
| `add_edge(u, v, w)` | agrega `{u, v}` a `E` con peso `w`. Guarda ambos sentidos porque el grafo es **no dirigido**. |
| `has_edge(u, v)` | `{u, v} ∈ E` |
| `neighbors(v)` | `N(v)` con sus pesos |
| `edges()` | recorre `E` una sola vez (usa `u < v` para no repetir) |
| `max_weight()` | `w_max`, usado por la poda del solver |

**Pregunta típica:** *¿por qué lista de adyacencia y no matriz?* Porque el grafo es muy disperso (cada celda tiene a lo sumo 4 vecinos). La matriz sería de `|V|²` casi toda en cero.

### 4.2 `level.py`: del JSON al grafo

Formato del nivel:

```json
{
  "name": "La roca solitaria",
  "grid": [".S..", ".#..", "....", "...."],
  "default_weight": 1,
  "weights": [{"a": [0, 2], "b": [0, 3], "w": 4}]
}
```

`parse_level(data)` hace, en orden:

1. Recorre la grilla. `#` (roca) y `~` (agua) van a `blocked` (`B`); el agua además se guarda en `level.water` solo para dibujarla. Cualquier otra celda es vértice (`V = T \ B`). `S` marca el inicio `s`.
2. Para cada vértice, mira los 4 vecinos (`DIRECTIONS`). Si el vecino también es vértice, crea la arista con `default_weight`. Esto implementa literalmente `E = {{u, v} : |u₁ − v₁| + |u₂ − v₂| = 1}`.
3. Sobrescribe los pesos listados en `weights`. Si alguien define un peso sobre una arista que no existe (por ejemplo atravesando una roca), lanza `ValueError`: el nivel estaría mal formado.

Devuelve un `Level` (dataclass) con `name, rows, cols, start, blocked, graph`.

### 4.3 `analysis.py`: ¿el nivel tiene solución?

- `is_connected(graph, start)`: BFS desde `s`. Si no alcanza todos los vértices, no puede haber camino hamiltoniano.
- `bipartition(graph)`: BFS que colorea 0/1 alternando. Si encuentra una arista con ambos extremos del mismo color, el grafo no es bipartito y devuelve `None`. En una grilla **siempre** es bipartito (Proposición 1 del documento), pero el código no lo asume: lo verifica.
- `hamiltonian_path_feasible(graph, start)`: aplica la **Proposición 2**. Si `s` está en la parte `P` y la otra es `Q`, exige `|P| = |Q|` o `|P| = |Q| + 1`.

Ojo: es condición **necesaria, no suficiente**. "Viable" significa "no se descarta por paridad", no "seguro tiene solución". La garantía real la da el solver.

Ejemplo rápido: tablero 3x3 sin rocas, inicio en `(0, 1)`. Colores: 5 celdas con `(r + c)` par y 4 impar. `(0, 1)` es impar, así que `|P| = 4 < |Q| = 5`: imposible. Está en `tests/test_analysis.py`.

### 4.4 `solver.py`: backtracking con poda

```python
def solve(graph, start, on_step=None) -> Solution | None
```

Estado de la búsqueda:
- `path`: camino actual (lista), `visited`: mismo contenido como `set` para preguntar "¿ya pasé por aquí?" en O(1).
- `best_path`, `best_score`: mejor solución completa encontrada.
- `explored`: cuántos nodos del árbol de búsqueda se visitaron (sirve para mostrar el costo).

La función interna `backtrack(current, score)`:

1. Si `len(path) == total`, el camino es hamiltoniano: si mejora, se guarda una **copia** (`list(path)`), porque `path` se seguirá modificando.
2. **Poda por cota superior**: faltan `remaining` aristas; en el mejor caso cada una vale `w_max`. Si `score + remaining * w_max <= best_score`, ninguna extensión puede superar al mejor y se corta la rama.
3. Para cada vecino no visitado: **elegir** (`append`, `add`), **explorar** (recursión), **deshacer** (`pop`, `remove`). Ese patrón de tres pasos es el backtracking.

Si nunca se completó un camino, `best_score` sigue en `-1` y se devuelve `None`.

`on_step` es un *hook* opcional: se llama en cada nodo explorado con el camino y el puntaje. Hoy no se usa; está pensado para la animación del solver (TODO).

**Complejidad:** exponencial en el peor caso (el problema es NP-completo). En el nivel 3 (23 celdas) explora unos 5 000 nodos, instantáneo. Tableros de más de ~7x7 pueden volverse lentos.

## 5. Módulos de la capa de juego

### 5.1 `config.py`

Constantes visuales. Lo importante:
- `TILE = 16`: cada celda mide 16x16 "píxeles de arte".
- `SCALE = 4`: cada píxel de arte se ve como 4x4 en pantalla.
- `HUD_HEIGHT`, `FOOTER_HEIGHT`, `SIDE_W`, `MIN_WIDTH`, `MIN_HEIGHT`: medidas del lienzo. La ventana es **fija** para todas las pantallas (se calcula con el tablero más grande), así no cambia de tamaño al pasar de nivel.
- `PALETTE`: paleta limitada (estética pixel art). Cambiar un color aquí lo cambia en todo el juego.

### 5.2 Técnica de pixel art (cómo se logra el look)

Todo se dibuja en un `Surface` pequeño llamado `canvas` (unos 254x164) y al final se escala con `pygame.transform.scale`, que usa **vecino más cercano**: los píxeles se agrandan sin suavizarse, por eso se ven nítidos y cuadrados. El escalado va a una superficie intermedia (`scaled`) que luego se copia a la ventana: en macOS la ventana tiene canal alfa y así queda opaca. El texto es la única excepción: se dibuja después, directamente en la ventana (ver 5.4).

### 5.3 `pixel_art.py`: sprites sin archivos de imagen

- `SKATER`, `ICEBERG` y `ROCK` son listas de 16 strings de 16 caracteres. Cada letra es un color (`COLOR_KEYS`), `.` es transparente.
- El patinador tiene dos tamaños con el mismo estilo que el pingüino: 16x16 en el tablero (`SKATER_HALF`) y 32x32 en el título y el final (`SKATER_BIG_HALF`, con la cola de la bufanda en `SCARF_TAIL`). En esas pantallas ambos personajes se dibujan a la misma escala (2x).
- `water_tile` dibuja el agua con olas en 4 fases (animación lenta); `draw_water` añade espuma donde el agua toca el hielo.
- El pingüino guía (estilo Piplup: cabeza grande azul oscuro, mancha blanca, ojos grandes, pico amarillo y capa) mide 32x32. Solo se escribe la mitad izquierda (`PENGUIN_HALF`) y `penguin_frame` la refleja; tiene tres expresiones: ojos abiertos, parpadeo y feliz (`^ ^`).
- `iceberg_sprite` añade un `?` azul al iceberg para que se lea como "pregunta pendiente".
- `sprite_from_map` convierte ese mapa en un `Surface` píxel por píxel.
- `ice_tile(visited)` dibuja el hielo por código: color base, borde inferior/derecho más oscuro (efecto bisel) y un brillo diagonal; si está visitado, más oscuro y con una grieta.
- `SpriteSheet` crea todos los sprites una vez (requiere `pygame.init()` antes).

Para editar el patinador o el pingüino basta con cambiar letras en sus mapas. Si una fila del patinador no tiene 16 caracteres, salta un `assert`.

### 5.4 `pixel_font.py`: texto bitmap

Fuente arcade propia de 5x7 (mayúsculas, ancho proporcional) con tildes, Ñ, ¿¡, flechas `← ↑ ↓ →`, conectores `∧ ∨ ¬ → ↔` y `★ ✓`. `TextLayer` dibuja el texto **después** de ampliar el canvas: cada píxel de la fuente mide `size` píxeles de pantalla (2 por defecto), así el texto es más nítido que el arte. Las posiciones siguen en píxeles de arte. Opciones: `shadow`, `outline` (títulos) y `dim(factor, hide)` para oscurecer el texto detrás de un popup. `text_width` mide en píxeles de arte, `wrap` parte líneas largas y `fit` recorta con puntos suspensivos.

### 5.4b `ui.py`, `intro.py` y `audio.py`

- `ui.py`: widgets en pixel art. `keycap` dibuja una tecla con cara clara y borde inferior; `control_hint`/`hint_row` la combinan con su acción; `panel`, `button` (START) y `bubble` (globo de diálogo con colita hacia el pingüino).
- `intro.py`: `StudioIntro` arma el logo DALIDI (DAni, LIa, DIego) con bloques de hielo que vuelan a su sitio, destello, letras de GAMES una a una, los tres nombres con su sílaba en dorado y fundido a negro (unos 4 s).
- `audio.py`: sonidos chiptune sintetizados al vuelo (sin archivos): `play_intro` sincronizado con la animación y `play(nombre)` para mover, deshacer, pregunta, acierto, fallo, sin salida y victoria. Si no hay dispositivo de audio, solo avisa con un warning.

### 5.5 `menu.py`: selector de niveles

`LevelMenu` recibe los niveles, su viabilidad y el diccionario `best_scores` (compartido con `Game`, así ve los récords al instante).

- `handle_key`: flechas cambian `selected`; Enter/Espacio devuelve `"play"`; Esc devuelve `"quit"`.
- `draw`: título, lista de tarjetas (la seleccionada con borde dorado), miniatura del nivel con viabilidad, mejor puntaje e icebergs, y teclas para elegir, jugar y salir. Devuelve las filas para poder elegir con el ratón.
- `✓` indica nivel completado en la sesión. `stars_for(puntos, óptimo)` da 1 a 3 estrellas (3 = ruta óptima, 2 = al menos 80 %).

### 5.6 `app.py`: la clase `Game`

Modos: `"intro"`, `"splash"`, `"menu"`, `"play"` y `"ending"`. Flujo: intro → título (START) → Tutorial 1 → Tutorial 2 → Nivel 1 → pantalla final → menú.

El pingüino vive en la columna derecha y **habla con globos** que salen de él (`speech()` decide qué dice, `draw_guide()` lo dibuja con una animación de crecimiento). Prioridad: página de tutorial → pregunta del iceberg → resultado de la respuesta → sin salida → pista. Las páginas de tutorial (`TUTORIALS`) pueden resaltar en el tablero el patinador, los pesos o los icebergs.

La pregunta del iceberg se muestra sin redundancia: datos previos (`question.context`), fórmula en símbolos (grande), cómo se lee (`question.lines`) y la pregunta (`question.ask`). La leyenda de símbolos se explica una sola vez en el Tutorial 2.

Al ganar aparece un **popup centrado** (`draw_win_popup`) con estrellas, puntos vs. puntaje máximo y teclas SIGUIENTE/REPETIR; el resto de la pantalla se oscurece. El óptimo se calcula en un hilo en segundo plano al cargar cada nivel (`_start_solver`), así el popup no congela el juego.

Las teclas dibujadas en pantalla (`add_hints`) también se pueden pulsar con el ratón (`click_targets`).

**Estado de una partida**
- `self.path`: el camino del jugador `P = (v₀, …, vₖ)`.
- `self.score`: `W(P)`.
- `self.solution`, `self.solved`, `self.show_solution`: ruta óptima mostrada con S (sale de `self.optimal`, calculado en segundo plano).

**Reglas del documento implementadas aquí**

| Regla | Código |
|---|---|
| R1 jugada válida | `try_move`: exige `graph.has_edge(actual, destino)` y `destino not in path` |
| R2 victoria | propiedad `won`: `len(path) == |V|` |
| R3 bloqueo | propiedad `stuck`: todos los vecinos del último vértice ya están en el camino |
| R4 puntaje | `score += graph.weight(...)` en cada movimiento; `undo` lo resta |

**Teclado (`handle_key`)**
- En menú delega a `LevelMenu.handle_key`.
- En juego: flechas (`KEY_TO_DIR` traduce tecla a `(dr, dc)`), Z/Backspace deshacer, R reiniciar, S solución, N/P cambiar nivel, Esc volver al menú. Con el popup de victoria: Enter siguiente nivel (o pantalla final), R repetir.

**Dibujo (`draw` / `draw_game`)**, en este orden (lo de abajo tapa lo de arriba):
1. `draw_board`: hielo, hielo visitado, rocas, marca verde del inicio.
2. `draw_trail`: línea roja del recorrido del jugador.
3. `draw_solution`: línea dorada del óptimo (si está activa).
4. `draw_weights`: insignias doradas con el peso en aristas con `w > 1`, en el borde entre las dos celdas.
5. `draw_focus` (resaltado parpadeante) y `draw_skater` (se desliza entre casillas).
6. `draw_hud` (nivel, viabilidad, puntos, celdas, óptimo) y `draw_footer` (teclas).
7. `draw_guide` (pingüino y globo) o `draw_win_popup`, y por encima las partículas (hielo roto, confeti).

Al final, escala `canvas` a la ventana, dibuja el texto y `display.flip()`.

## 6. Tests (`tests/`)

- `conftest.py`: agrega la raíz del proyecto al `sys.path` para importar `frozen_paths` sin instalarlo.
- `test_level.py`: grilla a grafo, pesos simétricos, error si el peso cae en una arista inexistente.
- `test_analysis.py`: bipartición de una grilla, rechazo por paridad, rechazo por desconexión.
- `test_solver.py`: elige la ruta más pesada, devuelve `None` si no hay solución, y valida caminos para los niveles incluidos.
- `test_game_flow.py`: intro que se puede saltar, START que abre el Tutorial 1, tutoriales, apertura de icebergs, popup de victoria, felicitación final y que todas las pantallas se dibujen sin errores.

Ejecutar: `pytest -q`.

## 7. Documento Word

`docs/build_document.py` genera `docs/Frozen_Paths_Documento.docx` con `python-docx`. Conviene editar el texto en el script (no en Word) para que quede versionado; luego regenerar con `python docs/build_document.py`. Si se pasa a la plantilla del curso, a partir de ahí se puede editar en Word directamente.

## 8. Recetas rápidas

**Agregar un nivel**
1. Crear `levels/level_06.json` (el número define el orden). Con `"tutorial": true` el nivel se rotula «Tutorial N»; sin esa clave, «Nivel N»; cada tipo se cuenta aparte.
2. Correr `pytest -q`: si el nivel no tiene solución, falla `test_bundled_levels_are_solvable`.
3. Si a propósito se quiere un nivel imposible, habrá que excluirlo de ese test.

**Cambiar colores o tamaño**: `config.py` (`PALETTE`, `SCALE`).

**Animar el solver** (TODO): pasar un `on_step` a `solve` que guarde los caminos en una lista y reproducirlos frame a frame en `draw_game`.

**Movimientos especiales** (TODO): son aristas adicionales en `parse_level` (por ejemplo entre celdas a distancia 2 sobre una roca) con su propio peso. El solver y las reglas no cambian, porque solo dependen del grafo. Ojo: un salto de distancia 2 conecta celdas del **mismo color**, así que el grafo podría dejar de ser bipartito y la Proposición 2 dejaría de aplicar (el código ya lo contempla).

## 9. Preguntas que podría hacer el profesor

- *¿Dónde está la definición de arista en el código?* `level.py`, bucle con `DIRECTIONS` en `parse_level`.
- *¿Cómo verifican una jugada?* `Game.try_move` consulta `graph.has_edge` y que el destino no esté en `path`.
- *¿Por qué la poda no pierde el óptimo?* Porque toda extensión agrega exactamente `remaining` aristas y cada una pesa a lo sumo `w_max`; si ni así supera al mejor, nada de esa rama lo hará.
- *¿Por qué termina el backtracking?* Cada llamada agrega un vértice no visitado; la profundidad está acotada por `|V|` y cada nodo tiene a lo sumo 4 hijos.
- *¿"Viable" garantiza solución?* No, es condición necesaria. La garantía la da el solver.
- *¿Qué pasa si el grafo no es bipartito?* `bipartition` devuelve `None` y la verificación de paridad no se aplica.

## Nota: ¿hay una sola solución?

No. El juego nunca afirma que la solución sea única: S muestra **una** ruta de puntaje máximo y el popup compara solo el puntaje. Contando con el mismo backtracking (sin podar los empates), los niveles tienen muchas rutas óptimas: Tutorial 1 tiene 125, Tutorial 2 tiene 5223, Nivel 1 tiene 13846, Nivel 2 tiene 15 y Nivel 3 tiene 12 (estos dos son más exigentes). Por eso cualquier ruta del jugador que iguale el máximo recibe 3 estrellas.
