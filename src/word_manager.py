"""
word_manager.py — Les dictionnaires de WORD HUNTER.

Rôle :
    - importer et valider les mots à deviner (data/words_xx.csv) ;
    - importer les propositions acceptées (data/allowed_xx.txt) ;
    - filtrer par difficulté et par longueur ;
    - tirer un mot au hasard sans répéter ceux déjà joués dans la session ;
    - dire si une proposition du joueur est un mot connu.

Ce module ne dépend PAS de Pygame : il se teste entièrement avec pytest.

Rapport rapide sur tes fichiers (depuis la racine du projet) :
    python src/word_manager.py
"""

import csv
import random
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import config

REQUIRED_COLUMNS = ("id", "word", "difficulty")    # "category" est facultative


# ===========================================================================
# STRUCTURES DE DONNÉES
# ===========================================================================
@dataclass(frozen=True)
class Word:
    """Un mot à deviner. frozen=True : non modifiable une fois créé."""

    id: int
    text: str            # toujours normalisé : majuscules A-Z, sans accent
    difficulty: str      # "easy", "medium" ou "hard"
    category: str = ""   # vide si non renseignée

    @property
    def length(self):
        """Nombre de lettres du mot."""
        return len(self.text)


@dataclass
class LoadReport:
    """Compte rendu d'un chargement : ce qui a été retenu et ce qui a été rejeté."""

    loaded: int = 0
    errors: list = field(default_factory=list)   # un message par ligne rejetée


class NoWordAvailableError(Exception):
    """Levée quand aucun mot ne correspond aux critères demandés."""


# ===========================================================================
# NORMALISATION ET VALIDATION (fonctions pures)
# ===========================================================================
def normalize_word(raw):
    """
    Met un mot au format du jeu : sans espace autour, en MAJUSCULES, sans accent.

    'Élève ' → 'ELEVE'   ;   'garçon' → 'GARCON'
    Les caractères sans équivalent simple (œ, æ, chiffres, tirets…) sont conservés :
    c'est validate_word qui les refusera.
    """
    text = raw.strip().upper()
    decomposed = unicodedata.normalize("NFD", text)   # 'É' → 'E' + accent séparé
    return "".join(char for char in decomposed if unicodedata.category(char) != "Mn")


def validate_word(word):
    """
    Vérifie un mot DÉJÀ normalisé. Renvoie None s'il est valide, sinon le motif du refus.
    """
    if not word:
        return "mot vide"
    if not (word.isascii() and word.isalpha()):
        return "caractères interdits (A-Z uniquement : pas de œ, tiret, espace, apostrophe ni chiffre)"
    if not config.MIN_WORD_LENGTH <= len(word) <= config.MAX_WORD_LENGTH:
        return f"{len(word)} lettres (attendu : {config.MIN_WORD_LENGTH} à {config.MAX_WORD_LENGTH})"
    return None


# ===========================================================================
# LECTURE DES FICHIERS
# ===========================================================================
def _read_text(path):
    """Lit un fichier texte en UTF-8 (BOM d'Excel toléré), avec repli sur l'encodage Windows."""
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return path.read_text(encoding="cp1252")


def _parse_row(row, seen_ids, seen_words):
    """
    Transforme une ligne du CSV en Word.
    Lève ValueError avec un message clair si la ligne est invalide.
    """
    raw_id = (row.get("id") or "").strip()
    if not raw_id.isdigit():
        raise ValueError(f"id '{raw_id}' invalide (entier positif attendu)")
    word_id = int(raw_id)
    if word_id in seen_ids:
        raise ValueError(f"id {word_id} déjà utilisé")

    raw_word = row.get("word") or ""
    text = normalize_word(raw_word)
    problem = validate_word(text)
    if problem:
        raise ValueError(f"mot '{raw_word.strip()}' refusé : {problem}")
    if text in seen_words:
        raise ValueError(f"mot '{text}' en double")

    difficulty = (row.get("difficulty") or "").strip().lower()
    if difficulty not in config.DIFFICULTIES:
        raise ValueError(f"difficulté '{difficulty}' inconnue (attendu : {', '.join(config.DIFFICULTIES)})")

    category = (row.get("category") or "").strip().upper()
    return Word(word_id, text, difficulty, category)


