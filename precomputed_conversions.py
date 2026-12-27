from typing import Final


PIPER_HUNGARIAN_IPA_ADAPTATIONS: Final[dict[str, str]] = {
    "t͡s": "ts",
    "t͡ʃ": "tʃ",
    "d͡z": "dz",
    "d͡ʒ": "dʒ",
    "t̪": "t",
    "d̪": "d",
    "w": "u"
}


PUNCTUATION_TO_PAUSE = {
    ",": "comma", ".": "full_stop", "?": "question_mark", "!": "exclamation_mark"
}

# CSS10 Hungarian expects lowercase Hungarian spelling. Match entire IPA tokens.
HUNGARIAN_VOWELS = {
    "a": "a", "ɒ": "a", "aː": "á", "e": "e", "ɛ": "e", "eː": "é",
    "i": "i", "iː": "í", "o": "o", "oː": "ó", "ø": "ö", "øː": "ő",
    "u": "u", "uː": "ú", "y": "ü", "yː": "ű"
}

HUNGARIAN_CONSONANTS = {
    "b": "b", "c": "ty", "d": "d", "d̪": "d", "f": "f", "g": "g",
    "ɡ": "g", "ɟ": "gy", "h": "h", "j": "j", "k": "k", "l": "l",
    "m": "m", "n": "n", "ɲ": "ny", "p": "p", "r": "r", "s": "sz",
    "ʃ": "s", "t": "t", "t̪": "t", "v": "v", "z": "z", "ʒ": "zs",
    "t͡s": "c", "t͡ʃ": "cs", "d͡z": "dz", "d͡ʒ": "dzs",
    "w": "u", "x": "ch"  # Hungarian approximations for Esperanto Ŭ and Ĥ.
}
