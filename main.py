from argparse import ArgumentParser, Namespace
from collections.abc import Iterator
from contextlib import contextmanager
import logging
from pathlib import Path
from typing import cast
from unicodedata import category, normalize
import yaml
import wave
from exceptions import (
    DuplicateGraphemeDefinitionException,
    EmptyAudioSamplesException,
    InvalidAudioSampleLengthException,
    InvalidGraphemeCollectionException,
    InvalidGraphemeException,
    InvalidIPARepresentationException,
    InvalidPhonemeDefinitionException,
    InvalidPhonologicalInventoryException,
    InvalidProsodyDefinitionException,
    InvalidSampleRateException,
    InvalidSyllableStructureException,
    UnknownGraphemeException
)
from tts_backends import (
    DEFAULT_SPEECH_SYNTHESIS_BACKEND,
    SPEECH_SYNTHESIS_BACKENDS
)
from tts_backends.base import SpeechSynthesisBackend, YamlConfiguration


@contextmanager
def log_step(*, step_description: str) -> Iterator[None]:
    logging.info("Starting: %s", step_description)

    try:
        yield

    except Exception:
        logging.exception("Terminated prematurely: %s", step_description)
        raise

    else:
        logging.info("Completed: %s", step_description)


def parse_command_line_arguments() -> tuple[str, Path, str]:
    argument_parser: ArgumentParser = ArgumentParser(
        description="Read constructed languages aloud."
    )

    argument_parser.add_argument(
        "--language",
        type=str,
        required=True,
        help="Name of the constructed language."
    )

    argument_parser.add_argument(
        "--input",
        dest="input_file",
        type=Path,
        required=True,
        help="Name or path of the input text file."
    )

    argument_parser.add_argument(
        "--backend",
        type=str,
        choices=tuple(SPEECH_SYNTHESIS_BACKENDS),
        default=DEFAULT_SPEECH_SYNTHESIS_BACKEND,
        help=f"Speech synthesis backend (default: {DEFAULT_SPEECH_SYNTHESIS_BACKEND})."
    )

    arguments: Namespace = argument_parser.parse_args()

    return arguments.language, arguments.input_file, arguments.backend


def configure_logging(*, level=logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(message)s"
    )


def load_yaml_configuration(
    *,
    configuration_file_path: Path
) -> YamlConfiguration:
    """Load YAML configuration"""
    "Read and parse the YAML file"
    loaded_configuration: object = yaml.safe_load(
        configuration_file_path.read_text(encoding="utf-8")
    )

    "Validate the top-level structure"
    if not isinstance(loaded_configuration, dict):
        raise ValueError(
            f"Expected a YAML mapping in {configuration_file_path}"
        )

    return loaded_configuration


def load_conlang_configuration(
    *,
    language_name: str
) -> tuple[YamlConfiguration, YamlConfiguration, YamlConfiguration]:
    """Load conlang configuration"""
    "Determine the selected conlang's directory"
    project_directory: Path = Path(__file__).resolve().parent
    conlang_directory: Path = project_directory / "conlangs" / language_name

    "Load the consonant configuration"
    consonant_configuration: YamlConfiguration = load_yaml_configuration(
        configuration_file_path=conlang_directory / "consonants.yaml"
    )

    "Load the vowel configuration"
    vowel_configuration: YamlConfiguration = load_yaml_configuration(
        configuration_file_path=conlang_directory / "vowels.yaml"
    )

    "Load the prosody configuration"
    prosody_configuration: YamlConfiguration = load_yaml_configuration(
        configuration_file_path=conlang_directory / "prosody.yaml"
    )

    "Return the loaded configurations"
    return (
        consonant_configuration,
        vowel_configuration,
        prosody_configuration
    )


