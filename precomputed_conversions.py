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


IPA_TO_ESPEAK_NG_HUNGARIAN: Final[dict[str, str]] = {
    # Consonants
    "b": "b",
    "t͡s": "ts",
    "t͡ʃ": "tS",
    "d̪": "d",
    "d͡z": "dz",
    "d͡ʒ": "dZ",
    "f": "f",
    "ɡ": "g",
    "ɟ": "J",
    "h": "h",
    "j": "j",
    "k": "k",
    "l": "l",
    "m": "m",
    "n": "n",
    "ɲ": "n^",
    "p": "p",
    "r": "R2",
    "ʃ": "S",
    "s": "s",
    "t̪": "t",
    "c": "c",
    "v": "v",
    "z": "z",
    "ʒ": "Z",

    # Vowels
    "y": "y",
    "yː": "y:",
    "øː": "Y:",
    "eː": "e:",
    "aː": "a:",
    "oː": "o:",
    "uː": "u:"
}