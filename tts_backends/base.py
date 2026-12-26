from pathlib import Path
from typing import Protocol, TypeAlias


YamlConfiguration: TypeAlias = dict[str, object]


class SpeechSynthesisBackend(Protocol):
    """
    Convert IPA phonemes into speech.

    Return the sampling rate in Hz and the raw audio samples
    encoded as signed 16-bit mono PCM.
    """

    def synthesize(
        self,
        *,
        phonemic_representation: list[str],
        vowel_configuration: YamlConfiguration,
        consonant_configuration: YamlConfiguration,
        prosody_configuration: YamlConfiguration,
        project_directory: Path
    ) -> tuple[int, bytes]:
        ...
