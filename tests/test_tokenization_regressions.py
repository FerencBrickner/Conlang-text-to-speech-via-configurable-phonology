"""Tokenization regression tests using WŰZSŰ."""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from main import load_conlang_configuration, tokenize_input_text


def _tokenize_wuzsu(input_text: str) -> list[str]:
    consonants, vowels, _ = load_conlang_configuration(language_name="WŰZSŰ")
    return tokenize_input_text(
        input_text=input_text,
        consonant_configuration=consonants,
        vowel_configuration=vowels,
    )


def test_wuzsu_lords_prayer_tokenization() -> None:
    input_text: str = (
        "GYĒH FÜŰZS ØS SWÜÓ.\n"
        "ŰSZGÚ DZÓH SZØB.\n"
        "ĀSØLY DZÓH TYÚĀG.\n"
        "ÓB DZÓH LYÚL SZÚ DZSÓX LYŰ ØS SWÜÓ.\n"
        "DØÓ ÓGYĒG ĒTYĒ GYĒH KTYÚ RÓXĒM.\n"
        "KØTY ĀTYÚLY ÓGYĒG GYĒH CSÓÓWĒM.\n"
        "LYŰ GYĒ TYÚLY ØZĒM CSØF GYĒCSÚTY.\n"
        "KØTY ZÓF ĀŰZS GYĒM ØSÓ LYŰL.\n"
        "ÚZ ĀCŰB GYĒM TYÜØ BØH."
    )

    # fmt: off
    expected_tokens: list[str] = [
        "GY", "Ē", "H", " ", "F", "Ü", "Ű", "ZS", " ", "Ø", "S", " ",
        "S", "W", "Ü", "Ó", ".", "\n",

        "Ű", "SZ", "G", "Ú", " ", "DZ", "Ó", "H", " ", "SZ", "Ø", "B", ".", "\n",

        "Ā", "S", "Ø", "LY", " ", "DZ", "Ó", "H", " ", "TY", "Ú", "Ā", "G", ".", "\n",

        "Ó", "B", " ", "DZ", "Ó", "H", " ", "LY", "Ú", "L", " ", "SZ", "Ú", " ",
        "DZS", "Ó", "X", " ", "LY", "Ű", " ", "Ø", "S", " ", "S", "W", "Ü", "Ó", ".", "\n",

        "D", "Ø", "Ó", " ", "Ó", "GY", "Ē", "G", " ", "Ē", "TY", "Ē", " ",
        "GY", "Ē", "H", " ", "K", "TY", "Ú", " ", "R", "Ó", "X", "Ē", "M", ".", "\n",

        "K", "Ø", "TY", " ", "Ā", "TY", "Ú", "LY", " ", "Ó", "GY", "Ē", "G", " ",
        "GY", "Ē", "H", " ", "CS", "Ó", "Ó", "W", "Ē", "M", ".", "\n",

        "LY", "Ű", " ", "GY", "Ē", " ", "TY", "Ú", "LY", " ", "Ø", "Z", "Ē", "M", " ",
        "CS", "Ø", "F", " ", "GY", "Ē", "CS", "Ú", "TY", ".", "\n",

        "K", "Ø", "TY", " ", "Z", "Ó", "F", " ", "Ā", "Ű", "ZS", " ",
        "GY", "Ē", "M", " ", "Ø", "S", "Ó", " ", "LY", "Ű", "L", ".", "\n",

        "Ú", "Z", " ", "Ā", "C", "Ű", "B", " ", "GY", "Ē", "M", " ",
        "TY", "Ü", "Ø", " ", "B", "Ø", "H", ".",
    ]
    # fmt: on

    assert _tokenize_wuzsu(input_text) == expected_tokens