def load_words_csv(path):
    """
    Charge un fichier de mots à deviner.

    Renvoie (liste de Word valides, LoadReport).
    Lève FileNotFoundError si le fichier n'existe pas,
    et ValueError si l'en-tête ne contient pas les colonnes obligatoires.
    """
    lines = _read_text(path).splitlines()
    if not lines:
        raise ValueError(f"{path.name} est vide")

    delimiter = ";" if ";" in lines[0] else ","        # on devine le séparateur grâce à l'en-tête
    reader = csv.DictReader(lines, delimiter=delimiter)
    reader.fieldnames = [name.strip().lower() for name in (reader.fieldnames or [])]
    missing = [column for column in REQUIRED_COLUMNS if column not in reader.fieldnames]
    if missing:
        raise ValueError(f"{path.name} : colonne(s) manquante(s) : {', '.join(missing)}")

    words, report = [], LoadReport()
    seen_ids, seen_words = set(), set()
    for row in reader:
        line = reader.line_num                          # numéro de ligne dans le fichier (en-tête = 1)
        try:
            word = _parse_row(row, seen_ids, seen_words)
        except ValueError as error:
            report.errors.append(f"ligne {line} : {error}")
            continue
        words.append(word)
        seen_ids.add(word.id)
        seen_words.add(word.text)

    report.loaded = len(words)
    return words, report


def load_allowed_words(path):
    """
    Charge une liste de propositions acceptées (un mot par ligne).
    Renvoie un set de mots normalisés et valides. Fichier absent → set vide.
    """
    if not path.exists():
        return set()
    normalized = (normalize_word(line) for line in _read_text(path).splitlines())
    return {word for word in normalized if validate_word(word) is None}


# ===========================================================================
# LE GESTIONNAIRE DE MOTS
# ===========================================================================
class WordManager:
    """
    Dictionnaire d'une langue : mots à deviner + propositions acceptées.

    Un WordManager vit pendant toute la session : il se souvient des mots déjà tirés
    pour ne pas les reproposer tant qu'il en reste d'autres.
    """

    def __init__(self, language, words, allowed_guesses=None, rng=None):
        self.language = language
        self.words = list(words)
        # Toute solution possible est forcément une proposition acceptée.
        self.allowed_guesses = set(allowed_guesses or ()) | {word.text for word in self.words}
        self.rng = rng or random.Random()      # générateur injectable : reproductible dans les tests
        self._used = set()                     # textes des mots déjà tirés dans la session

    @classmethod
    def from_files(cls, language, data_dir=None, rng=None):
        """
        Construit le gestionnaire d'une langue à partir des fichiers de data/.
        Renvoie (WordManager, LoadReport).
        """
        data_dir = Path(data_dir) if data_dir else config.DATA_DIR
        words, report = load_words_csv(data_dir / config.WORD_FILES[language])
        allowed_path = data_dir / config.ALLOWED_FILES[language]
        allowed = load_allowed_words(allowed_path)
        if not allowed:
            report.errors.append(f"{allowed_path.name} absent ou vide : seuls les mots du CSV seront acceptés")
        return cls(language, words, allowed, rng), report

    def get_words(self, difficulty=None, length=None):
        """Mots filtrés par difficulté et/ou longueur (None = pas de filtre)."""
        return [
            word for word in self.words
            if (difficulty is None or word.difficulty == difficulty)
            and (length is None or word.length == length)
        ]

    def draw_word(self, difficulty, length=None):
        """
        Tire au hasard un mot de la difficulté (et éventuellement de la longueur) demandée.

        Évite les mots déjà tirés dans la session. Quand tous les mots correspondants
        ont été joués, on les « oublie » et on recommence un cycle.
        Lève NoWordAvailableError si aucun mot ne correspond aux critères.
        """
        candidates = self.get_words(difficulty, length)
        if not candidates:
            raise NoWordAvailableError(
                f"aucun mot '{difficulty}'" + (f" de {length} lettres" if length else "")
                + f" dans le dictionnaire '{self.language}'"
            )
        fresh = [word for word in candidates if word.text not in self._used]
        if not fresh:                                          # cycle terminé pour ces critères
            self._used -= {word.text for word in candidates}
            fresh = candidates
        word = self.rng.choice(fresh)
        self._used.add(word.text)
        return word

    def is_accepted_guess(self, guess):
        """True si la proposition (normalisée) figure dans le dictionnaire de la langue."""
        return normalize_word(guess) in self.allowed_guesses

    def stats(self):
        """Nombre de mots par difficulté, par exemple {"easy": 40, "medium": 35, "hard": 25}."""
        return {difficulty: len(self.get_words(difficulty)) for difficulty in config.DIFFICULTIES}


# ===========================================================================
# RAPPORT EN LIGNE DE COMMANDE : python src/word_manager.py
# ===========================================================================
def print_report():
    """Affiche, pour chaque langue, le nombre de mots par niveau et les lignes rejetées."""
    for language in config.LANGUAGES:
        print(f"\n=== {language.upper()} ===")
        try:
            manager, report = WordManager.from_files(language)
        except (FileNotFoundError, ValueError) as error:
            print(f"  ERREUR : {error}")
            continue
        for difficulty, count in manager.stats().items():
            print(f"  {difficulty:<7} {count:>5} mots")
        print(f"  propositions acceptées : {len(manager.allowed_guesses)}")
        for message in report.errors:
            print(f"  ! {message}")


if __name__ == "__main__":
    print_report()