def validate_phonological_configuration(
    *,
    consonant_configuration: YamlConfiguration,
    vowel_configuration: YamlConfiguration,
    prosody_configuration: YamlConfiguration
) -> None:
    """Validate the phonological configuration"""
    "Initialize a shared grapheme registry"
    registered_graphemes: set[str] = set()

    phonological_inventories: dict[str, YamlConfiguration] = {
        "consonants": consonant_configuration,
        "vowels": vowel_configuration
    }

    "Validate the consonant and vowel inventories"
    for inventory_name, inventory_configuration in phonological_inventories.items():

        phoneme_definitions: object = inventory_configuration.get(inventory_name)

        if not isinstance(phoneme_definitions, list):
            raise InvalidPhonologicalInventoryException(
                f"Invalid {inventory_name} inventory."
            )

        "Validate individual phoneme definitions"
        for phoneme_definition in phoneme_definitions:

            if not isinstance(phoneme_definition, dict):
                raise InvalidPhonemeDefinitionException(
                    f"Invalid phoneme definition: {phoneme_definition}"
                )

            graphemes: object = phoneme_definition.get("graphemes")
            ipa_representation: object = phoneme_definition.get("ipa")

            "Validate the IPA representation"
            if not isinstance(ipa_representation, str) or not ipa_representation.strip():
                raise InvalidIPARepresentationException(
                    f"Invalid IPA representation: {ipa_representation}"
                )

            "Validate the grapheme collection"
            if not isinstance(graphemes, list) or not graphemes:
                raise InvalidGraphemeCollectionException(
                    f"Invalid grapheme collection: {graphemes}"
                )

            "Validate and register individual graphemes"
            for grapheme in graphemes:

                if not isinstance(grapheme, str) or not grapheme.strip():
                    raise InvalidGraphemeException(
                        f"Invalid grapheme: {grapheme}"
                    )

                if grapheme in registered_graphemes:
                    raise DuplicateGraphemeDefinitionException(
                        f"Duplicate grapheme definition: {grapheme}"
                    )

                registered_graphemes.add(grapheme)

    "Validate the prosodic configuration"
    prosody_definition: object = prosody_configuration.get("prosody")

    if not isinstance(prosody_definition, dict):
        raise InvalidProsodyDefinitionException(
            "Invalid prosody definition."
        )

    "Validate the syllable structure"
    syllable_structure: object = prosody_definition.get("syllable_structure")

    if not isinstance(syllable_structure, dict):
        raise InvalidSyllableStructureException(
            "Invalid syllable structure."
        )


def tokenize_input_text(
    *,
    input_text: str,
    consonant_configuration: YamlConfiguration,
    vowel_configuration: YamlConfiguration
) -> list[str]:
    """Tokenize the input text"""
    "Extract all phoneme definitions"
    phoneme_definitions: list[YamlConfiguration] = (
        cast(list[YamlConfiguration], consonant_configuration["consonants"])
        + cast(list[YamlConfiguration], vowel_configuration["vowels"])
    )

    "Collect all registered graphemes"
    registered_graphemes: list[str] = [
        normalize("NFC", grapheme)
        for phoneme_definition in phoneme_definitions
        for grapheme in cast(list[str], phoneme_definition["graphemes"])
    ]

    "Prioritize longer graphemes"
    registered_graphemes.sort(key=len, reverse=True)

    "Normalize the input text and initialize tokenization"
    normalized_input_text: str = normalize("NFC", input_text)
    tokenized_input_text: list[str] = []
    current_position: int = 0

    "Tokenize the input text using longest-match recognition"
    while current_position < len(normalized_input_text):

        matching_grapheme: str | None = next(
            (
                grapheme
                for grapheme in registered_graphemes
                if normalized_input_text.startswith(grapheme, current_position)
            ),
            None
        )

        "Register the recognized grapheme"
        if matching_grapheme is not None:
            tokenized_input_text.append(matching_grapheme)
            current_position += len(matching_grapheme)
            continue

        "Preserve whitespace and punctuation"
        current_character: str = normalized_input_text[current_position]

        if current_character.isspace() or category(current_character).startswith("P"):
            tokenized_input_text.append(current_character)
            current_position += 1
            continue

        "Reject unrecognized characters"
        raise UnknownGraphemeException(
            f"Unknown grapheme {current_character!r} "
            f"at position {current_position}."
        )

    "Return the tokenized input text"
    return tokenized_input_text


def convert_graphemes_to_phonemes(
    *,
    tokenized_input_text: list[str],
    consonant_configuration: YamlConfiguration,
    vowel_configuration: YamlConfiguration
) -> list[str]:
    """Convert graphemes to phonemes"""
    "Extract all phoneme definitions"
    phoneme_definitions: list[YamlConfiguration] = (
        cast(list[YamlConfiguration], consonant_configuration["consonants"])
        + cast(list[YamlConfiguration], vowel_configuration["vowels"])
    )

    "Construct the grapheme-to-phoneme mapping"
    grapheme_to_phoneme_mapping: dict[str, list[str]] = {}

    for phoneme_definition in phoneme_definitions:

        graphemes: list[str] = cast(list[str], phoneme_definition["graphemes"])
        ipa_representation: str = cast(str, phoneme_definition["ipa"])

        "Recognize phonemes and phoneme clusters"
        phonemic_components: list[str] = cast(
            list[str],
            phoneme_definition.get("components", [ipa_representation])
        )

        "Register all corresponding graphemes"
        for grapheme in graphemes:
            normalized_grapheme: str = normalize("NFC", grapheme)
            grapheme_to_phoneme_mapping[normalized_grapheme] = phonemic_components

    "Initialize the phonemic representation"
    phonemic_representation: list[str] = []

    "Convert individual graphemes to phonemes"
    for token in tokenized_input_text:

        if token in grapheme_to_phoneme_mapping:
            phonemic_representation.extend(
                grapheme_to_phoneme_mapping[token]
            )

        elif token.isspace() or (
            len(token) == 1 and category(token).startswith("P")
        ):
            phonemic_representation.append(token)

        else:
            raise UnknownGraphemeException(
                f"Unknown grapheme: {token!r}"
            )

    "Return the phonemic representation"
    return phonemic_representation


