"""
game_logic.py — Les règles pures de WORD HUNTER.

Uniquement des fonctions sans état et sans affichage :
    - max_attempts      : nombre d'essais selon la longueur du mot ;
    - evaluate_guess    : coloration d'une proposition (gestion des lettres répétées) ;
    - is_winning        : la proposition est-elle entièrement correcte ?
    - validate_guess    : la proposition est-elle recevable ?
    - merge_letter_states : état de chaque lettre pour le clavier à l'écran.

Aucune dépendance à Pygame : tout se teste avec pytest.
"""

from collections import Counter

import config
from word_manager import normalize_word

# Priorité des états pour le clavier : une lettre déjà verte ne redevient jamais jaune.
STATE_PRIORITY = {config.ABSENT: 0, config.PRESENT: 1, config.CORRECT: 2}


class GuessError(Exception):
    """
    Proposition refusée. Ne consomme pas d'essai.

    key    : clé de traduction du message (ex. "guess_wrong_length")
    values : valeurs à insérer dans le message (ex. {"n": 5})
    """

    def __init__(self, key, **values):
        super().__init__(key)
        self.key = key
        self.values = values


def max_attempts(word_length):
    """Nombre d'essais accordés pour un mot de `word_length` lettres (5 → 7, 6 → 6, 7 → 5)."""
    try:
        return config.ATTEMPTS_BY_LENGTH[word_length]
    except KeyError:
        raise ValueError(f"longueur de mot non prise en charge : {word_length}") from None


def evaluate_guess(secret, guess):
    """
    Compare `guess` au mot `secret` (mêmes longueurs, déjà normalisés) et renvoie
    une chaîne d'états, une lettre par position : "G" vert, "Y" jaune, "R" rouge.

    Algorithme en deux passes, pour gérer correctement les lettres répétées :
      1. on marque les lettres bien placées (vert) ;
      2. on compte les lettres du secret qui n'ont PAS été trouvées en passe 1,
         puis on attribue les jaunes dans la limite de ce stock.

    Exemple : evaluate_guess("TABLE", "ELEVE") → "RYRRG"
    (un seul E dans TABLE, déjà « consommé » par le vert final : les deux autres E sont rouges).
    """
    if len(secret) != len(guess):
        raise ValueError("le secret et la proposition doivent avoir la même longueur")

    result = [config.ABSENT] * len(guess)

    # Passe 1 : les verts.
    for i, (s_letter, g_letter) in enumerate(zip(secret, guess)):
        if g_letter == s_letter:
            result[i] = config.CORRECT

    # Stock des lettres du secret encore disponibles pour des jaunes.
    remaining = Counter(s for s, state in zip(secret, result) if state != config.CORRECT)

    # Passe 2 : les jaunes, de gauche à droite, tant qu'il en reste en stock.
    for i, g_letter in enumerate(guess):
        if result[i] != config.CORRECT and remaining[g_letter] > 0:
            result[i] = config.PRESENT
            remaining[g_letter] -= 1

    return "".join(result)


def is_winning(feedback):
    """True si toutes les lettres sont vertes."""
    return bool(feedback) and all(state == config.CORRECT for state in feedback)


def validate_guess(raw_guess, word_length, is_known_word):
    """
    Normalise et vérifie une proposition. Renvoie la proposition normalisée.

    is_known_word : fonction qui reçoit un mot et renvoie True s'il est dans le dictionnaire
                    (en pratique WordManager.is_accepted_guess).
    Lève GuessError avec une clé de traduction si la proposition est refusée.
    """
    guess = normalize_word(raw_guess)
    if len(guess) != word_length:
        raise GuessError("guess_wrong_length", n=word_length)
    if not (guess.isascii() and guess.isalpha()):
        raise GuessError("guess_invalid_chars")
    if not is_known_word(guess):
        raise GuessError("guess_unknown_word")
    return guess


def merge_letter_states(states, guess, feedback):
    """
    Met à jour le dictionnaire {lettre: état} affiché sur le clavier.
    Une lettre garde toujours son meilleur état connu (vert > jaune > rouge).
    Renvoie un NOUVEAU dictionnaire (l'ancien n'est pas modifié).
    """
    merged = dict(states)
    for letter, state in zip(guess, feedback):
        current = merged.get(letter)
        if current is None or STATE_PRIORITY[state] > STATE_PRIORITY[current]:
            merged[letter] = state
    return merged