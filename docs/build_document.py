"""Builds docs/Frozen_Paths_Documento.docx (python docs/build_document.py)."""

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

OUTPUT = Path(__file__).parent / "Frozen_Paths_Documento.docx"


def add_paragraph(doc, text, bold_prefix=None, italic=False):
    p = doc.add_paragraph()
    if bold_prefix:
        p.add_run(bold_prefix).bold = True
    run = p.add_run(text)
    run.italic = italic
    return p


def add_bullets(doc, items):
    for item in items:
        doc.add_paragraph(item, style="List Bullet")


def build():
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(1.6)
    section.bottom_margin = Cm(1.6)
    section.left_margin = Cm(1.8)
    section.right_margin = Cm(1.8)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(9.5)
    normal.paragraph_format.space_after = Pt(2)
    normal.paragraph_format.line_spacing = 1.0
    for style_name in ("Heading 1", "Heading 2"):
        style = doc.styles[style_name]
        style.font.name = "Calibri"
        style.font.size = Pt(11 if style_name == "Heading 1" else 10)
        style.paragraph_format.space_before = Pt(5)
        style.paragraph_format.space_after = Pt(2)
        style.paragraph_format.keep_with_next = True

    title = doc.add_heading("Frozen Paths: el desafío del patinador", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.runs[0].font.size = Pt(16)
    add_paragraph(doc, "Matemáticas Discretas I (2025963) · Ingeniería de Sistemas", italic=True)
    add_paragraph(doc, "Integrante: Diego Ramirez Fonseca · DALIDI GAMES")

    doc.add_heading("1. Descripción", level=1)
    add_paragraph(doc, (
        "Frozen Paths es un juego de recorrido en el que se controla un patinador que debe visitar "
        "cada casilla transitable exactamente una vez y maximizar su puntaje. Rocas y agua bloquean "
        "casillas; algunas aristas otorgan puntos adicionales. Para cruzar icebergs se responden "
        "preguntas de lógica proposicional, evaluadas mediante tablas de verdad. El juego incluye "
        "una introducción opcional, dos tutoriales guiados, tres niveles, animación y sonido, selector de "
        "niveles, puntaje y una ayuda que muestra una ruta óptima. El jugador recibe hasta tres "
        "estrellas según su puntaje frente al máximo."
    ))

    doc.add_heading("2. Modelo y definiciones formales", level=1)
    add_paragraph(doc, (
        "Para un tablero de R filas y C columnas, sea T = {0,…,R−1} × {0,…,C−1} y sea "
        "B ⊆ T el conjunto de casillas bloqueadas (rocas o agua). La pista se modela por "
        "G = (V, E, w), donde V = T \\ B, E contiene los pares {u,v} de vértices cuya distancia "
        "Manhattan es 1, y w : E → ℤ⁺ asigna el puntaje a cada movimiento. Se fija un inicio s ∈ V."
    ))
    add_paragraph(doc, (
        "Un camino desde s es P = (v₀,…,vₖ), con v₀ = s, {vᵢ,vᵢ₊₁} ∈ E y vértices distintos "
        "(Johnsonbaugh, 2017). "
        "Es hamiltoniano si k = |V|−1. Su peso es W(P) = Σᵢ₌₀ᵏ⁻¹ w({vᵢ,vᵢ₊₁}). "
        "El objetivo es hallar W* = max{W(P) : P es hamiltoniano desde s}; puede haber varias "
        "rutas que alcancen W*, aunque el solver conserva una."
    ))
    add_paragraph(doc, (
        "Cada grupo conexo de celdas de iceberg es una componente del subgrafo inducido por esas "
        "celdas. Los icebergs no cambian G: una respuesta correcta permite entrar y rompe el grupo. "
        "Las preguntas incluyen evaluación, equivalencia y tautología para fórmulas proposicionales."
    ))

    doc.add_heading("3. Reglas como propiedades", level=1)
    add_bullets(doc, [
        "R1 (movimiento): desde P se avanza a u si y solo si {vₖ,u} ∈ E y u no aparece en P.",
        "R2 (victoria): se gana si y solo si P es un camino hamiltoniano desde s.",
        "R3 (bloqueo): hay bloqueo si todos los vecinos del último vértice ya se visitaron y P no es hamiltoniano.",
        "R4 (puntaje): el puntaje del estado es W(P); el óptimo del nivel es W*.",
        "R5 (iceberg): entrar a un grupo intacto exige responder correctamente; si se falla, el camino no cambia."
    ])

    doc.add_heading("4. Propiedades y demostraciones", level=1)
    add_paragraph(doc, (
        "Proposición 1. G es bipartito. Demostración. Coloree cada celda (r,c) con "
        "χ(r,c) = (r+c) mod 2. Toda arista une celdas a distancia Manhattan 1, por lo que cambia "
        "exactamente una coordenada en una unidad y cambia el color. No hay aristas entre celdas "
        "del mismo color; así, las dos clases forman una bipartición de G."
    ))
    add_paragraph(doc, (
        "Proposición 2. Si existe un camino hamiltoniano que inicia en la clase A de la bipartición, "
        "entonces |A|−|B| ∈ {0,1}. Demostración. En un camino, los vértices alternan clases. "
        "Como el primero está en A, las posiciones pares pertenecen a A y las impares a B. Al "
        "recorrer todos los vértices, A tiene ⌈|V|/2⌉ elementos y B tiene ⌊|V|/2⌋; su diferencia "
        "es 0 o 1. Esta es una condición necesaria, no suficiente."
    ))
    add_paragraph(doc, (
        "Proposición 3. El solver termina y devuelve un camino de peso máximo, o informa que no "
        "existe. Demostración. Cada llamada agrega un vértice no visitado, así que la profundidad "
        "es finita. Sin podas, el backtracking examina todas las extensiones posibles. La poda "
        "estructural descarta una rama si las celdas restantes no son alcanzables desde la "
        "posición actual, o si más de una tiene a lo sumo un vecino disponible: con uno solo podría "
        "ser el extremo final y con ninguno no podría visitarse. Para la poda por peso, "
        "si quedan m movimientos, la suma de las m aristas más pesadas del grafo es una cota "
        "superior de cualquier extensión, pues sus aristas son distintas. Si esa cota no supera "
        "el mejor puntaje hallado, la rama no puede contener una solución mejor. Por tanto, las "
        "podas no eliminan ninguna ruta estrictamente mejor que la conservada."
    ))

    doc.add_heading("5. Implementación, alcance y limitaciones", level=1)
    add_paragraph(doc, (
        "El código traduce niveles JSON a grafos (frozen_paths/level.py y graph.py), comprueba "
        "conectividad y paridad (analysis.py), busca el óptimo (solver.py) y aplica las reglas "
        "en la interfaz (game/app.py). El solver usa poda por conectividad, extremos y una cota "
        "con las aristas de mayor peso; en escritorio calcula en segundo plano y en navegador "
        "cede el control entre lotes para mantener la interfaz activa. En ambos modos muestra una "
        "ruta óptima con S cuando está lista. Si el build web no dispone "
        "de pygame.mixer, el audio se omite. El callback on_step existe, pero aún no produce una "
        "animación de búsqueda."
    ))
    add_paragraph(doc, (
        "El problema del camino hamiltoniano es NP-completo, de modo que el tiempo de búsqueda "
        "puede crecer exponencialmente (Itai et al., 1982). El código incluye un ciclo asíncrono "
        "para navegador y calcula allí el solver en lotes asíncronos; el modo de escritorio conserva "
        "su ciclo y cálculo en segundo plano. La versión web se desplegó en GitHub Pages y se verificó en "
        "https://daramirezf88.github.io/Frozen-paths-unal/."
    ))

    doc.add_heading("Uso de herramientas", level=1)
    add_paragraph(doc, (
        "GitHub Copilot se utilizó como apoyo para el código, la interfaz y un borrador del documento; "
        "el grupo debe confirmar y completar esta declaración según el uso real y las reglas del curso."
    ))

    doc.add_heading("Referencias", level=1)
    add_bullets(doc, [
        "Itai, A., Papadimitriou, C. H., & Szwarcfiter, J. L. (1982). Hamilton paths in grid graphs. "
        "SIAM Journal on Computing, 11(4), 676–686.",
        "Johnsonbaugh, R. (2017). Discrete Mathematics (8th ed.). Pearson."
    ])

    doc.save(OUTPUT)
    print(f"Saved {OUTPUT}")


if __name__ == "__main__":
    build()