def generate_wav_file(
    sample_rate: int,
    audio_samples: bytes,
    output_file_path: Path
) -> None:
    """Generate wav file"""
    "Define the audio format"
    number_of_channels: int = 1
    sample_width_in_bytes: int = 2

    "Validate the sample rate"
    if sample_rate <= 0:
        raise InvalidSampleRateException(
            f"Invalid sample rate: {sample_rate} Hz"
        )

    "Validate the audio samples"
    if not audio_samples:
        raise EmptyAudioSamplesException(
            "No audio samples were generated."
        )

    "Validate the sample alignment"
    if len(audio_samples) % sample_width_in_bytes != 0:
        raise InvalidAudioSampleLengthException(
            f"Invalid audio sample length: {len(audio_samples)} bytes"
        )

    "Create the WAV file"
    with wave.open(str(output_file_path), "wb") as wav_file:

        "Configure the audio format"
        wav_file.setnchannels(number_of_channels)
        wav_file.setsampwidth(sample_width_in_bytes)
        wav_file.setframerate(sample_rate)

        "Write the audio samples"
        wav_file.writeframes(audio_samples)


def main() -> None:

    configure_logging()

    with log_step(step_description="1. Parsing command-line arguments"):
        language_name: str
        input_file: Path
        backend_name: str

        language_name, input_file, backend_name = parse_command_line_arguments()

    with log_step(step_description="2. Loading conlang configuration"):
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

    with log_step(step_description="3. Validating phonological configuration"):
        validate_phonological_configuration(
            consonant_configuration=consonant_configuration,
            vowel_configuration=vowel_configuration,
            prosody_configuration=prosody_configuration
        )

    with log_step(step_description="4. Reading the input text"):
        project_directory: Path = Path(__file__).resolve().parent
        samples_directory: Path = (
            project_directory / "conlangs" / language_name / "samples"
        )

        input_file_path: Path = (
            samples_directory / input_file
            if input_file.parent == Path(".")
            else input_file.resolve()
        )

        input_text: str = input_file_path.read_text(encoding="utf-8-sig")

    with log_step(step_description="5. Tokenizing the input text"):
        tokenized_input_text: list[str] = tokenize_input_text(
            input_text=input_text,
            consonant_configuration=consonant_configuration,
            vowel_configuration=vowel_configuration
        )

    with log_step(step_description="6. Converting graphemes to phonemes"):
        phonemic_representation: list[str] = convert_graphemes_to_phonemes(
            tokenized_input_text=tokenized_input_text,
            consonant_configuration=consonant_configuration,
            vowel_configuration=vowel_configuration
        )

    with log_step(step_description=f"7. Synthesizing speech with {backend_name}"):

        logging.info(
            "Phonemic representation: %r",
            phonemic_representation
        )

        "Select the speech synthesis backend"
        speech_synthesis_backend: SpeechSynthesisBackend = (
            SPEECH_SYNTHESIS_BACKENDS[backend_name]
        )

        sample_rate: int
        audio_samples: bytes

        "Execute the selected speech synthesis backend"
        sample_rate, audio_samples = speech_synthesis_backend.synthesize(
            phonemic_representation=phonemic_representation,
            vowel_configuration=vowel_configuration,
            consonant_configuration=consonant_configuration,
            prosody_configuration=prosody_configuration,
            project_directory=project_directory
        )

    with log_step(step_description="8. Generating the WAV file"):
        output_file_path: Path = input_file_path.with_name(
            f"{input_file_path.stem}_{backend_name}.wav"
        )

        generate_wav_file(
            sample_rate=sample_rate,
            audio_samples=audio_samples,
            output_file_path=output_file_path
        )

    logging.info("Generated WAV file: %s", output_file_path)


if __name__ == "__main__":
    main()
