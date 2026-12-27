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


def test_wuzsu_glory_be() -> None:
    """Verify the IPA transcription of the Glory Be in WŰZSŰ."""

    input_text: str = (
        "ÓB ŰBLĀ Ø FÜŰZS, "
        "KØTY Ø GYŰST, "
        "KØTY Ø SZÚD SĒH, "
        "LYŰ ÓWÓ SZÚ CŰĀB TYŰ, "
        "ÓW BØTY, KØTY CÚF SÚS CSØRĒ, "
        "CÓÓNZ HĀBĒGYØ ZÜZ. ĀMĒN."
    )

    expected_ipa_representation: str = (
        "oːb yːblaː øː fyyːʒ, "
        "køːc øː ɟyːʃt̪, "
        "køːc øː suːd̪ ʃeːh, "
        "jyː oːvoː suː t͡syːaːb cyː, "
        "oːv bøːc, køːc t͡suːf ʃuːʃ t͡ʃøːreː, "
        "t͡soːoːnz haːbeːɟøː zyz. aːmeːn."
    )

    actual_ipa_representation: str = generate_ipa_representation(
        language_name="WŰZSŰ",
        input_text=input_text
    )

    assert actual_ipa_representation == expected_ipa_representation


def test_esperanto_lords_prayer() -> None:
    """Verify the IPA transcription of the Lord's Prayer in Esperanto."""

    input_text: str = (
        "Patro nia, kiu estas en la ĉielo, "
        "sanktigata estu Via nomo. "
        "Venu Via regno. "
        "Fariĝu Via volo, "
        "kiel en la ĉielo, tiel ankaŭ sur la tero. "
        "Nian panon ĉiutagan donu al ni hodiaŭ. "
        "Kaj pardonu al ni niajn ŝuldojn, "
        "kiel ankaŭ ni pardonas al niaj ŝuldantoj. "
        "Kaj ne konduku nin en tenton, "
        "sed liberigu nin de la malbono. "
        "Amen."
    )

    expected_ipa_representation: str = (
        "patro nia, kiu estas en la t͡ʃielo, "
        "sanktiɡata estu via nomo. "
        "venu via reɡno. "
        "farid͡ʒu via volo, "
        "kiel en la t͡ʃielo, tiel ankaw sur la tero. "
        "nian panon t͡ʃiutaɡan donu al ni hodiaw. "
        "kaj pardonu al ni niajn ʃuldojn, "
        "kiel ankaw ni pardonas al niaj ʃuldantoj. "
        "kaj ne konduku nin en tenton, "
        "sed liberiɡu nin de la malbono. "
        "amen."
    )

    actual_ipa_representation: str = generate_ipa_representation(
        language_name="Esperanto",
        input_text=input_text
    )

    assert actual_ipa_representation == expected_ipa_representation


def test_esperanto_hail_mary() -> None:
    """Verify the IPA transcription of the Hail Mary in Esperanto."""

    input_text: str = (
        "Saluton, Maria, gracoplena. "
        "La Sinjoro estas kun vi. "
        "Benata vi estas inter la virinoj, "
        "kaj benata estas la frukto de via sino, Jesuo. "
        "Sankta Maria, Dipatrino, "
        "preĝu por ni pekuloj "
        "nun kaj en la horo de nia morto. "
        "Amen."
    )

    expected_ipa_representation: str = (
        "saluton, maria, ɡrat͡soplena. "
        "la sinjoro estas kun vi. "
        "benata vi estas inter la virinoj, "
        "kaj benata estas la frukto de via sino, jesuo. "
        "sankta maria, dipatrino, "
        "pred͡ʒu por ni pekuloj "
        "nun kaj en la horo de nia morto. "
        "amen."
    )

    actual_ipa_representation: str = generate_ipa_representation(
        language_name="Esperanto",
        input_text=input_text
    )

    assert actual_ipa_representation == expected_ipa_representation
