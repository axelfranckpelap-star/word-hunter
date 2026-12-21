"""
build_allowed_words.py — Construit data/allowed_fr.txt ou data/allowed_en.txt
à partir d'une grande liste de mots brute.

Sources conseillées (licence MIT, à citer dans THIRD_PARTY_NOTICES.md) :
    https://github.com/words/an-array-of-french-words   → fichier index.json
    https://github.com/words/an-array-of-english-words  → fichier index.json

Usage (depuis la racine du projet, venv activé) :
    python tools/build_allowed_words.py fr chemin/vers/index.json
    python tools/build_allowed_words.py en chemin/vers/liste.txt

Formats d'entrée acceptés :
    .json : un tableau de mots, par exemple ["abaissa", "abaisse", ...]
    autre : un mot par ligne
"""

import argparse
import json
import sys
from pathlib import Path

# Le script est dans tools/, mais word_manager.py et config.py sont dans src/.
# On ajoute src/ aux dossiers où Python cherche les modules, AVANT de les importer.
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))

import config                                                  # noqa: E402  (import après sys.path)
from word_manager import normalize_word, validate_word         # noqa: E402


def read_raw_words(path):
    """Lit la liste brute : tableau JSON si l'extension est .json, sinon un mot par ligne."""
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".json":
        return json.loads(text)
    return text.splitlines()


def build_allowed(raw_words):
    """Normalise, garde les mots valides (5 à 7 lettres A-Z), supprime les doublons, trie."""
    normalized = (normalize_word(word) for word in raw_words)
    return sorted({word for word in normalized if validate_word(word) is None})


def main():
    parser = argparse.ArgumentParser(description="Construit la liste des propositions acceptées.")
    parser.add_argument("language", choices=config.LANGUAGES, help="langue de la liste (fr ou en)")
    parser.add_argument("source", type=Path, help="fichier brut (.json ou .txt)")
    args = parser.parse_args()

    raw_words = read_raw_words(args.source)
    allowed = build_allowed(raw_words)

    output = config.DATA_DIR / config.ALLOWED_FILES[args.language]
    output.write_text("\n".join(allowed) + "\n", encoding="utf-8")
    print(f"{len(raw_words)} mots lus → {len(allowed)} mots retenus → {output.relative_to(ROOT_DIR)}")


if __name__ == "__main__":
    main()