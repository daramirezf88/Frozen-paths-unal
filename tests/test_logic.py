import pytest

from frozen_paths.logic import (
    And, Iff, Implies, KINDS, Not, Or, QuestionGenerator, Var, equivalent, evaluate, is_tautology, to_symbols,
    to_text,
)

P, Q = Var("P"), Var("Q")
ROWS = [(0, 0), (0, 1), (1, 0), (1, 1)]


def table(f):
    return [int(evaluate(f, {"P": bool(a), "Q": bool(b)})) for a, b in ROWS]


def test_evaluator_matches_figure_a1():
    assert table(And(P, Q)) == [0, 0, 0, 1]
    assert table(Or(P, Q)) == [0, 1, 1, 1]
    assert table(Not(P)) == [1, 1, 0, 0]
    assert table(Implies(P, Q)) == [1, 1, 0, 1]
    assert table(Iff(P, Q)) == [1, 0, 0, 1]


def test_known_equivalences():
    assert equivalent(Implies(P, Q), Or(Not(P), Q))  # Ej. A.5
    assert equivalent(Not(Not(P)), P)  # Ej. A.4
    assert equivalent(Not(And(P, Q)), Or(Not(P), Not(Q)))  # Ejercicio 1
    assert not equivalent(Implies(P, Q), Implies(Q, P))
    assert not equivalent(And(P, Implies(P, Q)), Q)  # Ejercicio 2


def test_tautologies():
    assert is_tautology(Or(P, Not(P)))
    assert is_tautology(Implies(P, Implies(Q, P)))
    assert not is_tautology(Implies(Or(P, Q), P))


def test_symbols_and_text():
    f = Implies(And(P, Q), Not(P))
    assert to_symbols(f) == "(P ∧ Q) → ¬P"
    assert to_text(f) == "SI (P Y Q) ENTONCES (NO P)"  # parentesis: sin ambiguedad


@pytest.mark.parametrize("kind", KINDS)
def test_answers_are_not_constant(kind):
    answers = {QuestionGenerator(seed).next(kind).answer for seed in range(200)}
    assert answers == {True, False}


@pytest.mark.parametrize("kind", KINDS)
def test_questions_vary(kind):
    texts = {tuple(QuestionGenerator(seed).next(kind).lines) for seed in range(200)}
    assert len(texts) > 20


def test_same_seed_same_question():
    assert QuestionGenerator(7).next() == QuestionGenerator(7).next()


@pytest.mark.parametrize("kind", KINDS)
def test_generated_questions_include_symbols_and_a_clear_prompt(kind):
    question = QuestionGenerator(11).next(kind)

    assert question.ask.startswith("¿")
    assert question.symbols
    assert question.lines
