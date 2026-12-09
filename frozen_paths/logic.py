"""Preguntas de logica proposicional generadas y resueltas por programa.

Ninguna pregunta tiene una respuesta guardada: cada vez se arma una formula al
azar (o una pareja de formulas) y la respuesta sale de EVALUARLA con tablas de
verdad. Los modelos de pregunta vienen del Apendice A (Logica) del libro:

* "valor"        Fig. A.1, Ej. A.2, Obs. A.6 (Ley del Antecedente Falso), Ej. A.7:
                 dado el valor de las afirmaciones, es verdadera la compuesta?
* "equivalencia" Ej. A.4, A.5 y Ejercicios 1, 2, 3(k): son equivalentes p y q?
* "tautologia"   Ejercicio 3: es la afirmacion verdadera para cualquier valor?

El texto va en mayuscula y en espanol; el juego lo dibuja con una fuente bitmap
(game/pixel_font.py) que incluye signos de interrogacion y conectores logicos.
"""

from __future__ import annotations

import itertools
import random
from dataclasses import dataclass, field

# ---------------------------------------------------------------- formulas


@dataclass(frozen=True)
class Var:
    name: str
    text: str | None = None  # afirmacion concreta ("7 ES PAR"); None = letra pura


@dataclass(frozen=True)
class Not:
    arg: "Formula"


@dataclass(frozen=True)
class And:
    left: "Formula"
    right: "Formula"


@dataclass(frozen=True)
class Or:
    left: "Formula"
    right: "Formula"


@dataclass(frozen=True)
class Implies:
    left: "Formula"
    right: "Formula"


@dataclass(frozen=True)
class Iff:
    left: "Formula"
    right: "Formula"


Formula = Var | Not | And | Or | Implies | Iff
BINARY = (And, Or, Implies, Iff)
Env = dict[str, bool]


def evaluate(f: Formula, env: Env) -> bool:
    """Valor de verdad de `f` segun la tabla de la Figura A.1."""
    if isinstance(f, Var):
        return env[f.name]
    if isinstance(f, Not):
        return not evaluate(f.arg, env)
    left, right = evaluate(f.left, env), evaluate(f.right, env)
    if isinstance(f, And):
        return left and right
    if isinstance(f, Or):
        return left or right
    if isinstance(f, Implies):
        return not (left and not right)  # falsa solo con 1 -> 0
    if isinstance(f, Iff):
        return left == right
    raise TypeError(f"formula desconocida: {f!r}")


def variables(f: Formula) -> list[str]:
    """Nombres de variables, en orden de aparicion y sin repetir."""
    if isinstance(f, Var):
        return [f.name]
    children = [f.arg] if isinstance(f, Not) else [f.left, f.right]
    seen: list[str] = []
    for child in children:
        for name in variables(child):
            if name not in seen:
                seen.append(name)
    return seen


def assignments(names: list[str]) -> list[Env]:
    """Las 2^n filas de una tabla de verdad (0 0, 0 1, 1 0, 1 1, ...)."""
    return [dict(zip(names, values)) for values in itertools.product((False, True), repeat=len(names))]


def counterexample(f: Formula) -> Env | None:
    """Primera fila donde `f` es falsa, o None si `f` es una tautologia."""
    for env in assignments(sorted(variables(f))):
        if not evaluate(f, env):
            return env
    return None


def is_tautology(f: Formula) -> bool:
    return counterexample(f) is None


def first_difference(f: Formula, g: Formula) -> Env | None:
    """Primera fila donde `f` y `g` difieren, o None si son equivalentes."""
    names = sorted(set(variables(f)) | set(variables(g)))
    for env in assignments(names):
        if evaluate(f, env) != evaluate(g, env):
            return env
    return None


def equivalent(f: Formula, g: Formula) -> bool:
    return first_difference(f, g) is None


# --------------------------------------------------------------- renderizado

WORDS = {And: "Y", Or: "O", Iff: "SI Y SOLO SI", Implies: "ENTONCES"}
SYMBOLS = {And: "∧", Or: "∨", Implies: "→", Iff: "↔"}


def to_text(f: Formula) -> str:
    """Formula en espanol. Los parentesis evitan toda ambiguedad."""
    if isinstance(f, Var):
        return f.text or f.name
    if isinstance(f, Not):
        if isinstance(f.arg, Var):
            return f"NO ES CIERTO QUE {f.arg.text}" if f.arg.text else f"NO {f.arg.name}"
        return f"NO ES EL CASO QUE ({to_text(f.arg)})"
    left, right = _operand(f.left), _operand(f.right)
    if isinstance(f, Implies):
        return f"SI {left} ENTONCES {right}"
    return f"{left} {WORDS[type(f)]} {right}"


def letters_only(f: Formula) -> Formula:
    """Same formula with every concrete statement replaced by its letter."""
    if isinstance(f, Var):
        return Var(f.name)
    if isinstance(f, Not):
        return Not(letters_only(f.arg))
    return type(f)(letters_only(f.left), letters_only(f.right))


