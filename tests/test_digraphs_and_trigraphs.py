"""Verify that each WŰZSŰ digraph and trigraph represents one IPA phoneme."""

import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1]))

from main import (
    YamlConfiguration,
    convert_graphemes_to_phonemes,
    load_conlang_configuration,
    tokenize_input_text,
)


@pytest.fixture(scope="module")
def wuzsu_inventory() -> dict[str, YamlConfiguration]:
    consonants, vowels, _ = load_conlang_configuration(language_name="WŰZSŰ")
    return {"consonant_configuration": consonants, "vowel_configuration": vowels}


@pytest.mark.parametrize(
    "grapheme, expected_phoneme",
    [
        pytest.param("CS", "t͡ʃ", id="CS"),
        pytest.param("DZ", "d͡z", id="DZ"),
        pytest.param("DZS", "d͡ʒ", id="DZS"),
        pytest.param("GY", "ɟ", id="GY"),
        pytest.param("LY", "j", id="LY"),
        pytest.param("NY", "ɲ", id="NY"),
        pytest.param("SZ", "s", id="SZ"),
        pytest.param("TY", "c", id="TY"),
        pytest.param("ZS", "ʒ", id="ZS"),
    ],
)
def test_wuzsu_digraph_or_trigraph_is_one_phoneme(
    wuzsu_inventory: dict[str, YamlConfiguration],
    grapheme: str,
    expected_phoneme: str,
) -> None:
    tokens = tokenize_input_text(input_text=grapheme, **wuzsu_inventory)
    assert tokens == [grapheme]

    phonemes = convert_graphemes_to_phonemes(
        tokenized_input_text=tokens, **wuzsu_inventory
    )
    # Joining the IPA strings would hide a split inside an affricate.
    assert phonemes == [expected_phoneme]


@pytest.mark.parametrize(
    "input_text, expected_tokens, expected_phonemes",
    [
        # Standard WŰZSŰ words
        pytest.param("DZÓH", ["DZ", "Ó", "H"], ["d͡z", "oː", "h"], id="initial-DZ"),
        pytest.param("ŰDZÚ", ["Ű", "DZ", "Ú"], ["yː", "d͡z", "uː"], id="medial-DZ"),
        pytest.param(
            "HÜØDZ", ["H", "Ü", "Ø", "DZ"], ["h", "y", "øː", "d͡z"], id="final-DZ"
        ),
        pytest.param(
            "DZSÓX", ["DZS", "Ó", "X"], ["d͡ʒ", "oː", "k", "s"], id="DZS-and-X"
        ),
        # Adjacent affricates must retain their individual boundaries.
        pytest.param("DZDZ", ["DZ", "DZ"], ["d͡z", "d͡z"], id="repeated-DZ"),
        pytest.param("DZSDZS", ["DZS", "DZS"], ["d͡ʒ", "d͡ʒ"], id="repeated-DZS"),
        pytest.param("DZDZS", ["DZ", "DZS"], ["d͡z", "d͡ʒ"], id="DZ-then-DZS"),
        pytest.param("DZSDZ", ["DZS", "DZ"], ["d͡ʒ", "d͡z"], id="DZS-then-DZ"),
        # A space prevents either sequence from becoming DZS.
        pytest.param("DZ S", ["DZ", " ", "S"], ["d͡z", " ", "ʃ"], id="DZ-space-S"),
        pytest.param("D ZS", ["D", " ", "ZS"], ["d̪", " ", "ʒ"], id="D-space-ZS"),
    ],
)
def test_wuzsu_dz_and_dzs_in_context(
    wuzsu_inventory: dict[str, YamlConfiguration],
    input_text: str,
    expected_tokens: list[str],
    expected_phonemes: list[str],
) -> None:
    tokens = tokenize_input_text(input_text=input_text, **wuzsu_inventory)
    assert tokens == expected_tokens

    phonemes = convert_graphemes_to_phonemes(
        tokenized_input_text=tokens, **wuzsu_inventory
    )
    assert phonemes == expected_phonemes
