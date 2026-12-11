"""Opt-in, bounded lexical rewrites for noisy English and Spanish prose."""

import re
from types import MappingProxyType
from typing import Mapping

# Intentionally small: ambiguous forms, accent-only corrections and negations
# are excluded. This is not a general dictionary or contextual spell checker.
COMMON_TYPOS: Mapping[str, str] = MappingProxyType({
    "accoutn": "account",
    "adn": "and",
    "algoritm": "algorithm",
    "becuase": "because",
    "compliation": "compilation",
    "documetn": "document",
    "enviroment": "environment",
    "exmaple": "example",
    "fucntion": "function",
    "infomation": "information",
    "langauge": "language",
    "libary": "library",
    "mesage": "message",
    "neccessary": "necessary",
    "ouptut": "output",
    "paramter": "parameter",
    "promtp": "prompt",
    "pyhton": "python",
    "pytonh": "python",
    "recieve": "receive",
    "requrement": "requirement",
    "resouce": "resource",
    "soruce": "source",
    "strucutre": "structure",
    "teh": "the",
    "toknes": "tokens",
    "usre": "user",
    "writting": "writing",
    "apliacacion": "aplicacion",
    "archvio": "archivo",
    "compilacoin": "compilacion",
    "desarollo": "desarrollo",
    "documetno": "documento",
    "ejemlpo": "ejemplo",
    "escritrua": "escritura",
    "estrucutra": "estructura",
    "inforamcion": "informacion",
    "informacoin": "informacion",
    "instrucion": "instruccion",
    "lengauje": "lenguaje",
    "proeycto": "proyecto",
    "progrmacion": "programacion",
    "respuetsa": "respuesta",
    "usaurio": "usuario",
})
_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)
_REPEAT = re.compile(r"\b(the|and|of|to|el|la|los|las|de|del|que|y)(?: +\1)+\b", re.I)


class CorrectCommonTypos:
    """Replace only explicitly enumerated words, preserving title case."""

    name = "correct-common-typos"

    def apply(self, text: str) -> str:
        def correct(match: re.Match[str]) -> str:
            word = match.group()
            if not (word.islower() or word.istitle()):
                return word
            replacement = COMMON_TYPOS.get(word.lower())
            if replacement is None:
                return word
            return replacement.capitalize() if word.istitle() else replacement

        return _WORD.sub(correct, text)


class CollapseRepeatedWords:
    """Collapse adjacent repeated function words; emphasis may be lost."""

    name = "collapse-repeated-words"

    def apply(self, text: str) -> str:
        return _REPEAT.sub(lambda match: match.group(1), text)
