"""
config.py - Constantes, thèmes et textes de WORD HUNTER.

ce module ne dépend pas de pygame: il ne contient que des données.
Pour changer une couleur, une taille ou une traduction, cèest ici et nulle part ailleurs."""

from pathlib import Path
#------------------------------------------------------------------
#FENÊTRE
#----------------------------------------------------------------------------------------
WIDTH=1000
HEIGHT=720
FPS=60
WINDOW_TITLE = "WORD HUNTER"

DEFAULT_THEME="light"
DEFAULT_LANGUAGE="fr"
LANGUAGES=("fr","en")
#------------------------------------------------------------------------------------------------------------
# DONNÉES : emplacement des fichiers
#--------------------------------------------------------------------------------------------------------
# config.py est dans src/ : parent = src/, parent.parent = racine du projet.
ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"

# Mots à deviner (CSV que tu rédiges) et propositions acceptées (listes générées).
WORD_FILES = {"fr": "words_fr.csv", "en": "words_en.csv"}
ALLOWED_FILES = {"fr": "allowed_fr.txt", "en": "allowed_en.txt"}

# ---------------------------------------------------------------------------
# RÈGLES DES MOTS
# ---------------------------------------------------------------------------
MIN_WORD_LENGTH = 5
MAX_WORD_LENGTH = 7
DIFFICULTIES = ("easy", "medium", "hard")
# Nombre d'essais selon la longueur du mot secret.
ATTEMPTS_BY_LENGTH = {5: 7, 6: 6, 7: 5}

# Opacité du voile affiché en fin de partie (0 = transparent, 255 = opaque).
OVERLAY_ALPHA = 225

# Clavier affiché à l'écran, rangée par rangée.
KEYBOARD_LAYOUTS = {
    "fr": ("AZERTYUIOP", "QSDFGHJKLM", "WXCVBN"),
    "en": ("QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"),
}

#-------------------------------------------------------------------------------
# POLICES : taille en pixels pour chaque usage
#------------------------------------------------------------------------------------------
FONT_SIZES={
    "logo":104,
    "tile":60,
    "button":34,
    "body":30,
    "small":22,
    "title": 52,       # titres des écrans
    "grid": 40,        # lettres de la grille de jeu
    "key": 26,    
}
#------------------------------------------------------------------------------------------------
# THÈMES : un role -> une couleur(R,V,B)
#--------------------------------------------------------------------------------------------------------
THEMES = {
    "light": {
        "background": (245, 244, 239),
        "surface": (255, 255, 255),
        "text": (25, 25, 30),
        "text_secondary": (110, 110, 120),
        "border": (210, 210, 215),
        "button": (232, 232, 238),
        "button_hover": (214, 214, 224),
        "button_text": (25, 25, 30),
        "accent": (60, 90, 170),
        "accent_hover": (45, 72, 145),
        "accent_text": (255, 255, 255),
        "icon": (235, 165, 25),     # soleil
        "error": (190, 40, 40),          
    },
    "dark": {
        "background": (18, 18, 24),
        "surface": (32, 32, 42),
        "text": (235, 235, 235),
        "text_secondary": (150, 150, 160),
        "border": (70, 70, 85),
        "button": (45, 45, 58),
        "button_hover": (62, 62, 80),
        "button_text": (235, 235, 235),
        "accent": (90, 125, 220),
        "accent_hover": (110, 145, 235),
        "accent_text": (255, 255, 255),
        "icon": (215, 215, 235),         # lune
        "error": (240, 95, 95),        # dans "dark"
    },
}
# Couleurs des lettres évaluées :identiques dans les deux thàmes
# Résultat d'une lettre après une proposition (aussi stocké tel quel en base : "GYRRG").
CORRECT = "G"     # vert : bonne lettre, bonne place
PRESENT = "Y"     # jaune : bonne lettre, mauvaise place
ABSENT = "R"      # rouge : lettre absente
LETTER_COLORS = {
    CORRECT: (46, 160, 67),
    PRESENT: (214, 168, 28),
    ABSENT: (200, 55, 55),
}
LETTER_TEXT_COLOR=(255,255,255)
#-----------------------------------------------------------------------------------
# TEXTES DE L'INTERFACE
#------------------------------------------------------------------------------------------------
TEXTS={
    "fr": {
        "tagline": "Trouve le mot. Sauve le pendu.",
        "play": "Jouer",
        "leaderboard": "Classements",
        "stats": "Statistiques",
        "quit": "Quitter",
        "shortcuts": "Ctrl+T : thème   ·   Ctrl+L : langue   ·   Échap : quitter",
        "coming_soon": "Bientôt disponible (étape {step})",
        "choose_difficulty": "Choisis la difficulté",
        "easy": "Facile",
        "medium": "Moyen",
        "hard": "Difficile",
        "back": "Retour",
        "menu": "Menu",
        "play_again": "Rejouer",
        "enter": "Entrée",
        "delete": "Effacer",
        "attempts_left": "Essais restants : {n}",
        "level": "Niveau : {level}",
        "letters": "{n} lettres",
        "game_hint": "Tape un mot puis Entrée",
        "won": "Bravo !",
        "won_detail": "Mot trouvé en {n} essai(s)",
        "lost": "Perdu…",
        "lost_detail": "Le mot était {word}",
        "guess_wrong_length": "Le mot doit faire {n} lettres",
        "guess_invalid_chars": "Lettres uniquement",
        "guess_unknown_word": "Mot inconnu du dictionnaire",
        "no_word_available": "Aucun mot disponible pour ce niveau",
        "dictionary_error": "Dictionnaire introuvable : {name}",
    },
    "en": {
        "tagline": "Find the word. Save the hangman.",
        "play": "Play",
        "leaderboard": "Leaderboards",
        "stats": "Statistics",
        "quit": "Quit",
        "shortcuts": "Ctrl+T: theme   ·   Ctrl+L: language   ·   Esc: quit",
        "coming_soon": "Coming soon (step {step})",
        "choose_difficulty": "Choose the difficulty",
        "easy": "Easy",
        "medium": "Medium",
        "hard": "Hard",
        "back": "Back",
        "menu": "Menu",
        "play_again": "Play again",
        "enter": "Enter",
        "delete": "Delete",
        "attempts_left": "Attempts left: {n}",
        "level": "Level: {level}",
        "letters": "{n} letters",
        "game_hint": "Type a word, then press Enter",
        "won": "Well done!",
        "won_detail": "Word found in {n} attempt(s)",
        "lost": "Game over…",
        "lost_detail": "The word was {word}",
        "guess_wrong_length": "The word must have {n} letters",
        "guess_invalid_chars": "Letters only",
        "guess_unknown_word": "Not in the dictionary",
        "no_word_available": "No word available for this level",
        "dictionary_error": "Dictionary not found: {name}",
    },
}

def get_text(language,key,**values):
    """
    Renvoie le texte 'key' dans la 'language' demandé, emplacement {...} remplis.
    
    Exemple: get_text("en","coming_soon,step=6) -> "coming soon (step 6)"
    """
    return TEXTS[language][key].format(**values)
