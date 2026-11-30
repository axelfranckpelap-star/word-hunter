"""Tests de l'étape 1 : vérifient que pytest trouve bien le code dans src/"""
from main import toggle_theme

def test_toggle_theme_light_to_dark():
    """Depuis le theme clair, on passe au thème sombre."""
    assert toggle_theme("light")=="dark"

def test_toggle_theme_dark_to_light():
    """Depuis le thème sombre, on revient au clair."""
    assert toggle_theme("dark")=="light"