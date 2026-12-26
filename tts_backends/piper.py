import json
import logging
from pathlib import Path
import re
from typing import cast
from unicodedata import category, normalize

from exceptions import (
    EmptyAudioSamplesException,
    InvalidPiperAudioFormatException,
    MissingPiperVoiceModelException,
    UnsupportedPiperPhonemeException
)
from precomputed_conversions import PIPER_HUNGARIAN_IPA_ADAPTATIONS

from .base import YamlConfiguration


def convert_phonemes_to_piper_notation(
    *,
    phonemic_representation: list[str],
    vowel_configuration: YamlConfiguration,
    prosody_configuration: YamlConfiguration
) -> str:
    """convert phonemes to piper notation"""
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


def synthesize_phonemic_representation_with_piper(
    *,
    piper_phoneme_text: str,
    voice_model_path: Path,
    prosody_configuration: YamlConfiguration
) -> tuple[int, bytes]:
    """Synthesize the phonemic representation"""
    "Load the selected synthesis engine"
    from piper_tts import PiperVoice, SynthesisConfig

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


class PiperSpeechSynthesisBackend:
    def synthesize(
        self,
        *,
        phonemic_representation: list[str],
        vowel_configuration: YamlConfiguration,
        consonant_configuration: YamlConfiguration,
        prosody_configuration: YamlConfiguration,
        project_directory: Path
    ) -> tuple[int, bytes]:
        """Adapt the backend-independent phonemic representation to Piper."""
        "Determine the selected voice model path"
        voice_model_path: Path = (
            project_directory
            / "models"
            / "piper"
            / "hu_HU-anna-medium.onnx"
        )

        "Convert the phonemic representation to Piper notation"
        piper_phoneme_text: str = convert_phonemes_to_piper_notation(
            phonemic_representation=phonemic_representation,
            vowel_configuration=vowel_configuration,
            prosody_configuration=prosody_configuration
        )

        "Log the Piper-specific phonemic representation"
        logging.info(
            "Piper phonemic representation: %r",
            piper_phoneme_text
        )

        "Synthesize speech using the selected voice model"
        return synthesize_phonemic_representation_with_piper(
            piper_phoneme_text=piper_phoneme_text,
            voice_model_path=voice_model_path,
            prosody_configuration=prosody_configuration
        )
