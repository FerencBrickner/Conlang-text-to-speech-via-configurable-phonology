from argparse import ArgumentParser, Namespace
from collections.abc import Iterator
from contextlib import contextmanager
import logging
from pathlib import Path
from typing import TypeAlias
from typing import cast
from unicodedata import category, normalize
import ctypes
import os
import espeakng_loader
import yaml
import wave
from typing import Final
from exceptions import *
import json
from piper_tts import PiperVoice, SynthesisConfig
import re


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


def parse_command_line_arguments() -> tuple[str, Path]:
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

    arguments: Namespace = argument_parser.parse_args()

    return arguments.language, arguments.input_file


def configure_logging(*, level=logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(message)s"
    )


YamlConfiguration: TypeAlias = dict[str, object]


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


def convert_phonemes_to_piper_notation(
    *,
    phonemic_representation: list[str],
    vowel_configuration: YamlConfiguration,
    prosody_configuration: YamlConfiguration
) -> str:

    "Extract the vowel inventory"
    vowel_definitions: list[YamlConfiguration] = cast(
        list[YamlConfiguration],
        vowel_configuration["vowels"]
    )

    vowel_ipa_representations: set[str] = {
        cast(str, vowel_definition["ipa"])
        for vowel_definition in vowel_definitions
    }

    "Determine whether initial stress is required"
    prosody_definition: YamlConfiguration = cast(
        YamlConfiguration,
        prosody_configuration["prosody"]
    )

    initial_stress: bool = (
        prosody_definition.get("lexical_stress") == "initial"
    )

    "Initialize the Piper-specific representation"
    piper_phonemes: list[str] = []
    first_vowel_encountered: bool = False

    "Convert individual phonemes"
    for phoneme in phonemic_representation:

        "Recognize word boundaries"
        if phoneme.isspace() or (
            len(phoneme) == 1 and category(phoneme).startswith("P")
        ):
            piper_phonemes.append(phoneme)
            first_vowel_encountered = False
            continue

        "Apply initial lexical stress"
        if phoneme in vowel_ipa_representations:
            if initial_stress and not first_vowel_encountered:
                piper_phonemes.append("ˈ")

            first_vowel_encountered = True

        "Apply backend-specific phoneme adaptations"
        piper_phonemes.append(
            PIPER_HUNGARIAN_IPA_ADAPTATIONS.get(phoneme, phoneme)
        )

    "Normalize the phonemic representation and whitespace"
    normalized_phonemic_representation: str = normalize(
        "NFD",
        "".join(piper_phonemes)
    )

    return " ".join(normalized_phonemic_representation.split())


def convert_phonemes_to_espeak_ng_notation(
    *,
    phonemic_representation: list[str]
) -> str:
    """Convert phonemes to espeak ng notation"""
    "Initialize the backend-specific representation"
    espeak_text_parts: list[str] = []
    current_phoneme_word: list[str] = []

    "Convert individual phonemes"
    for phoneme in phonemic_representation:

        if phoneme in IPA_TO_ESPEAK_NG_HUNGARIAN:
            current_phoneme_word.append(
                IPA_TO_ESPEAK_NG_HUNGARIAN[phoneme]
            )

        elif phoneme.isspace() or (
            len(phoneme) == 1 and category(phoneme).startswith("P")
        ):
            "Finalize the current word and preserve punctuation"
            if current_phoneme_word:
                espeak_text_parts.append(
                    "[[" + "|".join(current_phoneme_word) + "]]"
                )
                current_phoneme_word.clear()

            espeak_text_parts.append(phoneme)

        else:
            raise UnsupportedESpeakNGPhonemeException(
                f"Unsupported phoneme: {phoneme!r}"
            )

    "Finalize the last word"
    if current_phoneme_word:
        espeak_text_parts.append(
            "[[" + "|".join(current_phoneme_word) + "]]"
        )

    "Return the backend-specific representation"
    return "".join(espeak_text_parts)


