"""Tests de word_manager.py : normalisation, validation, import CSV, tirage, propositions."""

import random

import pytest

from word_manager import (
    LoadReport,
    NoWordAvailableError,
    Word,
    WordManager,
    load_allowed_words,
    load_words_csv,
    normalize_word,
    validate_word,
)


# ---------------------------------------------------------------------------
# Outils de test
# ---------------------------------------------------------------------------
def write_csv(folder, content, name="words.csv"):
    """Écrit `content` dans un fichier du dossier temporaire et renvoie son chemin."""
    path = folder / name
    path.write_text(content, encoding="utf-8")
    return path


def make_manager(*words, allowed=None, seed=0):
    """Crée un WordManager à partir de tuples (texte, difficulté), avec un hasard reproductible."""
    word_objects = [Word(i, text, difficulty) for i, (text, difficulty) in enumerate(words, start=1)]
    return WordManager("fr", word_objects, allowed, rng=random.Random(seed))


# ---------------------------------------------------------------------------
# normalize_word / validate_word
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("pomme", "POMME"),
        ("  Pomme ", "POMME"),
        ("élève", "ELEVE"),
        ("garçon", "GARCON"),
        ("château", "CHATEAU"),
        ("NAÏVE", "NAIVE"),
    ],
)
def test_normalize_word(raw, expected):
    assert normalize_word(raw) == expected


@pytest.mark.parametrize("word", ["POMME", "MAISON", "VOITURE"])
def test_validate_word_accepts_5_to_7_letters(word):
    assert validate_word(word) is None


@pytest.mark.parametrize(
    "word",
    ["", "CHAT", "ORDINATEUR", "PORTE-CLE", "AUJOURD'HUI", "ŒUVRE", "MOT12", "DEUX MOTS"],
)
def test_validate_word_rejects_invalid(word):
    assert validate_word(word) is not None


# ---------------------------------------------------------------------------
# load_words_csv
# ---------------------------------------------------------------------------
def test_load_valid_csv(tmp_path):
    path = write_csv(tmp_path, "id;word;difficulty;category\n1;pomme;easy;FOOD\n2;nuage;medium;\n")
    words, report = load_words_csv(path)
    assert words == [Word(1, "POMME", "easy", "FOOD"), Word(2, "NUAGE", "medium", "")]
    assert report == LoadReport(loaded=2, errors=[])


def test_load_csv_with_comma_and_excel_bom(tmp_path):
    path = tmp_path / "words.csv"
    path.write_text("id,word,difficulty,category\n1,route,EASY,transport\n", encoding="utf-8-sig")
    words, _ = load_words_csv(path)
    assert words == [Word(1, "ROUTE", "easy", "TRANSPORT")]


def test_load_csv_category_column_is_optional(tmp_path):
    path = write_csv(tmp_path, "id;word;difficulty\n1;pomme;easy\n")
    words, _ = load_words_csv(path)
    assert words[0].category == ""


def test_load_csv_reports_each_invalid_line(tmp_path):
    content = (
        "id;word;difficulty;category\n"
        "1;pomme;easy;FOOD\n"          # ligne 2 : valide
        "1;route;easy;\n"              # ligne 3 : id en double
        "2;Pomme;medium;\n"            # ligne 4 : mot en double
        "3;chat;easy;\n"               # ligne 5 : trop court
        "4;nuage;expert;\n"            # ligne 6 : difficulté inconnue
        "abc;fleur;easy;\n"            # ligne 7 : id non entier
    )
    words, report = load_words_csv(write_csv(tmp_path, content))
    assert [word.text for word in words] == ["POMME"]
    assert len(report.errors) == 5
    for line_number, error in zip(range(3, 8), report.errors):
        assert error.startswith(f"ligne {line_number} :")


def test_load_csv_missing_column_raises(tmp_path):
    path = write_csv(tmp_path, "id;word\n1;pomme\n")
    with pytest.raises(ValueError, match="difficulty"):
        load_words_csv(path)


def test_load_csv_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_words_csv(tmp_path / "absent.csv")


# ---------------------------------------------------------------------------
# load_allowed_words
# ---------------------------------------------------------------------------
def test_load_allowed_words_filters_and_normalizes(tmp_path):
    path = write_csv(tmp_path, "pomme\nÉlève\nchat\nporte-clé\npomme\n", name="allowed.txt")
    assert load_allowed_words(path) == {"POMME", "ELEVE"}


def test_load_allowed_words_missing_file_gives_empty_set(tmp_path):
    assert load_allowed_words(tmp_path / "absent.txt") == set()


# ---------------------------------------------------------------------------
# WordManager : filtrage et tirage
# ---------------------------------------------------------------------------
def test_get_words_filters_by_difficulty_and_length():
    manager = make_manager(("POMME", "easy"), ("MAISON", "easy"), ("NUAGE", "medium"))
    assert [w.text for w in manager.get_words("easy")] == ["POMME", "MAISON"]
    assert [w.text for w in manager.get_words("easy", length=6)] == ["MAISON"]
    assert len(manager.get_words()) == 3


def test_draw_word_respects_difficulty():
    manager = make_manager(("POMME", "easy"), ("NUAGE", "medium"), ("QUARTZ", "hard"))
    for _ in range(10):
        assert manager.draw_word("medium").text == "NUAGE"


def test_draw_word_does_not_repeat_until_all_used():
    texts = ["POMME", "ROUTE", "MAISON", "JARDIN", "CHAISE"]
    manager = make_manager(*[(text, "easy") for text in texts])
    first_cycle = [manager.draw_word("easy").text for _ in texts]
    assert sorted(first_cycle) == sorted(texts)          # chaque mot exactement une fois
    assert manager.draw_word("easy").text in texts       # puis un nouveau cycle commence


def test_draw_word_is_reproducible_with_same_seed():
    words = [(text, "easy") for text in ["POMME", "ROUTE", "MAISON", "JARDIN", "CHAISE"]]
    draws_a = [make_manager(*words, seed=42).draw_word("easy").text for _ in range(3)]
    draws_b = [make_manager(*words, seed=42).draw_word("easy").text for _ in range(3)]
    assert draws_a == draws_b


def test_draw_word_raises_when_nothing_matches():
    manager = make_manager(("POMME", "easy"))
    with pytest.raises(NoWordAvailableError):
        manager.draw_word("hard")
    with pytest.raises(NoWordAvailableError):
        manager.draw_word("easy", length=7)


# ---------------------------------------------------------------------------
# WordManager : propositions acceptées
# ---------------------------------------------------------------------------
def test_is_accepted_guess():
    manager = make_manager(("POMME", "easy"), allowed={"ARBRE", "ELEVE"})
    assert manager.is_accepted_guess("arbre")       # dans la liste acceptée, casse ignorée
    assert manager.is_accepted_guess("élève")       # accents ignorés
    assert manager.is_accepted_guess("POMME")       # un mot à deviner est toujours accepté
    assert not manager.is_accepted_guess("XQZWT")


# ---------------------------------------------------------------------------
# Fichiers réels du projet
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("language", ["fr", "en"])
def test_project_word_files_load_without_errors(language):
    """Tes propres CSV ne doivent contenir aucune ligne rejetée, et chaque niveau au moins un mot."""
    manager, report = WordManager.from_files(language)
    csv_errors = [error for error in report.errors if "allowed" not in error]
    assert csv_errors == []
    assert all(count > 0 for count in manager.stats().values())