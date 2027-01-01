"""Consonant cluster test via WŰZSŰ."""

import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1]))

from main import (
    convert_graphemes_to_phonemes,
    load_conlang_configuration,
    tokenize_input_text,
)

# In WŰZSŰ, K represents /k/ and SZ represents /s/. S alone represents /ʃ/.
LORDS_PRAYER_X: str = (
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

LORDS_PRAYER_KSZ: str = (
    "GYĒH FÜŰZS ØS SWÜÓ.\n"
    "ŰSZGÚ DZÓH SZØB.\n"
    "ĀSØLY DZÓH TYÚĀG.\n"
    "ÓB DZÓH LYÚL SZÚ DZSÓKSZ LYŰ ØS SWÜÓ.\n"
    "DØÓ ÓGYĒG ĒTYĒ GYĒH KTYÚ RÓKSZĒM.\n"
    "KØTY ĀTYÚLY ÓGYĒG GYĒH CSÓÓWĒM.\n"
    "LYŰ GYĒ TYÚLY ØZĒM CSØF GYĒCSÚTY.\n"
    "KØTY ZÓF ĀŰZS GYĒM ØSÓ LYŰL.\n"
    "ÚZ ĀCŰB GYĒM TYÜØ BØH."
)

HAIL_MARY_X: str = (
    "ŰDZÚ MĀRĀ, GYØSZÚ HÜØDZ,\n"
    "HØGYĀ ÓW DZÓXŰB.\n"
    "DZÓ ÓW SĒHÓ ØS SZÚ ØLYØP,\n"
    "KØTY ŰBLĒX GYØ DZÓH ÓSÚ ÓW SĒHÓ, JĒSÚS.\n"
    "SZÚD MĀRĀ, SĒT GYØ HØGYĀ,\n"
    "ĀHĀTYĒ GYĒLYÓD CSØWØD,\n"
    "BØTY, KØTY SZÚ ÚSĒM GYØ GYĒH ÓDŰ. ĀMĒN."
)

HAIL_MARY_KSZ: str = (
    "ŰDZÚ MĀRĀ, GYØSZÚ HÜØDZ,\n"
    "HØGYĀ ÓW DZÓKSZŰB.\n"
    "DZÓ ÓW SĒHÓ ØS SZÚ ØLYØP,\n"
    "KØTY ŰBLĒKSZ GYØ DZÓH ÓSÚ ÓW SĒHÓ, JĒSÚS.\n"
    "SZÚD MĀRĀ, SĒT GYØ HØGYĀ,\n"
    "ĀHĀTYĒ GYĒLYÓD CSØWØD,\n"
    "BØTY, KØTY SZÚ ÚSĒM GYØ GYĒH ÓDŰ. ĀMĒN."
)


def _wuzsu_phonemes(input_text: str) -> list[str]:
    """Keep phoneme boundaries visible so ["ks"] differs from ["k", "s"]."""
    consonants, vowels, _ = load_conlang_configuration(language_name="WŰZSŰ")
    tokens = tokenize_input_text(
        input_text=input_text,
        consonant_configuration=consonants,
        vowel_configuration=vowels,
    )
    return convert_graphemes_to_phonemes(
        tokenized_input_text=tokens,
        consonant_configuration=consonants,
        vowel_configuration=vowels,
    )


def test_x_expands_to_two_phonemes() -> None:
    assert _wuzsu_phonemes("X") == ["k", "s"]


@pytest.mark.parametrize(
    "text_with_x, text_with_ksz",
    [
        pytest.param(LORDS_PRAYER_X, LORDS_PRAYER_KSZ, id="lords-prayer"),
        pytest.param(HAIL_MARY_X, HAIL_MARY_KSZ, id="hail-mary"),
    ],
)
def test_consonant_clusters(text_with_x: str, text_with_ksz: str) -> None:
    """The X and KSZ spellings must produce identical lists of IPA phonemes."""
    assert _wuzsu_phonemes(text_with_x) == _wuzsu_phonemes(text_with_ksz)
