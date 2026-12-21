"""Tests de config.py : cohérence des thèmes et des traductions."""

import config


def test_all_themes_have_same_roles():
    """Chaque thème doit définir exactement les mêmes rôles de couleur."""
    reference = set(config.THEMES[config.DEFAULT_THEME])
    for name, colors in config.THEMES.items():
        assert set(colors) == reference, f"rôles différents dans le thème '{name}'"


def test_all_languages_have_same_keys():
    """Chaque langue doit traduire exactement les mêmes clés."""
    reference = set(config.TEXTS[config.DEFAULT_LANGUAGE])
    for language in config.LANGUAGES:
        assert set(config.TEXTS[language]) == reference, f"clés différentes pour '{language}'"


def test_colors_are_valid_rgb():
    """Toute couleur est un triplet d'entiers entre 0 et 255."""
    all_colors = [color for theme in config.THEMES.values() for color in theme.values()]
    all_colors += list(config.LETTER_COLORS.values())
    for color in all_colors:
        assert len(color) == 3 and all(0 <= value <= 255 for value in color)


def test_get_text_fills_placeholders():
    """get_text remplace les {emplacements} par les valeurs données."""
    assert config.get_text("fr", "coming_soon", step=6) == "Bientôt disponible (étape 6)"
    assert config.get_text("en", "coming_soon", step=6) == "Coming soon (step 6)"