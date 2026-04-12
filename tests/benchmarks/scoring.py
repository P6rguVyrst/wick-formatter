"""Normalised exact-match scoring for benchmark answers."""

import re
import string

_PUNCT_TABLE = str.maketrans("", "", string.punctuation)
_WS_RE = re.compile(r"\s+")


def normalise(text: str) -> str:
    text = text.lower()
    text = text.translate(_PUNCT_TABLE)
    text = _WS_RE.sub(" ", text)
    return text.strip()


def normalized_exact_match(answer: str, gold: str) -> bool:
    return normalise(answer) == normalise(gold)
