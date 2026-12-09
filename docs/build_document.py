"""Builds docs/Frozen_Paths_Documento.docx (python docs/build_document.py)."""

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

OUTPUT = Path(__file__).parent / "Frozen_Paths_Documento.docx"
SCREENSHOT = Path(__file__).parent / "screenshot.png"


def add_paragraph(doc, text, bold_prefix=None, italic=False):
    p = doc.add_paragraph()
    if bold_prefix:
        p.add_run(bold_prefix).bold = True
    run = p.add_run(text)
    run.italic = italic
    return p


def add_formula(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.font.name = "Cambria Math"
    run.italic = True
    return p


def add_bullets(doc, items):
    for item in items:
        doc.add_paragraph(item, style="List Bullet")


def add_table(doc, header, rows):
    table = doc.add_table(rows=1, cols=len(header))
    table.style = "Light Grid Accent 1"
    for i, title in enumerate(header):
        table.rows[0].cells[i].text = title
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = value


def build():
    doc = Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)

    # ---------- Portada ----------
    title = doc.add_heading("Frozen Paths: el desafío del patinador", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_paragraph(doc, "Matemáticas Discretas I (2025963) · Ingeniería de Sistemas")
    add_paragraph(doc, "Integrantes: Dani, Lia y Diego (DALIDI GAMES). [Completar nombres completos.]")
    add_paragraph(doc, "Versión: semana 16. Documento en construcción.", italic=True)

    # ---------- 1 ----------
    doc.add_heading("1. Descripción del juego", level=1)
    add_paragraph(doc, (
        "Frozen Paths es un juego de recorrido de pistas inspirado en los acertijos de hielo "
        "de algunos videojuegos de Pokémon. El jugador controla un patinador que parte de una "
        "celda fija y debe visitar todas las celdas transitables exactamente una vez, moviéndose "
        "solo entre celdas adyacentes. Las rocas y el agua bloquean celdas (el agua da a cada "
        "pista una forma propia: islas, puentes, escaleras) y algunas conexiones tienen un peso "
        "mayor (puntos extra). Algunas celdas están tapadas por icebergs: para entrar hay que "
        "responder una pregunta de lógica proposicional. El objetivo es completar la pista "
        "maximizando la puntuación. El juego calcula el puntaje máximo posible para compararlo "
        "con el del jugador y puede mostrar una ruta que lo alcanza."
    ))
    add_paragraph(doc, (
        "Flujo: intro del estudio, pantalla de título con un botón START, dos tutoriales guiados "
        "por un pingüino que explica cada regla con globos de diálogo, y tres niveles. Al completar "
        "un nivel se otorgan de 1 a 3 estrellas según el puntaje frente al máximo."
    ))
    if SCREENSHOT.exists():
        doc.add_picture(str(SCREENSHOT), width=Cm(11))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        caption = add_paragraph(doc, "Figura 1. Nivel 2 (El puente de hielo): agua, rocas, icebergs y pesos.",
                                italic=True)
        caption.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # ---------- 2 ----------
    doc.add_heading("2. Bloque del curso: teoría de grafos", level=1)
    add_paragraph(doc, (
        "El eje es teoría de grafos: el tablero se modela como un grafo ponderado no dirigido, "
        "las jugadas como caminos simples y la victoria como un camino hamiltoniano. "
        "Se usan además bipartición (condición necesaria de existencia), inducción "
        "(terminación y correctitud del algoritmo) y lógica proposicional (preguntas de los "
        "icebergs, resueltas con tablas de verdad)."
    ))

    # ---------- 3 ----------
    doc.add_heading("3. Definiciones formales", level=1)
    add_paragraph(doc, "Sea un tablero de R filas y C columnas, y sea ", "Definición 1 (Tablero). ")
    add_formula(doc, "T = {0,…,R−1} × {0,…,C−1},   B ⊆ T (celdas bloqueadas: rocas o agua)")

    add_paragraph(doc, "El grafo de la pista es G = (V, E, w) con:", "Definición 2 (Grafo de la pista). ")
    add_formula(doc, "V = T \\ B")
    add_formula(doc, "E = { {u, v} ⊆ V : |u₁ − v₁| + |u₂ − v₂| = 1 }")
    add_formula(doc, "w : E → ℤ⁺,  w(e) = 1 salvo los pesos definidos por el nivel")
    add_paragraph(doc, "Además se fija una celda inicial s ∈ V.")

    add_paragraph(doc, (
        "Un camino desde s es una sucesión P = (v₀, v₁, …, vₖ) con v₀ = s, "
        "{vᵢ, vᵢ₊₁} ∈ E para todo i < k, y vᵢ ≠ vⱼ si i ≠ j."
    ), "Definición 3 (Camino). ")

    add_paragraph(doc, "P es hamiltoniano si k = |V| − 1, es decir, si visita todos los vértices.",
                  "Definición 4 (Camino hamiltoniano). ")

    add_paragraph(doc, "", "Definición 5 (Peso de un camino). ")
    add_formula(doc, "W(P) = Σᵢ₌₀ᵏ⁻¹ w({vᵢ, vᵢ₊₁})")

    add_paragraph(doc, "Sea H(G, s) el conjunto de caminos hamiltonianos desde s. Se busca",
                  "Problema. ")
    add_formula(doc, "W* = max { W(P) : P ∈ H(G, s) },   P* ∈ argmax { W(P) : P ∈ H(G, s) }")
    add_paragraph(doc, (
        "El máximo W* es único, pero P* en general no: puede haber varios caminos que lo "
        "alcanzan. Contando con el mismo backtracking sin podar los empates, los niveles del juego "
        "tienen 125, 5223, 13846, 15 y 12 caminos óptimos. Por eso el juego premia cualquier "
        "camino con W(P) = W* y la ayuda muestra solo uno de ellos."
    ), "Observación. ")

    add_paragraph(doc, (
        "Sea I ⊆ V el conjunto de celdas con iceberg. Cada iceberg es una componente conexa K "
        "del subgrafo inducido G[I]. Los icebergs no modifican G: solo condicionan el movimiento."
    ), "Definición 6 (Icebergs). ")
    add_paragraph(doc, (
        "Las preguntas usan fórmulas φ, ψ sobre variables p, q con ¬, ∧, ∨, → y ↔. Una asignación "
        "es σ : {p, q} → {V, F}. Tipos: (a) valor: ¿σ(φ) = V?; (b) equivalencia: ¿φ ≡ ψ, es decir, "
        "σ(φ) = σ(ψ) para las 2ⁿ asignaciones?; (c) tautología: ¿σ(φ) = V para toda σ? Ninguna "
        "respuesta está escrita a mano: el programa la calcula evaluando la tabla de verdad."
    ), "Definición 7 (Preguntas lógicas). ")

    # ---------- 4 ----------
    doc.add_heading("4. Reglas del juego como propiedades", level=1)
    add_paragraph(doc, "El estado del juego es un camino P = (v₀, …, vₖ). Sea N(v) la vecindad de v.")
    add_bullets(doc, [
        "R1 (jugada válida): desde P se puede avanzar a u si y solo si {vₖ, u} ∈ E y u ∉ {v₀, …, vₖ}. "
        "El nuevo estado (v₀, …, vₖ, u) es de nuevo un camino.",
        "R2 (victoria): el jugador gana si y solo si P ∈ H(G, s).",
        "R3 (bloqueo): el jugador queda sin salida si N(vₖ) ⊆ {v₀, …, vₖ} y k < |V| − 1.",
        "R4 (puntaje): la puntuación del estado es W(P). El puntaje máximo es W* (Problema).",
        "R5 (iceberg): si u ∈ K para un iceberg K no roto, avanzar a u exige responder bien una "
        "pregunta; si acierta, se rompen todas las celdas de K y se aplica R1; si falla, P no cambia.",
    ])
    add_paragraph(doc, (
        "Como R5 no cambia V ni E, las Proposiciones 1 a 3 valen igual con icebergs: el solver "
        "trabaja sobre G suponiendo que cada pregunta se responde bien."
    ), italic=True)

    # ---------- 5 ----------
    doc.add_heading("5. Demostraciones", level=1)

    add_paragraph(doc, "G es bipartito.", "Proposición 1. ")
    add_paragraph(doc, (
        "Defina χ : V → {0, 1} por χ(r, c) = (r + c) mod 2. Si {u, v} ∈ E, entonces "
        "|u₁ − v₁| + |u₂ − v₂| = 1, luego exactamente una coordenada cambia en una unidad y "
        "la suma r + c cambia de paridad: χ(u) ≠ χ(v). Así A = χ⁻¹(0) y B = χ⁻¹(1) son "
        "una partición de V sin aristas internas. ∎"
    ), "Demostración. ")

    add_paragraph(doc, (
        "Sea n = |V| y s ∈ A (la parte que contiene a s). Si existe un camino hamiltoniano "
        "desde s, entonces |A| = |B| o |A| = |B| + 1."
    ), "Proposición 2 (condición necesaria). ")
    add_paragraph(doc, (
        "Sea P = (v₀, …, vₙ₋₁) hamiltoniano. Se prueba por inducción sobre i que vᵢ ∈ A si y "
        "solo si i es par. Base: v₀ = s ∈ A. Paso: si la afirmación vale para i, como "
        "{vᵢ, vᵢ₊₁} ∈ E, por la Proposición 1 vᵢ₊₁ está en la otra parte, y la paridad de i + 1 "
        "también cambia. Como P recorre todos los vértices exactamente una vez, |A| es el número "
        "de índices pares en {0, …, n − 1}, que es ⌈n/2⌉, y |B| = ⌊n/2⌋. Luego "
        "|A| − |B| ∈ {0, 1}. ∎"
    ), "Demostración. ")
    add_paragraph(doc, (
        "Consecuencia en el juego: antes de jugar se verifica esta condición. Por ejemplo, en un "
        "tablero 3×3 sin rocas, |A| = 5 y |B| = 4, así que empezar en una celda de B "
        "es imposible, sin necesidad de buscar."
    ), italic=True)

    add_paragraph(doc, (
        "El algoritmo de backtracking termina y devuelve un camino de H(G, s) de peso "
        "máximo, o informa que H(G, s) = ∅."
    ), "Proposición 3 (terminación y correctitud). ")
    add_paragraph(doc, (
        "Terminación: cada llamada recursiva extiende el prefijo P en un vértice no visitado, "
        "así que la profundidad es a lo sumo n y cada nodo tiene a lo sumo 4 hijos; el árbol de "
        "búsqueda es finito. Correctitud (sin poda): sea m = n − |P|. Por inducción sobre m, "
        "la llamada con prefijo P examina todos los caminos hamiltonianos que extienden P. "
        "Si m = 0, P ya es hamiltoniano y se compara con el mejor. Si m > 0, todo camino "
        "hamiltoniano que extiende P tiene como siguiente vértice algún u ∈ N(vₖ) no visitado, "
        "y el algoritmo llama recursivamente con P·u para cada uno; por hipótesis de inducción "
        "esas llamadas cubren todas las extensiones. Poda por cota: sea Sₘ la suma de las m "
        "aristas más pesadas de E. Toda extensión agrega exactamente m aristas distintas, así que "
        "su peso es a lo sumo W(P) + Sₘ; si W(P) + Sₘ ≤ W_mejor, ninguna extensión supera al mejor "
        "encontrado y descartarla no pierde W*. Poda por estructura: si algún vértice no visitado "
        "no es alcanzable desde vₖ sin pasar por visitados, o si hay dos o más vértices no visitados "
        "con a lo sumo un vecino disponible (cada uno solo podría ser el final del camino), ninguna "
        "extensión es hamiltoniana. ∎"
    ), "Demostración. ")

    # ---------- 6 ----------
    doc.add_heading("6. Correspondencia modelo y código", level=1)
    add_table(doc, ["Objeto o regla", "Implementación"], [
        ["G = (V, E, w), s", "frozen_paths/level.py: parse_level"],
        ["Representación de G", "frozen_paths/graph.py: WeightedGraph"],
        ["Prop. 1 y 2 (bipartición, paridad)", "frozen_paths/analysis.py"],
        ["P* (Prop. 3)", "frozen_paths/solver.py: solve"],
        ["R1 jugada válida", "frozen_paths/game/app.py: Game.try_move"],
        ["R2 victoria / R3 bloqueo", "Game.won / Game.stuck"],
        ["R4 puntaje", "Game.score y Solution.score"],
        ["Def. 6 y R5 (icebergs)", "level.py: _group_icebergs; app.py: Game.answer_iceberg"],
        ["Def. 7 (preguntas lógicas)", "frozen_paths/logic.py: evaluate, equivalent, is_tautology"],
    ])

    # ---------- 7 ----------
    doc.add_heading("7. Limitaciones y trabajo futuro", level=1)
    add_bullets(doc, [
        "El problema del camino hamiltoniano es NP-completo, incluso en grafos de rejilla "
        "(Itai et al., 1982); el backtracking es exponencial y se limita a tableros pequeños.",
        "La Proposición 2 es necesaria pero no suficiente (por ejemplo, hay pistas que la "
        "cumplen y aun así no tienen camino hamiltoniano por un cuello de botella).",
        "Pendiente: visualización paso a paso del backtracking y versión web (pygbag).",
        "Pendiente: movimientos especiales (saltos, piruetas) como aristas adicionales con pesos propios.",
    ])

    # ---------- 8 ----------
    doc.add_heading("8. Uso de herramientas", level=1)
    add_paragraph(doc, (
        "Se usó GitHub Copilot como apoyo para generar la estructura inicial del código, la "
        "interfaz gráfica (sprites, fuente, sonidos generados por código) y un borrador de este "
        "documento. El modelo y las demostraciones fueron revisados por el grupo. "
        "[Completar con el detalle final.]"
    ))

    # ---------- 9 ----------
    doc.add_heading("Referencias", level=1)
    add_bullets(doc, [
        "Itai, A., Papadimitriou, C. H., & Szwarcfiter, J. L. (1982). Hamilton paths in grid "
        "graphs. SIAM Journal on Computing, 11(4), 676-686.",
        "Johnsonbaugh, R. (2017). Discrete Mathematics (8th ed.). Pearson Education.",
        "Lehman, E. (2017). Mathematics for computer science. Samurai Media Limited.",
        "Levin, O. (2021). Discrete Mathematics: an Open Introduction (3rd ed.). "
        "University of Northern Colorado.",
        "Scheinerman, E. A. (2012). Mathematics: a discrete introduction. Cengage Learning.",
    ])

    doc.save(OUTPUT)
    print(f"Saved {OUTPUT}")


if __name__ == "__main__":
    build()
