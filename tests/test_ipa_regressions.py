import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))


from main import (
    YamlConfiguration,
    load_conlang_configuration,
    validate_phonological_configuration,
    tokenize_input_text,
    convert_graphemes_to_phonemes
)


def generate_ipa_representation(
    *,
    language_name: str,
    input_text: str
) -> str:
    """Generate the IPA representation of an input text."""

    "1. Load the phonological configuration"
    consonant_configuration: YamlConfiguration
    vowel_configuration: YamlConfiguration
    prosody_configuration: YamlConfiguration

    (
        consonant_configuration,
        vowel_configuration,
        prosody_configuration
    ) = load_conlang_configuration(
        language_name=language_name
    )

    "2. Validate the phonological configuration"
    validate_phonological_configuration(
        consonant_configuration=consonant_configuration,
        vowel_configuration=vowel_configuration,
        prosody_configuration=prosody_configuration
    )

    "3. Tokenize the input text"
    tokenized_input_text: list[str] = tokenize_input_text(
        input_text=input_text,
        consonant_configuration=consonant_configuration,
        vowel_configuration=vowel_configuration
    )

    "4. Convert graphemes to phonemes"
    phonemic_representation: list[str] = convert_graphemes_to_phonemes(
        tokenized_input_text=tokenized_input_text,
        consonant_configuration=consonant_configuration,
        vowel_configuration=vowel_configuration
    )

    "5. Return the IPA representation"
    return "".join(phonemic_representation)


def test_wuzsu_lords_prayer() -> None:
    """Verify the IPA transcription of the Lord's Prayer."""

    input_text: str = (
        "GYĒH FÜŰZS ØS SWÜÓ. "
        "ŰSZGÚ DZÓH SZØB. "
        "ĀSØLY DZÓH TYÚĀG. "
        "ÓB DZÓH LYÚL SZÚ DZSÓX LYŰ ØS SWÜÓ. "
        "DØÓ ÓGYĒG ĒTYĒ GYĒH KTYÚ RÓXĒM. "
        "KØTY ĀTYÚLY ÓGYĒG GYĒH CSÓÓWĒM. "
        "LYŰ GYĒ TYÚLY ØZĒM CSØF GYĒCSÚTY. "
        "KØTY ZÓF ĀŰZS GYĒM ØSÓ LYŰL. "
        "ÚZ ĀCŰB GYĒM TYÜØ BØH."
    )

    expected_ipa_representation: str = (
        "ɟeːh fyyːʒ øːʃ ʃvyoː. "
        "yːsɡuː d͡zoːh søːb. "
        "aːʃøːj d͡zoːh cuːaːɡ. "
        "oːb d͡zoːh juːl suː d͡ʒoːks jyː øːʃ ʃvyoː. "
        "d̪øːoː oːɟeːɡ eːceː ɟeːh kcuː roːkseːm. "
        "køːc aːcuːj oːɟeːɡ ɟeːh t͡ʃoːoːveːm. "
        "jyː ɟeː cuːj øːzeːm t͡ʃøːf ɟeːt͡ʃuːc. "
        "køːc zoːf aːyːʒ ɟeːm øːʃoː jyːl. "
        "uːz aːt͡syːb ɟeːm cyøː bøːh."
    )

    actual_ipa_representation: str = generate_ipa_representation(
        language_name="WŰZSŰ",
        input_text=input_text
    )

    assert actual_ipa_representation == expected_ipa_representation


def test_wuzsu_hail_mary() -> None:
    """Verify the IPA transcription of the Hail Mary."""

    input_text: str = (
        "ŰDZÚ MĀRĀ, GYØSZÚ HÜØDZ, "
        "HØGYĀ ÓW DZÓXŰB. "
        "DZÓ ÓW SĒHÓ ØS SZÚ ØLYØP, "
        "KØTY ŰBLĒX GYØ DZÓH ÓSÚ ÓW SĒHÓ, JĒSÚS. "
        "SZÚD MĀRĀ, SĒT GYØ HØGYĀ, "
        "ĀHĀTYĒ GYĒLYÓD CSØWØD, "
        "BØTY, KØTY SZÚ ÚSĒM GYØ GYĒH ÓDŰ. ĀMĒN."
    )

    expected_ipa_representation: str = (
        "yːd͡zuː maːraː, ɟøːsuː hyøːd͡z, "
        "høːɟaː oːv d͡zoːksyːb. "
        "d͡zoː oːv ʃeːhoː øːʃ suː øːjøːp, "
        "køːc yːbleːks ɟøː d͡zoːh oːʃuː oːv ʃeːhoː, jeːʃuːʃ. "
        "suːd̪ maːraː, ʃeːt̪ ɟøː høːɟaː, "
        "aːhaːceː ɟeːjoːd̪ t͡ʃøːvøːd̪, "
        "bøːc, køːc suː uːʃeːm ɟøː ɟeːh oːd̪yː. aːmeːn."
    )

    actual_ipa_representation: str = generate_ipa_representation(
        language_name="WŰZSŰ",
        input_text=input_text
    )

    assert actual_ipa_representation == expected_ipa_representation