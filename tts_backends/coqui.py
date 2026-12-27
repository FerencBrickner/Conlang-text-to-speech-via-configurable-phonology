"""Synthesize the reader's IPA with Coqui's Hungarian CSS10 VITS voice."""

from functools import cached_property
import logging
from math import isfinite
from pathlib import Path
import re
from typing import TYPE_CHECKING
import os

from exceptions import (
    EmptyAudioSamplesException,
    InvalidPhonologicalInventoryException,
    InvalidProsodyDefinitionException,
    InvalidSampleRateException,
    UnsupportedCoquiPhonemeException,
    CoquiDependencyException,
    CoquiModelLoadingException,
    CoquiSynthesisException,
    InvalidCoquiAudioFormatException
)

from precomputed_conversions import (
    HUNGARIAN_CONSONANTS,
    HUNGARIAN_VOWELS,
    PUNCTUATION_TO_PAUSE
)

from .base import YamlConfiguration

if TYPE_CHECKING:
    from TTS.api import TTS


MODEL_NAME = "tts_models/hu/css10/vits"


def _inventory_symbols(configuration: YamlConfiguration, inventory_name: str) -> set[str]:
    """Include components because the reader expands clusters before synthesis."""
    definitions = configuration.get(inventory_name)
    if not isinstance(definitions, list):
        raise InvalidPhonologicalInventoryException(f"Invalid {inventory_name} inventory.")

    symbols: set[str] = set()
    for definition in definitions:
        if not isinstance(definition, dict) or not isinstance(definition.get("ipa"), str):
            raise InvalidPhonologicalInventoryException(f"Invalid {inventory_name} entry.")
        components = definition.get("components", [])
        if not isinstance(components, list) or not all(isinstance(item, str) for item in components):
            raise InvalidPhonologicalInventoryException(f"Invalid {inventory_name} components.")
        symbols.add(definition["ipa"])
        symbols.update(components)

    return symbols


def convert_phonemes_to_coqui_notation(
    *,
    phonemic_representation: list[str],
    vowel_configuration: YamlConfiguration,
    consonant_configuration: YamlConfiguration,
    separate_vowels: bool
) -> str:
    """Convert each phoneme to Hungarian spelling without merging repeated vowels."""
    vowels = _inventory_symbols(vowel_configuration, "vowels")
    consonants = _inventory_symbols(consonant_configuration, "consonants")

    graphemes: list[str] = []
    previous_was_vowel = False
    for position, phoneme in enumerate(phonemic_representation):
        if not isinstance(phoneme, str) or not phoneme:
            raise UnsupportedCoquiPhonemeException(f"Invalid phoneme at position {position}.")

        if phoneme.isspace() or (len(phoneme) == 1 and phoneme in "!'(),-.:;?"):
            graphemes.append(phoneme)
            previous_was_vowel = False
            continue

        is_vowel = phoneme in vowels
        if is_vowel:
            grapheme = HUNGARIAN_VOWELS.get(phoneme)
        elif phoneme in consonants:
            grapheme = HUNGARIAN_CONSONANTS.get(phoneme.replace("\u035c", "\u0361"))
        else:
            grapheme = None

        if grapheme is None:
            raise UnsupportedCoquiPhonemeException(
                f"Unsupported Coqui IPA token {phoneme!r} at position {position}."
            )

        if separate_vowels and previous_was_vowel and is_vowel:
            graphemes.append(" ")
        graphemes.append(grapheme)
        previous_was_vowel = is_vowel

    return " ".join("".join(graphemes).split())


def convert_coqui_audio_to_pcm(waveform: object, sample_rate: int) -> bytes:
    """Convert floating-point mono samples to signed little-endian 16-bit PCM."""
    import numpy as np

    try:
        samples = np.asarray(waveform, dtype=np.float32)
    except (TypeError, ValueError, OverflowError) as error:
        raise InvalidCoquiAudioFormatException("Invalid Coqui audio samples.") from error

    if samples.ndim != 1 or not np.isfinite(samples).all():
        raise InvalidCoquiAudioFormatException("Expected a finite mono waveform from Coqui.")

    # Coqui appends zeros even with split_sentences=False. CSS10 also produces
    # low-level noise around speech. Locate speech in 10 ms frames at -60 dBFS.
    samples = np.trim_zeros(np.clip(samples, -1.0, 1.0), trim="b")
    frame_length = max(1, round(sample_rate / 100))
    padded = np.pad(samples, (0, -samples.size % frame_length))
    frames = padded.reshape(-1, frame_length)
    frame_power = np.mean(frames ** 2, axis=1)
    if not np.any(frame_power > 1e-5):
        raise EmptyAudioSamplesException("Coqui generated no audible samples.")

    # Leave 20 ms on each side to preserve quiet consonants and internal pauses.
    active_frames = np.flatnonzero(frame_power > 1e-6)
    start = max(0, int(active_frames[0]) - 2) * frame_length
    stop = (int(active_frames[-1]) + 3) * frame_length
    pcm = np.rint(samples[start:stop] * 32768.0)
    return np.minimum(pcm, 32767).astype("<i2").tobytes()


