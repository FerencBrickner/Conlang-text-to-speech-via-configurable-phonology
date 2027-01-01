"""NFC and NFD must produce the same WŰZSŰ tokens and IPA phonemes."""

import sys
from pathlib import Path
from unicodedata import normalize

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1]))

from main import (
    YamlConfiguration,
    convert_graphemes_to_phonemes,
    load_conlang_configuration,
    tokenize_input_text,
)

LORDS_PRAYER: str = (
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

HAIL_MARY: str = (
    "ŰDZÚ MĀRĀ, GYØSZÚ HÜØDZ,\n"
    "HØGYĀ ÓW DZÓXŰB.\n"
    "DZÓ ÓW SĒHÓ ØS SZÚ ØLYØP,\n"
    "KØTY ŰBLĒX GYØ DZÓH ÓSÚ ÓW SĒHÓ, JĒSÚS.\n"
    "SZÚD MĀRĀ, SĒT GYØ HØGYĀ,\n"
    "ĀHĀTYĒ GYĒLYÓD CSØWØD,\n"
    "BØTY, KØTY SZÚ ÚSĒM GYØ GYĒH ÓDŰ. ĀMĒN."
)

GLORY_BE: str = (
    "ÓB ŰBLĀ Ø FÜŰZS,\n"
    "KØTY Ø GYŰST,\n"
    "KØTY Ø SZÚD SĒH,\n"
    "LYŰ ÓWÓ SZÚ CŰĀB TYŰ,\n"
    "ÓW BØTY, KØTY CÚF SÚS CSØRĒ,\n"
    "CÓÓNZ HĀBĒGYØ ZÜZ. ĀMĒN."
)


@pytest.fixture(scope="module")
def wuzsu_inventory() -> dict[str, YamlConfiguration]:
    consonants, vowels, _ = load_conlang_configuration(language_name="WŰZSŰ")
    return {"consonant_configuration": consonants, "vowel_configuration": vowels}


@pytest.fixture(
    params=[
        pytest.param(LORDS_PRAYER, id="lords-prayer"),
        pytest.param(HAIL_MARY, id="hail-mary"),
        pytest.param(GLORY_BE, id="glory-be"),
    ]
)
def prayer_forms(request: pytest.FixtureRequest) -> tuple[str, str]:
    nfc_text = normalize("NFC", request.param)
    nfd_text = normalize("NFD", request.param)
    assert nfc_text != nfd_text, "The prayer must exercise Unicode normalization."
    return nfc_text, nfd_text


def test_wuzsu_nfc_nfd_tokenization(
    prayer_forms: tuple[str, str],
    wuzsu_inventory: dict[str, YamlConfiguration],
) -> None:
    nfc_text, nfd_text = prayer_forms
    nfc_tokens = tokenize_input_text(input_text=nfc_text, **wuzsu_inventory)
    nfd_tokens = tokenize_input_text(input_text=nfd_text, **wuzsu_inventory)

    assert nfc_tokens == nfd_tokens


def test_wuzsu_nfc_nfd_ipa(
    prayer_forms: tuple[str, str],
    wuzsu_inventory: dict[str, YamlConfiguration],
) -> None:
    """Compare the full IPA sequences, including phoneme boundaries."""

    def ipa_phonemes(input_text: str) -> list[str]:
        tokens = tokenize_input_text(input_text=input_text, **wuzsu_inventory)
        return convert_graphemes_to_phonemes(
            tokenized_input_text=tokens, **wuzsu_inventory
        )

    nfc_text, nfd_text = prayer_forms
    assert ipa_phonemes(nfc_text) == ipa_phonemes(nfd_text)