def synthesize_phonemic_representation_with_piper(
    *,
    piper_phoneme_text: str,
    voice_model_path: Path,
    prosody_configuration: YamlConfiguration
) -> tuple[int, bytes]:
    """Synthesize the phonemic representation"""
    "Extract the prosodic configuration"
    prosody_definition: YamlConfiguration = cast(
        YamlConfiguration,
        prosody_configuration["prosody"]
    )

    speech_duration_multiplier: float = cast(
        float,
        prosody_definition.get("speech_duration_multiplier", 1.0)
    )

    pause_durations: dict[str, int] = cast(
        dict[str, int],
        prosody_definition["pauses_ms"]
    )

    "Configure neural speech synthesis"
    synthesis_configuration: SynthesisConfig = SynthesisConfig(
        length_scale=speech_duration_multiplier
    )

    "Validate the existence of the model"
    if not voice_model_path.is_file():
        raise MissingPiperVoiceModelException(
            f"Missing Piper voice model: {voice_model_path}"
        )

    "Load the model's phoneme configuration"
    model_configuration_path: Path = voice_model_path.with_suffix(
        ".onnx.json"
    )

    model_configuration: dict[str, object] = json.loads(
        model_configuration_path.read_text(encoding="utf-8")
    )

    "Extract the supported phoneme symbols"
    phoneme_id_mapping: dict[str, list[int]] = cast(
        dict[str, list[int]],
        model_configuration["phoneme_id_map"]
    )

    phoneme_counts: dict[str, int] = cast(
        dict[str, int],
        model_configuration.get("phoneme_counts", {})
    )

    "Validate phoneme compatibility"
    unsupported_phonemes: set[str] = {
        phoneme
        for phoneme in piper_phoneme_text
        if phoneme not in phoneme_id_mapping
        or (
            phoneme_counts
            and phoneme_counts.get(phoneme, 0) == 0
        )
    }

    if unsupported_phonemes:
        raise UnsupportedPiperPhonemeException(
            f"Unsupported Piper phoneme symbols: {unsupported_phonemes}"
        )

    "Load the neural voice model"
    piper_voice: PiperVoice = PiperVoice.load(str(voice_model_path))

    "Initialize audio sample collection"
    audio_chunks: list[bytes] = []
    sample_rate: int | None = None

    "Define punctuation-to-pause mappings"
    punctuation_to_pause_mapping: dict[str, str] = {
        ",": "comma",
        ".": "full_stop",
        "?": "question_mark",
        "!": "exclamation_mark"
    }

    "Split the phonemic representation at punctuation boundaries"
    speech_segments: list[str] = re.split(
        r"(?<=[,.?!])",
        piper_phoneme_text
    )

    "Generate speech segments with configurable pauses"
    for speech_segment in speech_segments:

        speech_segment = speech_segment.strip()

        if not speech_segment:
            continue

        "Synthesize the current speech segment"
        for audio_chunk in piper_voice.synthesize(
            f"[[{speech_segment}]]",
            syn_config=synthesis_configuration
        ):

            if audio_chunk.sample_width != 2 or audio_chunk.sample_channels != 1:
                raise InvalidPiperAudioFormatException(
                    "Expected 16-bit mono PCM audio."
                )

            sample_rate = audio_chunk.sample_rate
            audio_chunks.append(audio_chunk.audio_int16_bytes)

        "Determine the configured pause duration"
        pause_type: str | None = punctuation_to_pause_mapping.get(
            speech_segment[-1]
        )

        if pause_type is not None and sample_rate is not None:

            pause_duration_ms: int = pause_durations.get(pause_type, 0)

            "Generate and append silent audio samples"
            silent_sample_count: int = round(
                sample_rate * pause_duration_ms / 1000
            )

            audio_chunks.append(b"\x00\x00" * silent_sample_count)

    "Validate the generated audio"
    if sample_rate is None or not any(audio_chunks):
        raise EmptyAudioSamplesException(
            "Piper did not generate any audio."
        )

    "Return the sample rate and audio samples"
    return sample_rate, b"".join(audio_chunks)