class CoquiSpeechSynthesisBackend:
    @cached_property
    def _voice(self) -> "TTS":
        """Let Coqui manage the disk cache and reuse the loaded voice in this process."""
        try:
            from TTS.api import TTS
        except Exception as error:
            raise CoquiDependencyException(
                "Could not import Coqui TTS. Check the coqui-tts and PyTorch installation."
            ) from error

        logging.info("Loading Coqui model %s. The first use may download it.", MODEL_NAME)
        try:
            return TTS(model_name=MODEL_NAME, progress_bar=True)
        except Exception as error:
            raise CoquiModelLoadingException(
                f"Could not download or load Coqui model {MODEL_NAME!r}."
            ) from error

    def _synthesize_segment(self, segment: str, sample_rate: int) -> bytes:
        # CSS10 sometimes renders a short utterance as noise.
        # Retry only silent output. Change punctuation cues, never the letters.
        words = segment.rstrip(",.?!").rstrip()
        candidates = dict.fromkeys((segment, words, f"... {words}"))
        for text in candidates:
            if text != segment:
                logging.warning("Retrying silent Coqui segment %r as %r.", segment, text)

            try:
                waveform = self._voice.tts(text=text, split_sentences=False)
            except Exception as error:
                raise CoquiSynthesisException(
                    f"Coqui failed to synthesize {segment!r}."
                ) from error

            try:
                return convert_coqui_audio_to_pcm(waveform, sample_rate)
            except EmptyAudioSamplesException:
                continue

        raise EmptyAudioSamplesException(f"Coqui produced only silence for {segment!r}.")

    def synthesize(
        self,
        *,
        phonemic_representation: list[str],
        vowel_configuration: YamlConfiguration,
        consonant_configuration: YamlConfiguration,
        prosody_configuration: YamlConfiguration,
        project_directory: Path
    ) -> tuple[int, bytes]:
        """Return the model's sample rate and raw signed 16-bit mono PCM."""
        "Read the duration and punctuation settings"
        prosody = prosody_configuration.get("prosody")
        if not isinstance(prosody, dict):
            raise InvalidProsodyDefinitionException("Expected a prosody mapping.")

        multiplier = prosody.get("speech_duration_multiplier", 1.0)
        if (
            type(multiplier) not in (int, float)
            or not isfinite(multiplier)
            or multiplier <= 0
        ):
            raise InvalidProsodyDefinitionException("Expected a positive, finite duration multiplier.")

        pauses = prosody.get("pauses_ms", {})
        if not isinstance(pauses, dict) or any(
            type(value) is not int or value < 0 for value in pauses.values()
        ):
            raise InvalidProsodyDefinitionException("Expected nonnegative integer pauses in ms.")

        "Prepare the Hungarian text before loading the model"
        text = convert_phonemes_to_coqui_notation(
            phonemic_representation=phonemic_representation,
            vowel_configuration=vowel_configuration,
            consonant_configuration=consonant_configuration,
            separate_vowels=prosody.get("adjacent_vowels") == "separate"
        )
        logging.info("Coqui Hungarian representation: %r", text)
        segments = [
            phrase.strip() for phrase in re.split(r"(?<=[,.?!])(?![,.?!])", text)
            if any(symbol.isalpha() for symbol in phrase)
        ]
        if not segments:
            raise EmptyAudioSamplesException("No speech segments were provided to Coqui.")

        if prosody.get("lexical_stress") not in (None, "initial"):
            logging.warning(
                "Coqui's Hungarian voice cannot explicitly set %s stress.",
                prosody["lexical_stress"]
            )

        "Determine the Coqui model directory"
        os.environ["TTS_HOME"] = str(project_directory / "models" / "coqui")

        "Set VITS duration directly. This model does not use a speed keyword."
        voice = self._voice

        if voice.synthesizer is None or voice.synthesizer.tts_model is None:
            raise CoquiModelLoadingException("Coqui did not load a speech synthesis model.")

        sample_rate = voice.synthesizer.output_sample_rate
        if type(sample_rate) is not int or sample_rate <= 0:
            raise InvalidSampleRateException(f"Invalid Coqui sample rate: {sample_rate!r}.")

        voice.synthesizer.tts_model.length_scale = float(multiplier)
        logging.info(
            "Synthesizing %d Coqui segments at %d Hz with duration multiplier %s.",
            len(segments), sample_rate, multiplier
        )

        "Generate each segment and apply its configured pause exactly once"
        audio_chunks: list[bytes] = []
        for segment in segments:
            audio_chunks.append(self._synthesize_segment(segment, sample_rate))
            pause_name = PUNCTUATION_TO_PAUSE.get(segment[-1])
            if pause_name:
                silent_sample_count = round(sample_rate * pauses.get(pause_name, 0) / 1000)
                audio_chunks.append(b"\x00\x00" * silent_sample_count)

        return sample_rate, b"".join(audio_chunks)
