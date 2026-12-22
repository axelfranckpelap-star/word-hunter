"""
game.py — L'état d'UNE partie de WORD HUNTER.

Une partie = un mot secret. La classe Game enregistre les propositions,
décompte les essais et décide de la victoire ou de la défaite.
Elle ne dessine rien et ne lit pas le clavier : l'interface lui transmet
les propositions et affiche ce qu'elle expose.
"""

from dataclasses import dataclass

from game_logic import evaluate_guess, is_winning, max_attempts, merge_letter_states, validate_guess

PLAYING = "playing"
WON = "won"
LOST = "lost"


@dataclass(frozen=True)
class GuessRecord:
    """Une proposition acceptée et son résultat ("GYRRG")."""

    word: str
    feedback: str


class Game:
    """
    Une partie en cours.

    secret        : le Word à deviner (voir word_manager.Word)
    is_known_word : fonction qui dit si une proposition est dans le dictionnaire
    language      : "fr" ou "en" (conservé pour la sauvegarde, étape 9)
    """

    def __init__(self, secret, is_known_word, language="fr"):
        self.secret = secret
        self.is_known_word = is_known_word
        self.language = language
        self.max_attempts = max_attempts(secret.length)
        self.guesses = []            # liste de GuessRecord, dans l'ordre
        self.letter_states = {}      # {lettre: "G"/"Y"/"R"} pour le clavier
        self.status = PLAYING
        self.elapsed = 0.0           # secondes de jeu (servira au chrono et aux scores)

    # ----- Informations lues par l'interface -------------------------------
    @property
    def word_length(self):
        return self.secret.length

    @property
    def attempts_used(self):
        return len(self.guesses)

    @property
    def attempts_left(self):
        return self.max_attempts - self.attempts_used

    @property
    def is_over(self):
        return self.status != PLAYING

    @property
    def wrong_attempts(self):
        """Nombre de propositions qui n'ont pas trouvé le mot (fera avancer le pendu)."""
        return sum(1 for record in self.guesses if not is_winning(record.feedback))

    # ----- Actions ---------------------------------------------------------
    def submit(self, raw_guess):
        """
        Joue une proposition.

        Renvoie le GuessRecord créé.
        Lève GuessError si la proposition est refusée (aucun essai consommé),
        et RuntimeError si la partie est déjà terminée.
        """
        if self.is_over:
            raise RuntimeError("la partie est terminée")

        guess = validate_guess(raw_guess, self.word_length, self.is_known_word)
        feedback = evaluate_guess(self.secret.text, guess)
        record = GuessRecord(guess, feedback)

        self.guesses.append(record)
        self.letter_states = merge_letter_states(self.letter_states, guess, feedback)
        self._update_status(feedback)
        return record

    def update(self, dt):
        """Fait avancer le temps de jeu de `dt` secondes (tant que la partie n'est pas finie)."""
        if not self.is_over:
            self.elapsed += dt

    # ----- Interne -----------------------------------------------------------
    def _update_status(self, feedback):
        """Victoire si tout est vert, défaite si les essais sont épuisés."""
        if is_winning(feedback):
            self.status = WON
        elif self.attempts_left == 0:
            self.status = LOST