def _operand(f: Formula) -> str:
    return to_text(f) if isinstance(f, Var) else f"({to_text(f)})"


def to_symbols(f: Formula) -> str:
    """Notacion del libro (¬ ∧ ∨ → ↔). Solo para documentacion y tests."""
    if isinstance(f, Var):
        return f.name
    if isinstance(f, Not):
        return "¬" + (to_symbols(f.arg) if isinstance(f.arg, (Var, Not)) else f"({to_symbols(f.arg)})")
    wrap = lambda x: to_symbols(x) if isinstance(x, (Var, Not)) else f"({to_symbols(x)})"
    return f"{wrap(f.left)} {SYMBOLS[type(f)]} {wrap(f.right)}"


def _vf(value: bool) -> str:
    return "V" if value else "F"


def _row(env: Env) -> str:
    return " ".join(f"{name}={_vf(value)}" for name, value in env.items())


def explain_evaluation(f: Formula, env: Env) -> str:
    """Un paso de evaluacion con simbolos: valores de los hijos del conectivo principal."""
    result = _vf(evaluate(f, env))
    if isinstance(f, Not):
        return f"¬{_vf(evaluate(f.arg, env))} = {result}"
    left, right = _vf(evaluate(f.left, env)), _vf(evaluate(f.right, env))
    return f"{left} {SYMBOLS[type(f)]} {right} = {result}"


# ------------------------------------------------------------------- hechos


@dataclass(frozen=True)
class Fact:
    """Afirmacion numerica concreta cuyo valor lo calcula Python."""

    text: str
    value: bool


def random_fact(rng: random.Random) -> Fact:
    kind = rng.choice(("par", "impar", "mayor", "menor"))
    n = rng.randint(1, 9)
    if kind == "par":
        return Fact(f"{n} ES PAR", n % 2 == 0)
    if kind == "impar":
        return Fact(f"{n} ES IMPAR", n % 2 == 1)
    m = rng.choice([k for k in range(1, 10) if k != n])
    if kind == "mayor":
        return Fact(f"{n} ES MAYOR QUE {m}", n > m)
    return Fact(f"{n} ES MENOR QUE {m}", n < m)


# --------------------------------------------------------- formulas al azar


def random_formula(rng: random.Random, atoms: list[Var]) -> Formula:
    """Formula pequena (1 o 2 conectivos binarios) para resolver de cabeza."""
    a, b = rng.sample(atoms, 2)

    def literal(v: Var) -> Formula:
        return Not(v) if rng.random() < 0.3 else v

    def connect(left: Formula, right: Formula) -> Formula:
        return rng.choice((And, Or, Implies, Implies, Iff))(left, right)

    shape = rng.choice(("simple", "simple", "anidada", "negada"))
    if shape == "simple":
        return connect(literal(a), literal(b))
    if shape == "anidada":
        inner = connect(literal(a), literal(b))
        extra = literal(rng.choice(atoms))
        return connect(inner, extra) if rng.random() < 0.5 else connect(extra, inner)
    return Not(connect(a, b))


# Modelos de equivalencia: cada uno devuelve (p, q). NO se guarda si son
# equivalentes o no: eso lo decide la tabla de verdad en tiempo de ejecucion.
EQUIVALENCE_MODELS = (
    lambda x, y: (Implies(x, y), Or(Not(x), y)),  # Ej. A.5
    lambda x, y: (Not(And(x, y)), Or(Not(x), Not(y))),  # Ejercicio 1 (De Morgan)
    lambda x, y: (Not(Or(x, y)), And(Not(x), Not(y))),  # De Morgan
    lambda x, y: (Not(And(x, y)), And(Not(x), Not(y))),  # De Morgan mal aplicado
    lambda x, y: (Not(Or(x, y)), Or(Not(x), Not(y))),  # De Morgan mal aplicado
    lambda x, y: (Not(Not(x)), x),  # Ej. A.4
    lambda x, y: (Implies(x, y), Implies(Not(y), Not(x))),  # contrapositiva (M4.2)
    lambda x, y: (Implies(x, y), Implies(y, x)),  # reciproca
    lambda x, y: (Implies(x, y), Implies(Not(x), Not(y))),  # inversa
    lambda x, y: (And(x, Implies(x, y)), y),  # Ejercicio 2
    lambda x, y: (And(x, Implies(x, y)), And(x, y)),  # Modus ponens (A.10)
    lambda x, y: (Iff(x, y), And(Implies(x, y), Implies(y, x))),  # doble implicacion (M5.1)
    lambda x, y: (And(x, y), And(y, x)),
    lambda x, y: (Or(x, y), Or(y, x)),
    lambda x, y: (Implies(x, y), Not(And(x, Not(y)))),  # "considerame falsa solo si p y no q"
    lambda x, y: (Or(x, y), Implies(Not(x), y)),
)