def synthesize_phonemic_representation(
    phonemic_representation: list[str]
) -> tuple[int, bytes]:
    """Synthesize the phonemic representation"""
    "Convert the phonemic representation to eSpeak NG notation"
    espeak_text: str = convert_phonemes_to_espeak_ng_notation(
        phonemic_representation=phonemic_representation
    )

    encoded_espeak_text: bytes = espeak_text.encode("utf-8")

    "Load the native speech synthesis library"
    espeak_library: ctypes.CDLL | None = espeakng_loader.load_library()

    if espeak_library is None:
        raise ESpeakNGLibraryLoadingException(
            "Could not load eSpeak NG."
        )

    "Declare the native function signatures"
    espeak_library.espeak_Initialize.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_char_p, ctypes.c_int
    ]
    espeak_library.espeak_Initialize.restype = ctypes.c_int

    espeak_library.espeak_SetVoiceByName.argtypes = [ctypes.c_char_p]
    espeak_library.espeak_SetVoiceByName.restype = ctypes.c_int

    espeak_library.espeak_Synth.argtypes = [
        ctypes.c_char_p,
        ctypes.c_size_t,
        ctypes.c_uint,
        ctypes.c_int,
        ctypes.c_uint,
        ctypes.c_uint,
        ctypes.POINTER(ctypes.c_uint),
        ctypes.c_void_p
    ]
    espeak_library.espeak_Synth.restype = ctypes.c_int

    espeak_library.espeak_Terminate.argtypes = []
    espeak_library.espeak_Terminate.restype = ctypes.c_int

    "Locate the eSpeak NG language data"
    data_directory: Path = Path(espeakng_loader.get_data_path()).parent

    "Initialize synchronous audio synthesis"
    sample_rate: int = espeak_library.espeak_Initialize(
        2,  # Synchronous audio retrieval
        0,
        os.fsencode(data_directory),
        0x8000  # Do not terminate Python on initialization failure
    )

    if sample_rate <= 0:
        raise ESpeakNGInitializationException(
            "Could not initialize eSpeak NG."
        )

    try:
        "Select the Hungarian acoustic model"
        if espeak_library.espeak_SetVoiceByName(b"hu") != 0:
            raise ESpeakNGVoiceSelectionException(
                "Could not select the Hungarian voice."
            )

        "Initialize the audio sample collection"
        audio_chunks: list[bytes] = []

        "Define the audio retrieval callback"
        def collect_audio_samples(
            sample_address: int | None,
            sample_count: int,
            event_address: int | None
        ) -> int:

            if sample_address and sample_count > 0:
                audio_chunks.append(
                    ctypes.string_at(
                        sample_address,
                        sample_count * ctypes.sizeof(ctypes.c_short)
                    )
                )

            return 0

        "Register the callback"
        callback_type = ctypes.CFUNCTYPE(
            ctypes.c_int,
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.c_void_p
        )

        audio_callback = callback_type(collect_audio_samples)

        espeak_library.espeak_SetSynthCallback.argtypes = [callback_type]
        espeak_library.espeak_SetSynthCallback.restype = None
        espeak_library.espeak_SetSynthCallback(audio_callback)

        "Synthesize the phonemic representation"
        synthesis_result: int = espeak_library.espeak_Synth(
            encoded_espeak_text,
            len(encoded_espeak_text) + 1,
            0,
            1,
            0,
            0x01 | 0x100,  # UTF-8 and phonemic input
            None,
            None
        )

        if synthesis_result != 0:
            raise ESpeakNGSynthesisException(
                f"Speech synthesis failed: {synthesis_result}"
            )

        "Return the sample rate and raw audio samples"
        return sample_rate, b"".join(audio_chunks)

    finally:
        "Release the synthesis resources"
        espeak_library.espeak_Terminate()


def generate_wav_file(
    sample_rate: int,
    audio_samples: bytes,
    output_file_path: Path
) -> None:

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

        language_name, input_file = parse_command_line_arguments()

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

    with log_step(step_description="7. Synthesizing speech with Piper"):
        voice_model_path: Path = (
            project_directory
            / "models"
            / "piper"
            / "hu_HU-anna-medium.onnx"
        )

        piper_phoneme_text: str = convert_phonemes_to_piper_notation(
            phonemic_representation=phonemic_representation,
            vowel_configuration=vowel_configuration,
            prosody_configuration=prosody_configuration
        )

        logging.info(
            "Phonemic representation: %r",
            phonemic_representation
        )

        logging.info(
            "Piper phonemic representation: %r",
            piper_phoneme_text
        )

        sample_rate: int
        audio_samples: bytes

        sample_rate, audio_samples = synthesize_phonemic_representation_with_piper(
            piper_phoneme_text=piper_phoneme_text,
            voice_model_path=voice_model_path,
            prosody_configuration=prosody_configuration
        )

    with log_step(step_description="8. Generating the WAV file"):
        output_file_path: Path = input_file_path.with_name(
            f"{input_file_path.stem}_piper.wav"
        )

        generate_wav_file(
            sample_rate=sample_rate,
            audio_samples=audio_samples,
            output_file_path=output_file_path
        )

    logging.info("Generated WAV file: %s", output_file_path)


if __name__ == "__main__":
    main()