"""Test for grapheme rejections for Esperanto and WŰZSŰ."""

import sys
from pathlib import Path
from typing import cast
from unicodedata import name, normalize

import pytest

PROJECT_DIRECTORY = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_DIRECTORY))

from exceptions import UnknownGraphemeException
from main import YamlConfiguration, load_yaml_configuration, tokenize_input_text


@pytest.fixture(scope="module")
def candidate_letters() -> tuple[str, ...]:
    """Sample all cased characters and Cyrillic letters, including uncased ones."""
    return tuple(
        letter
        for letter in map(chr, range(sys.maxunicode + 1))
        if letter.islower()
        or letter.isupper()
        or letter.istitle()
        or (letter.isalpha() and "CYRILLIC" in name(letter, ""))
    )


def _assert_rejected(letter: str, inventory: dict[str, YamlConfiguration]) -> None:
    """Keep the offending letter visible in the pytest traceback."""
    with pytest.raises(UnknownGraphemeException):
        tokenize_input_text(input_text=letter, **inventory)


@pytest.mark.parametrize(
    "language_name",
    [
        pytest.param("Esperanto", id="esperanto"),
        pytest.param("WŰZSŰ", id="wuzsu"),
    ],
)
def test_tokenizer_rejects_unregistered_letters(
    language_name: str, candidate_letters: tuple[str, ...]
) -> None:
    directory = PROJECT_DIRECTORY / "conlangs" / language_name
    consonants = load_yaml_configuration(
        configuration_file_path=directory / "consonants.yaml"
    )
    vowels = load_yaml_configuration(configuration_file_path=directory / "vowels.yaml")
    inventory = {"consonant_configuration": consonants, "vowel_configuration": vowels}

    registered = {
        normalize("NFC", grapheme)
        for group in (consonants["consonants"], vowels["vowels"])
        for definition in cast(list[YamlConfiguration], group)
        for grapheme in cast(list[str], definition["graphemes"])
    }

    # Pass the original letter to the tokenizer, including canonical variants.
    for letter in candidate_letters:
        normalized = normalize("NFC", letter)
        if normalized in registered:
            assert tokenize_input_text(input_text=letter, **inventory) == [normalized]
        else:
            _assert_rejected(letter, inventory)