def test_wuzsu_hail_mary_tokenization() -> None:
    input_text: str = (
        "ŰDZÚ MĀRĀ, GYØSZÚ HÜØDZ,\n"
        "HØGYĀ ÓW DZÓXŰB.\n"
        "DZÓ ÓW SĒHÓ ØS SZÚ ØLYØP,\n"
        "KØTY ŰBLĒX GYØ DZÓH ÓSÚ ÓW SĒHÓ, JĒSÚS.\n"
        "SZÚD MĀRĀ, SĒT GYØ HØGYĀ,\n"
        "ĀHĀTYĒ GYĒLYÓD CSØWØD,\n"
        "BØTY, KØTY SZÚ ÚSĒM GYØ GYĒH ÓDŰ. ĀMĒN."
    )

    # fmt: off
    expected_tokens: list[str] = [
        "Ű", "DZ", "Ú", " ", "M", "Ā", "R", "Ā", ",", " ",
        "GY", "Ø", "SZ", "Ú", " ", "H", "Ü", "Ø", "DZ", ",", "\n",

        "H", "Ø", "GY", "Ā", " ", "Ó", "W", " ", "DZ", "Ó", "X", "Ű", "B", ".", "\n",

        "DZ", "Ó", " ", "Ó", "W", " ", "S", "Ē", "H", "Ó", " ",
        "Ø", "S", " ", "SZ", "Ú", " ", "Ø", "LY", "Ø", "P", ",", "\n",

        "K", "Ø", "TY", " ", "Ű", "B", "L", "Ē", "X", " ", "GY", "Ø", " ",
        "DZ", "Ó", "H", " ", "Ó", "S", "Ú", " ", "Ó", "W", " ",
        "S", "Ē", "H", "Ó", ",", " ", "J", "Ē", "S", "Ú", "S", ".", "\n",

        "SZ", "Ú", "D", " ", "M", "Ā", "R", "Ā", ",", " ", "S", "Ē", "T", " ",
        "GY", "Ø", " ", "H", "Ø", "GY", "Ā", ",", "\n",

        "Ā", "H", "Ā", "TY", "Ē", " ", "GY", "Ē", "LY", "Ó", "D", " ",
        "CS", "Ø", "W", "Ø", "D", ",", "\n",

        "B", "Ø", "TY", ",", " ", "K", "Ø", "TY", " ", "SZ", "Ú", " ",
        "Ú", "S", "Ē", "M", " ", "GY", "Ø", " ", "GY", "Ē", "H", " ",
        "Ó", "D", "Ű", ".", " ", "Ā", "M", "Ē", "N", ".",
    ]
    # fmt: on

    assert _tokenize_wuzsu(input_text) == expected_tokens


def test_wuzsu_glory_be_tokenization() -> None:
    input_text: str = (
        "ÓB ŰBLĀ Ø FÜŰZS,\n"
        "KØTY Ø GYŰST,\n"
        "KØTY Ø SZÚD SĒH,\n"
        "LYŰ ÓWÓ SZÚ CŰĀB TYŰ,\n"
        "ÓW BØTY, KØTY CÚF SÚS CSØRĒ,\n"
        "CÓÓNZ HĀBĒGYØ ZÜZ. ĀMĒN."
    )

    # fmt: off
    expected_tokens: list[str] = [
        "Ó", "B", " ", "Ű", "B", "L", "Ā", " ", "Ø", " ",
        "F", "Ü", "Ű", "ZS", ",",  "\n",

        "K", "Ø", "TY", " ", "Ø", " ", "GY", "Ű", "S", "T", ",", "\n",

        "K", "Ø", "TY", " ", "Ø", " ", "SZ", "Ú", "D", " ",
        "S", "Ē", "H", ",", "\n",

        "LY", "Ű", " ", "Ó", "W", "Ó", " ", "SZ", "Ú", " ",
        "C", "Ű", "Ā", "B", " ", "TY", "Ű", ",", "\n",

        "Ó", "W", " ", "B", "Ø", "TY", ",", " ", "K", "Ø", "TY", " ",
        "C", "Ú", "F", " ", "S", "Ú", "S", " ", "CS", "Ø", "R", "Ē", ",", "\n",

        "C", "Ó", "Ó", "N", "Z", " ", "H", "Ā", "B", "Ē", "GY", "Ø", " ",
        "Z", "Ü", "Z", ".", " ", "Ā", "M", "Ē", "N", ".",
    ]
    # fmt: on

    assert _tokenize_wuzsu(input_text) == expected_tokens
