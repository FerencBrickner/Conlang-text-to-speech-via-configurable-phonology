"""Test alternative spellings against IPA using WŰZSŰ."""

import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1]))

from main import (
    convert_graphemes_to_phonemes,
    load_conlang_configuration,
    tokenize_input_text,
)


def _wuzsu_ipa(input_text: str) -> str:
    consonants, vowels, _ = load_conlang_configuration(language_name="WŰZSŰ")
    tokens = tokenize_input_text(
        input_text=input_text,
        consonant_configuration=consonants,
        vowel_configuration=vowels,
    )
    phonemes = convert_graphemes_to_phonemes(
        tokenized_input_text=tokens,
        consonant_configuration=consonants,
        vowel_configuration=vowels,
    )
    return "".join(phonemes)


LORDS_PRAYER_ORIGINAL: str = (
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

LORDS_PRAYER_J: str = (
    "GYĒH FÜŰZS ØS SWÜÓ.\n"
    "ŰSZGÚ DZÓH SZØB.\n"
    "ĀSØJ DZÓH TYÚĀG.\n"
    "ÓB DZÓH JÚL SZÚ DZSÓX JŰ ØS SWÜÓ.\n"
    "DØÓ ÓGYĒG ĒTYĒ GYĒH KTYÚ RÓXĒM.\n"
    "KØTY ĀTYÚJ ÓGYĒG GYĒH CSÓÓWĒM.\n"
    "JŰ GYĒ TYÚJ ØZĒM CSØF GYĒCSÚTY.\n"
    "KØTY ZÓF ĀŰZS GYĒM ØSÓ JŰL.\n"
    "ÚZ ĀCŰB GYĒM TYÜØ BØH."
)

LORDS_PRAYER_Y: str = (
    "GYĒH FÜŰZS ØS SWÜÓ.\n"
    "ŰSZGÚ DZÓH SZØB.\n"
    "ĀSØY DZÓH TYÚĀG.\n"
    "ÓB DZÓH YÚL SZÚ DZSÓX YŰ ØS SWÜÓ.\n"
    "DØÓ ÓGYĒG ĒTYĒ GYĒH KTYÚ RÓXĒM.\n"
    "KØTY ĀTYÚY ÓGYĒG GYĒH CSÓÓWĒM.\n"
    "YŰ GYĒ TYÚY ØZĒM CSØF GYĒCSÚTY.\n"
    "KØTY ZÓF ĀŰZS GYĒM ØSÓ YŰL.\n"
    "ÚZ ĀCŰB GYĒM TYÜØ BØH."
)

LORDS_PRAYER_MIXED_LY_J_Y: str = (
    "GYĒH FÜŰZS ØS SWÜÓ.\n"
    "ŰSZGÚ DZÓH SZØB.\n"
    "ĀSØLY DZÓH TYÚĀG.\n"
    "ÓB DZÓH JÚL SZÚ DZSÓX YŰ ØS SWÜÓ.\n"
    "DØÓ ÓGYĒG ĒTYĒ GYĒH KTYÚ RÓXĒM.\n"
    "KØTY ĀTYÚJ ÓGYĒG GYĒH CSÓÓWĒM.\n"
    "LYŰ GYĒ TYÚY ØZĒM CSØF GYĒCSÚTY.\n"
    "KØTY ZÓF ĀŰZS GYĒM ØSÓ JŰL.\n"
    "ÚZ ĀCŰB GYĒM TYÜØ BØH."
)

LORDS_PRAYER_V: str = (
    "GYĒH FÜŰZS ØS SVÜÓ.\n"
    "ŰSZGÚ DZÓH SZØB.\n"
    "ĀSØLY DZÓH TYÚĀG.\n"
    "ÓB DZÓH LYÚL SZÚ DZSÓX LYŰ ØS SVÜÓ.\n"
    "DØÓ ÓGYĒG ĒTYĒ GYĒH KTYÚ RÓXĒM.\n"
    "KØTY ĀTYÚLY ÓGYĒG GYĒH CSÓÓVĒM.\n"
    "LYŰ GYĒ TYÚLY ØZĒM CSØF GYĒCSÚTY.\n"
    "KØTY ZÓF ĀŰZS GYĒM ØSÓ LYŰL.\n"
    "ÚZ ĀCŰB GYĒM TYÜØ BØH."
)


@pytest.mark.parametrize(
    "variant",
    [
        pytest.param(LORDS_PRAYER_J, id="J"),
        pytest.param(LORDS_PRAYER_Y, id="Y"),
        pytest.param(LORDS_PRAYER_MIXED_LY_J_Y, id="mixed-LY-J-Y"),
        pytest.param(LORDS_PRAYER_V, id="V"),
    ],
)
def test_wuzsu_lords_prayer_spellings(variant: str) -> None:
    assert _wuzsu_ipa(variant) == _wuzsu_ipa(LORDS_PRAYER_ORIGINAL)


HAIL_MARY_ORIGINAL: str = (
    "ŰDZÚ MĀRĀ, GYØSZÚ HÜØDZ,\n"
    "HØGYĀ ÓW DZÓXŰB.\n"
    "DZÓ ÓW SĒHÓ ØS SZÚ ØLYØP,\n"
    "KØTY ŰBLĒX GYØ DZÓH ÓSÚ ÓW SĒHÓ, JĒSÚS.\n"
    "SZÚD MĀRĀ, SĒT GYØ HØGYĀ,\n"
    "ĀHĀTYĒ GYĒLYÓD CSØWØD,\n"
    "BØTY, KØTY SZÚ ÚSĒM GYØ GYĒH ÓDŰ. ĀMĒN."
)

HAIL_MARY_LY: str = (
    "ŰDZÚ MĀRĀ, GYØSZÚ HÜØDZ,\n"
    "HØGYĀ ÓW DZÓXŰB.\n"
    "DZÓ ÓW SĒHÓ ØS SZÚ ØLYØP,\n"
    "KØTY ŰBLĒX GYØ DZÓH ÓSÚ ÓW SĒHÓ, LYĒSÚS.\n"
    "SZÚD MĀRĀ, SĒT GYØ HØGYĀ,\n"
    "ĀHĀTYĒ GYĒLYÓD CSØWØD,\n"
    "BØTY, KØTY SZÚ ÚSĒM GYØ GYĒH ÓDŰ. ĀMĒN."
)

HAIL_MARY_J: str = (
    "ŰDZÚ MĀRĀ, GYØSZÚ HÜØDZ,\n"
    "HØGYĀ ÓW DZÓXŰB.\n"
    "DZÓ ÓW SĒHÓ ØS SZÚ ØJØP,\n"
    "KØTY ŰBLĒX GYØ DZÓH ÓSÚ ÓW SĒHÓ, JĒSÚS.\n"
    "SZÚD MĀRĀ, SĒT GYØ HØGYĀ,\n"
    "ĀHĀTYĒ GYĒJÓD CSØWØD,\n"
    "BØTY, KØTY SZÚ ÚSĒM GYØ GYĒH ÓDŰ. ĀMĒN."
)

HAIL_MARY_Y: str = (
    "ŰDZÚ MĀRĀ, GYØSZÚ HÜØDZ,\n"
    "HØGYĀ ÓW DZÓXŰB.\n"
    "DZÓ ÓW SĒHÓ ØS SZÚ ØYØP,\n"
    "KØTY ŰBLĒX GYØ DZÓH ÓSÚ ÓW SĒHÓ, YĒSÚS.\n"
    "SZÚD MĀRĀ, SĒT GYØ HØGYĀ,\n"
    "ĀHĀTYĒ GYĒYÓD CSØWØD,\n"
    "BØTY, KØTY SZÚ ÚSĒM GYØ GYĒH ÓDŰ. ĀMĒN."
)

HAIL_MARY_MIXED_LY_J_Y: str = (
    "ŰDZÚ MĀRĀ, GYØSZÚ HÜØDZ,\n"
    "HØGYĀ ÓW DZÓXŰB.\n"
    "DZÓ ÓW SĒHÓ ØS SZÚ ØYØP,\n"
    "KØTY ŰBLĒX GYØ DZÓH ÓSÚ ÓW SĒHÓ, JĒSÚS.\n"
    "SZÚD MĀRĀ, SĒT GYØ HØGYĀ,\n"
    "ĀHĀTYĒ GYĒLYÓD CSØWØD,\n"
    "BØTY, KØTY SZÚ ÚSĒM GYØ GYĒH ÓDŰ. ĀMĒN."
)

HAIL_MARY_V: str = (
    "ŰDZÚ MĀRĀ, GYØSZÚ HÜØDZ,\n"
    "HØGYĀ ÓV DZÓXŰB.\n"
    "DZÓ ÓV SĒHÓ ØS SZÚ ØLYØP,\n"
    "KØTY ŰBLĒX GYØ DZÓH ÓSÚ ÓV SĒHÓ, JĒSÚS.\n"
    "SZÚD MĀRĀ, SĒT GYØ HØGYĀ,\n"
    "ĀHĀTYĒ GYĒLYÓD CSØVØD,\n"
    "BØTY, KØTY SZÚ ÚSĒM GYØ GYĒH ÓDŰ. ĀMĒN."
)


@pytest.mark.parametrize(
    "variant",
    [
        pytest.param(HAIL_MARY_LY, id="LY"),
        pytest.param(HAIL_MARY_J, id="J"),
        pytest.param(HAIL_MARY_Y, id="Y"),
        pytest.param(HAIL_MARY_MIXED_LY_J_Y, id="mixed-LY-J-Y"),
        pytest.param(HAIL_MARY_V, id="V"),
    ],
)
def test_wuzsu_hail_mary_spellings(variant: str) -> None:
    assert _wuzsu_ipa(variant) == _wuzsu_ipa(HAIL_MARY_ORIGINAL)


GLORY_BE_ORIGINAL: str = (
    "ÓB ŰBLĀ Ø FÜŰZS,\n"
    "KØTY Ø GYŰST,\n"
    "KØTY Ø SZÚD SĒH,\n"
    "LYŰ ÓWÓ SZÚ CŰĀB TYŰ,\n"
    "ÓW BØTY, KØTY CÚF SÚS CSØRĒ,\n"
    "CÓÓNZ HĀBĒGYØ ZÜZ. ĀMĒN."
)

GLORY_BE_J: str = (
    "ÓB ŰBLĀ Ø FÜŰZS,\n"
    "KØTY Ø GYŰST,\n"
    "KØTY Ø SZÚD SĒH,\n"
    "JŰ ÓWÓ SZÚ CŰĀB TYŰ,\n"
    "ÓW BØTY, KØTY CÚF SÚS CSØRĒ,\n"
    "CÓÓNZ HĀBĒGYØ ZÜZ. ĀMĒN."
)

GLORY_BE_Y: str = (
    "ÓB ŰBLĀ Ø FÜŰZS,\n"
    "KØTY Ø GYŰST,\n"
    "KØTY Ø SZÚD SĒH,\n"
    "YŰ ÓWÓ SZÚ CŰĀB TYŰ,\n"
    "ÓW BØTY, KØTY CÚF SÚS CSØRĒ,\n"
    "CÓÓNZ HĀBĒGYØ ZÜZ. ĀMĒN."
)

GLORY_BE_V: str = (
    "ÓB ŰBLĀ Ø FÜŰZS,\n"
    "KØTY Ø GYŰST,\n"
    "KØTY Ø SZÚD SĒH,\n"
    "LYŰ ÓVÓ SZÚ CŰĀB TYŰ,\n"
    "ÓV BØTY, KØTY CÚF SÚS CSØRĒ,\n"
    "CÓÓNZ HĀBĒGYØ ZÜZ. ĀMĒN."
)

GLORY_BE_MIXED_V_W: str = (
    "ÓB ŰBLĀ Ø FÜŰZS,\n"
    "KØTY Ø GYŰST,\n"
    "KØTY Ø SZÚD SĒH,\n"
    "LYŰ ÓVÓ SZÚ CŰĀB TYŰ,\n"
    "ÓW BØTY, KØTY CÚF SÚS CSØRĒ,\n"
    "CÓÓNZ HĀBĒGYØ ZÜZ. ĀMĒN."
)


@pytest.mark.parametrize(
    "variant",
    [
        pytest.param(GLORY_BE_J, id="J"),
        pytest.param(GLORY_BE_Y, id="Y"),
        pytest.param(GLORY_BE_V, id="V"),
        pytest.param(GLORY_BE_MIXED_V_W, id="mixed-V-W"),
    ],
)
def test_wuzsu_glory_be_spellings(variant: str) -> None:
    assert _wuzsu_ipa(variant) == _wuzsu_ipa(GLORY_BE_ORIGINAL)
