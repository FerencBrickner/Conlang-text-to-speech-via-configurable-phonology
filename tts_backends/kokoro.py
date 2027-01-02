"""Read the project's IPA directly with the Kokoro v1.0 ONNX model."""

from collections.abc import Iterator
import json
import logging
from pathlib import Path
import re
from typing import TYPE_CHECKING, cast
from unicodedata import category
import configparser

from exceptions import (EmptyAudioSamplesException,
    InvalidProsodyDefinitionException,
    UnknownKorokoVoice,
    InvalidKokoroConfigurationException)

from .base import YamlConfiguration

if TYPE_CHECKING:
    import numpy as np
    from numpy.typing import NDArray


SAMPLE_RATE: int = 24_000
MAXIMUM_SYMBOL_COUNT: int = 510  # Two of the model's 512 positions are reserved.
DEFAULT_KOKORO_VOICE: str = "ff_siwis"

KOKORO_AFFRICATES: dict[str, str] = {
    "ts": "ʦ", "tʃ": "ʧ", "dz": "ʣ", "dʒ": "ʤ"
}

PUNCTUATION_TO_PAUSE: dict[str, str] = {
    ",": "comma", ".": "full_stop", "?": "question_mark", "!": "exclamation_mark"
}


class MissingKokoroModelException(FileNotFoundError):
    pass


class UnsupportedKokoroPhonemeException(ValueError):
    pass


class InvalidKokoroAudioFormatException(RuntimeError):
    pass


def convert_phonemes_to_kokoro_notation(
    *,
    phonemic_representation: list[str],
    vowel_configuration: YamlConfiguration,
    consonant_configuration: YamlConfiguration,
    prosody_configuration: YamlConfiguration
) -> str:
    """Apply stress to whole IPA tokens before encoding the model's symbols."""
    vowels = {
        vowel["ipa"]
        for vowel in cast(list[YamlConfiguration], vowel_configuration["vowels"])
    }
    consonants = cast(list[YamlConfiguration], consonant_configuration["consonants"])
    prosody = cast(YamlConfiguration, prosody_configuration["prosody"])
    lexical_stress = prosody.get("lexical_stress")
    separate_vowels = prosody.get("adjacent_vowels") == "separate"

    "Only combine untied consonants when the inventory defines one affricate"
    adaptations = {"t̪": "t", "d̪": "d", "g": "ɡ"}
    for consonant in consonants:
        ipa = cast(str, consonant["ipa"])
        untied = ipa.replace("\u0361", "").replace("\u035c", "")
        if ipa != untied or consonant.get("manner") == "affricate":
            adaptations[ipa] = KOKORO_AFFRICATES.get(untied, ipa)

    def convert_word(word: list[str]) -> str:
        symbols: list[str] = []
        vowel_positions: list[int] = []
        previous_was_vowel = False

        for phoneme in word:
            is_vowel = phoneme in vowels
            if is_vowel:
                if separate_vowels and previous_was_vowel:
                    # Hint at hiatus without starting a second stress domain.
                    symbols.append(" ")
                vowel_positions.append(len(symbols))

            symbols.append(adaptations.get(phoneme, phoneme))
            previous_was_vowel = is_vowel

        if lexical_stress == "initial" and vowel_positions:
            symbols.insert(vowel_positions[0], "ˈ")
        elif lexical_stress == "penultimate" and len(vowel_positions) >= 2:
            symbols.insert(vowel_positions[-2], "ˈ")

        return "".join(symbols)

    "Preserve punctuation and normalize whitespace between words"
    output: list[str] = []
    word: list[str] = []
    for phoneme in phonemic_representation:
        if phoneme.isspace() or (len(phoneme) == 1 and category(phoneme).startswith("P")):
            output.append(convert_word(word))
            word.clear()
            output.append(phoneme)
        else:
            word.append(phoneme)

    output.append(convert_word(word))
    return " ".join("".join(output).split())


def split_kokoro_segments(phoneme_text: str) -> Iterator[str]:
    """Keep punctuation for intonation and split long phrases only between words."""
    for phrase in re.split(r"(?<=[,.?!])(?![,.?!])", phoneme_text):
        phrase = phrase.strip()
        if not any(symbol.isalpha() for symbol in phrase):
            continue

        while len(phrase) > MAXIMUM_SYMBOL_COUNT:
            boundary = phrase.rfind(" ", 0, MAXIMUM_SYMBOL_COUNT + 1)
            if boundary < 0:
                raise ValueError(
                    f"A word exceeds Kokoro's limit of {MAXIMUM_SYMBOL_COUNT} symbols."
                )
            yield phrase[:boundary]
            phrase = phrase[boundary + 1:]

        yield phrase


def convert_kokoro_audio_to_pcm(waveform: "NDArray[np.float32]") -> bytes:
    """Remove outer padding and saturate the waveform to little-endian PCM16."""
    import numpy as np

    if waveform.ndim != 1 or not np.isfinite(waveform).all():
        raise InvalidKokoroAudioFormatException("Expected a finite mono waveform.")

    "Keep a 20 ms margin around speech to protect quiet consonants"
    active_samples = np.flatnonzero(np.abs(waveform) > 0.001)
    if not active_samples.size:
        raise EmptyAudioSamplesException("Kokoro generated no audible samples.")

    margin = SAMPLE_RATE * 20 // 1000
    start = max(0, int(active_samples[0]) - margin)
    stop = int(active_samples[-1]) + margin + 1
    samples = np.rint(waveform[start:stop] * 32768.0)
    return np.clip(samples, -32768, 32767).astype("<i2").tobytes()


