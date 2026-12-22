"""Tests de game.py : déroulement d'une partie."""

import pytest

from game import LOST, PLAYING, WON, Game, GuessRecord
from game_logic import GuessError
from word_manager import Word

KNOWN_WORDS = {"TABLE", "ELEVE", "CABLE", "SABLE", "FABLE", "RABLE", "ROUTE", "ARBRE", "POMME"}


def make_game(secret="TABLE"):
    """Partie dont le secret est `secret`, avec un petit dictionnaire de test."""
    return Game(Word(1, secret, "easy"), lambda word: word in KNOWN_WORDS)


def test_new_game_initial_state():
    game = make_game("TABLE")
    assert game.status == PLAYING
    assert game.max_attempts == 7          # 5 lettres → 7 essais
    assert game.attempts_left == 7
    assert game.guesses == []


def test_submit_records_guess_and_feedback():
    game = make_game("TABLE")
    record = game.submit("élève")
    assert record == GuessRecord("ELEVE", "RYRRG")
    assert game.guesses == [record]
    assert game.attempts_left == 6
    assert game.letter_states == {"E": "G", "L": "Y", "V": "R"}


def test_win():
    game = make_game("TABLE")
    game.submit("CABLE")
    game.submit("table")
    assert game.status == WON
    assert game.is_over
    assert game.attempts_used == 2
    assert game.wrong_attempts == 1


def test_lose_after_all_attempts():
    game = make_game("TABLE")
    wrong = ["CABLE", "SABLE", "FABLE", "RABLE", "ROUTE", "ARBRE", "POMME"]
    for word in wrong:
        game.submit(word)
    assert game.status == LOST
    assert game.attempts_left == 0
    assert game.wrong_attempts == 7


def test_win_on_last_attempt_is_a_win():
    game = make_game("TABLE")
    for word in ["CABLE", "SABLE", "FABLE", "RABLE", "ROUTE", "ARBRE"]:
        game.submit(word)
    game.submit("TABLE")
    assert game.status == WON


def test_invalid_guess_does_not_consume_attempt():
    game = make_game("TABLE")
    with pytest.raises(GuessError):
        game.submit("ZZZZZ")              # inconnu
    with pytest.raises(GuessError):
        game.submit("TAB")                # trop court
    assert game.attempts_left == 7
    assert game.guesses == []


def test_cannot_play_after_game_over():
    game = make_game("TABLE")
    game.submit("TABLE")
    with pytest.raises(RuntimeError):
        game.submit("CABLE")


def test_elapsed_time_stops_when_game_is_over():
    game = make_game("TABLE")
    game.update(1.5)
    game.update(0.5)
    assert game.elapsed == pytest.approx(2.0)
    game.submit("TABLE")
    game.update(10)
    assert game.elapsed == pytest.approx(2.0)


def test_max_attempts_depends_on_length():
    assert make_game("MAISON").max_attempts == 6
    assert make_game("VOITURE").max_attempts == 5