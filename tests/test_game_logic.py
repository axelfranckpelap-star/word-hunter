"""Tests de game_logic.py : le cœur des règles du jeu."""

import pytest

from game_logic import (
    GuessError,
    evaluate_guess,
    is_winning,
    max_attempts,
    merge_letter_states,
    validate_guess,
)

# ---------------------------------------------------------------------------
# max_attempts
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(("length", "expected"), [(5, 7), (6, 6), (7, 5)])
def test_max_attempts(length, expected):
    assert max_attempts(length) == expected


@pytest.mark.parametrize("length", [4, 8])
def test_max_attempts_rejects_unsupported_length(length):
    with pytest.raises(ValueError):
        max_attempts(length)


# ---------------------------------------------------------------------------
# evaluate_guess : cas simples
# ---------------------------------------------------------------------------
def test_all_correct():
    assert evaluate_guess("POMME", "POMME") == "GGGGG"


def test_all_absent():
    assert evaluate_guess("POMME", "TIRAS") == "RRRRR"


def test_present_letters():
    # T et R sont dans le secret mais échangés : jaunes ; O, U, E sont bien placés : verts.
    assert evaluate_guess("ROUTE", "TOURE") == "YGGYG"


# ---------------------------------------------------------------------------
# evaluate_guess : lettres répétées (le vrai piège)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("secret", "guess", "expected"),
    [
        # Un seul E dans le secret, déjà vert : les autres E sont rouges.
        ("TABLE", "ELEVE", "RYRRG"),
        # Un seul E dans le secret, non trouvé : seul le PREMIER E est jaune.
        ("TABLE", "EEEXX", "YRRRR"),
        # Deux M dans le secret, deux M proposés au mauvais endroit : deux jaunes.
        ("POMME", "MMXXX", "YYRRR"),
        # Deux M dans le secret, un bien placé : l'autre M proposé devient jaune.
        ("POMME", "MXMXX", "YRGRR"),
        # Trois R proposés, deux R dans le secret : un vert, un jaune, et le troisième rouge.
        ("ARBRE", "RRRXX", "YGRRR"),
    ],
)
def test_repeated_letters(secret, guess, expected):
    assert evaluate_guess(secret, guess) == expected


def test_green_has_priority_over_earlier_yellow():
    # Secret : un seul L, en position 4. La proposition a un L en 1 et un L en 4.
    # Le L en 4 est vert ; le L en 1 ne doit PAS être jaune (le seul L est déjà pris).
    assert evaluate_guess("TABLE", "LXXLX") == "RRRGR"


def test_evaluate_requires_same_length():
    with pytest.raises(ValueError):
        evaluate_guess("POMME", "POMMES")


# ---------------------------------------------------------------------------
# is_winning
# ---------------------------------------------------------------------------
def test_is_winning():
    assert is_winning("GGGGG")
    assert not is_winning("GGGGY")
    assert not is_winning("")


# ---------------------------------------------------------------------------
# validate_guess
# ---------------------------------------------------------------------------
def known(word):
    """Faux dictionnaire pour les tests."""
    return word in {"POMME", "ELEVE", "MAISON"}


def test_validate_guess_normalizes():
    assert validate_guess("  élève ", 5, known) == "ELEVE"


@pytest.mark.parametrize(
    ("raw", "length", "key"),
    [
        ("POM", 5, "guess_wrong_length"),
        ("POMMES", 5, "guess_wrong_length"),
        ("PO-ME", 5, "guess_invalid_chars"),
        ("PO1ME", 5, "guess_invalid_chars"),
        ("ZZZZZ", 5, "guess_unknown_word"),
    ],
)
def test_validate_guess_errors(raw, length, key):
    with pytest.raises(GuessError) as info:
        validate_guess(raw, length, known)
    assert info.value.key == key


def test_wrong_length_error_carries_expected_length():
    with pytest.raises(GuessError) as info:
        validate_guess("POM", 6, known)
    assert info.value.values == {"n": 6}


# ---------------------------------------------------------------------------
# merge_letter_states
# ---------------------------------------------------------------------------
def test_merge_letter_states_keeps_best_state():
    states = merge_letter_states({}, "ELEVE", "RYRRG")
    assert states == {"E": "G", "L": "Y", "V": "R"}
    # Une proposition ultérieure où L est rouge ne doit pas faire régresser L.
    states = merge_letter_states(states, "LXXXX", "RRRRR")
    assert states["L"] == "Y"


def test_merge_letter_states_does_not_modify_input():
    original = {"A": "R"}
    merge_letter_states(original, "AXXXX", "GRRRR")
    assert original == {"A": "R"}