def get_kokoro_prosody(
    prosody_configuration: YamlConfiguration
) -> tuple[float, dict[str, int]]:
    """Translate a duration multiplier to Kokoro's inverse speed parameter."""
    prosody = cast(YamlConfiguration, prosody_configuration["prosody"])
    multiplier = prosody.get("speech_duration_multiplier", 1.0)
    if (
        isinstance(multiplier, bool)
        or not isinstance(multiplier, (int, float))
        or not 0.5 <= multiplier <= 2.0
    ):
        raise InvalidProsodyDefinitionException(
            "Kokoro requires a speech_duration_multiplier between 0.5 and 2.0."
        )

    pauses = prosody.get("pauses_ms", {})
    if not isinstance(pauses, dict) or any(
        type(value) is not int or value < 0 for value in pauses.values()
    ):
        raise InvalidProsodyDefinitionException("Expected nonnegative integer pauses in ms.")

    return 1.0 / multiplier, pauses


class KokoroSpeechSynthesisBackend:
    def __init__(self, *, voice_name: str | None = None) -> None:
        self.voice_name = voice_name

    def _resolve_voice_name(self, project_directory: Path) -> str:
        """Determine the Kokoro voice to use for speech synthesis."""

        "Prioritize explicitly supplied voice names"
        if self.voice_name is not None:
            return self.voice_name

        "Determine the configuration file path"
        configuration_file_path: Path = project_directory / "config.ini"

        "Initialize the configuration parser"
        configuration: configparser.ConfigParser = (
            configparser.ConfigParser(interpolation=None)
        )

        try:
            "Read the configuration file"
            with configuration_file_path.open(encoding="utf-8-sig") as file:
                configuration.read_file(file)

            "Extract the selected voice name"
            voice_name: str = configuration.get(
                "kokoro",
                "voice_name"
            ).strip()

        except FileNotFoundError:
            return DEFAULT_KOKORO_VOICE

        except (configparser.Error, UnicodeError) as error:
            raise InvalidKokoroConfigurationException(
                f"Invalid Kokoro configuration in "
                f"{configuration_file_path}. {error}"
            ) from error

        "Reject empty voice names"
        if not voice_name:
            raise InvalidKokoroConfigurationException(
                f"Empty voice_name in [kokoro] in "
                f"{configuration_file_path}."
            )

        return voice_name

    def synthesize(
        self,
        *,
        phonemic_representation: list[str],
        vowel_configuration: YamlConfiguration,
        consonant_configuration: YamlConfiguration,
        prosody_configuration: YamlConfiguration,
        project_directory: Path
    ) -> tuple[int, bytes]:
        """Return the sample rate and signed 16-bit mono PCM, without a WAV header."""
        phoneme_text = convert_phonemes_to_kokoro_notation(
            phonemic_representation=phonemic_representation,
            vowel_configuration=vowel_configuration,
            consonant_configuration=consonant_configuration,
            prosody_configuration=prosody_configuration
        )
        logging.info("Kokoro phonemic representation: %r", phoneme_text)

        segments = list(split_kokoro_segments(phoneme_text))
        if not segments:
            raise EmptyAudioSamplesException("No Kokoro speech segments were provided.")
        speed, pauses = get_kokoro_prosody(prosody_configuration)

        "Determine the selected Kokoro voice"
        voice_name: str = self._resolve_voice_name(project_directory)

        "Load Kokoro only when it is selected"
        model_directory = project_directory / "models" / "kokoro"
        model_path = model_directory / "kokoro-v1.0.onnx"
        voices_path = model_directory / "voices-v1.0.bin"
        for path in (model_path, voices_path):
            if not path.is_file():
                raise MissingKokoroModelException(
                    f"Missing {path}. Run python scripts/download_kokoro_models.py."
                )

        import numpy as np
        import onnxruntime as ort

        with np.load(voices_path, allow_pickle=False) as voices:
            if voice_name not in voices.files:
                raise UnknownKorokoVoice(
                    f"Unknown Kokoro voice {voice_name!r}. "
                    f"Available: {voices.files}"
                )

            voice_styles = voices[voice_name]

        logging.info("Selected Kokoro voice: %s", voice_name)

        session = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])
        metadata = session.get_modelmeta().custom_metadata_map
        vocabulary: dict[str, int] = json.loads(metadata["kokoro_config"])["vocab"]

        "Reject unknown symbols before any speech is generated"
        unsupported = sorted(set(phoneme_text).difference(vocabulary))
        if unsupported:
            raise UnsupportedKokoroPhonemeException(
                f"Unsupported Kokoro symbols: {unsupported}"
            )

        "Generate each phrase and add its configured pause once"
        speed_input = np.array([speed], dtype=np.float32)
        audio_chunks: list[bytes] = []
        for segment in segments:
            token_ids = [vocabulary[symbol] for symbol in segment]

            # The voice bank stores the style for N unpadded tokens in row N - 1.
            waveform, = session.run(
                ["waveform"],
                {
                    "input_ids": np.array([[0, *token_ids, 0]], dtype=np.int64),
                    "style": voice_styles[len(token_ids) - 1],
                    "speed": speed_input
                }
            )
            audio_chunks.append(convert_kokoro_audio_to_pcm(waveform))

            pause_name = PUNCTUATION_TO_PAUSE.get(segment[-1])
            if pause_name:
                sample_count = SAMPLE_RATE * pauses.get(pause_name, 0) // 1000
                audio_chunks.append(b"\x00\x00" * sample_count)

        return SAMPLE_RATE, b"".join(audio_chunks)