# Tautologias de dos variables tomadas del Ejercicio 3 (a, c, d, f, g, i, k, l, m, n).
TAUTOLOGY_MODELS = (
    lambda p, q: Implies(p, Implies(q, p)),
    lambda p, q: Implies(And(p, q), p),
    lambda p, q: Implies(And(p, q), q),
    lambda p, q: Implies(p, Or(p, q)),
    lambda p, q: Implies(q, Or(p, q)),
    lambda p, q: Implies(p, Implies(Not(p), q)),
    lambda p, q: Implies(Implies(p, q), Implies(Not(q), Not(p))),
    lambda p, q: Or(p, Not(p)),
    lambda p, q: Implies(Iff(p, q), Implies(p, q)),
    lambda p, q: Implies(Iff(p, q), Implies(q, p)),
)


# ---------------------------------------------------------------- preguntas


@dataclass
class Question:
    kind: str
    title: str
    lines: list[str]  # how each formula reads in words (same order as `symbols`)
    symbols: list[str]  # formulas in the book's notation
    ask: str  # lo que se pregunta (se responde V o F)
    answer: bool  # calculada por el programa, nunca escrita a mano
    explanation: str  # pista corta para mostrar tras responder
    context: list[str] = field(default_factory=list)  # datos previos: valores o significado de P y Q


KINDS = ("valor", "equivalencia", "tautologia")


class QuestionGenerator:
    def __init__(self, seed: int | None = None) -> None:
        self.rng = random.Random(seed)

    def next(self, kind: str | None = None) -> Question:
        kind = kind or self.rng.choice(KINDS)
        return getattr(self, f"_{kind}")()

    def _letters(self) -> tuple[str, str]:
        return self.rng.choice((("P", "Q"), ("A", "B")))

    def _valor(self) -> Question:
        rng = self.rng
        if rng.random() < 0.5:  # afirmaciones concretas: Python decide su valor
            first = random_fact(rng)
            second = random_fact(rng)
            while second.text == first.text:
                second = random_fact(rng)
            atoms = [Var("P", first.text), Var("Q", second.text)]
            env = {"P": first.value, "Q": second.value}
            context = [f"P: {first.text}", f"Q: {second.text}"]
        else:  # letras con valores asignados al azar
            n1, n2 = self._letters()
            env = {n1: rng.random() < 0.5, n2: rng.random() < 0.5}
            atoms = [Var(n1), Var(n2)]
            word = {True: "VERDADERA", False: "FALSA"}
            context = [f"{n1} ES {word[env[n1]]}", f"{n2} ES {word[env[n2]]}"]
        f = random_formula(rng, atoms)
        return Question(
            kind="valor",
            title="ICEBERG",
            lines=[to_text(letters_only(f))],
            symbols=[to_symbols(f)],
            ask="¿ES VERDADERA?",
            answer=evaluate(f, env),
            explanation=explain_evaluation(f, env),
            context=context,
        )

    def _equivalencia(self) -> Question:
        rng = self.rng
        n1, n2 = self._letters()
        x, y = (Var(n1), Var(n2)) if rng.random() < 0.5 else (Var(n2), Var(n1))
        p, q = rng.choice(EQUIVALENCE_MODELS)(x, y)
        if rng.random() < 0.25 and isinstance(q, BINARY):  # a veces cambiar el conectivo
            other = rng.choice([c for c in BINARY if c is not type(q)])
            q = other(q.left, q.right)
        if rng.random() < 0.5:
            p, q = q, p
        diff = first_difference(p, q)
        rows = 2 ** len(set(variables(p)) | set(variables(q)))
        return Question(
            kind="equivalencia",
            title="ICEBERG",
            lines=[f"1: {to_text(p)}", f"2: {to_text(q)}"],
            symbols=[f"1: {to_symbols(p)}", f"2: {to_symbols(q)}"],
            ask="¿SON EQUIVALENTES?",
            answer=diff is None,
            explanation=f"MISMA TABLA EN LAS {rows} FILAS" if diff is None else f"DIFIEREN CON {_row(diff)}",
        )

    def _tautologia(self) -> Question:
        rng = self.rng
        n1, n2 = self._letters()
        atoms = [Var(n1), Var(n2)]
        if rng.random() < 0.5:
            p, q = rng.sample(atoms, 2)
            f = rng.choice(TAUTOLOGY_MODELS)(p, q)
        else:
            f = random_formula(rng, atoms)
        names = sorted(variables(f))
        counter = counterexample(f)
        rows = 2 ** len(names)
        return Question(
            kind="tautologia",
            title="ICEBERG",
            lines=[to_text(f)],
            symbols=[to_symbols(f)],
            ask="¿ES SIEMPRE VERDADERA?",
            answer=counter is None,
            explanation=f"VERDADERA EN LAS {rows} FILAS" if counter is None else f"FALLA CON {_row(counter)}",
            context=[f"{' Y '.join(names)} PUEDEN SER V O F."],
        )
