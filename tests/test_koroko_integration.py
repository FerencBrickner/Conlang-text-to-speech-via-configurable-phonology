import json
from pathlib import Path
import struct
import sys
from unittest.mock import Mock
import wave

import numpy as np
import pytest

PROJECT_DIRECTORY = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_DIRECTORY))

from exceptions import (
    EmptyAudioSamplesException,
    InvalidProsodyDefinitionException,
    UnknownKorokoVoice
)

from main import (
    convert_graphemes_to_phonemes,
    load_conlang_configuration,
    main,
    parse_command_line_arguments,
    tokenize_input_text
)
from tts_backends import SPEECH_SYNTHESIS_BACKENDS
from tts_backends.kokoro import (
    InvalidKokoroAudioFormatException,
    KokoroSpeechSynthesisBackend,
    MissingKokoroModelException,
    UnsupportedKokoroPhonemeException,
    convert_kokoro_audio_to_pcm,
    convert_phonemes_to_kokoro_notation,
    get_kokoro_prosody,
    split_kokoro_segments,
    InvalidKokoroConfigurationException,
)


def test_piper_remains_the_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        sys, "argv",
        ["main.py", "--language", "WŰZSŰ", "--input", "sample_text_1_lords_prayer.txt"]
    )
    assert parse_command_line_arguments()[2] == "piper"
    assert isinstance(SPEECH_SYNTHESIS_BACKENDS["kokoro"], KokoroSpeechSynthesisBackend)


@pytest.mark.parametrize(
    "language, text, expected",
    [
        pytest.param("WŰZSŰ", "C CS DZ DZS D T TY GY X", "ʦ ʧ ʣ ʤ d t c ɟ ks",
                     id="affricates-dentals-palatals-and-cluster"),
        pytest.param("WŰZSŰ", "CÓ. CÓÓ. CÓÓÓ.", "ʦˈoː. ʦˈoː oː. ʦˈoː oː oː.",
                     id="every-long-vowel-retained"),
        pytest.param("WŰZSŰ", "ØØ,\n\tGYĒH", "ˈøː øː, ɟˈeːh",
                     id="only-one-stress-per-word"),
        pytest.param("Esperanto", "Patro nia, kaj hodiaŭ.", "pˈatro nˈi a, kaj hodˈi aw.",
                     id="penultimate-stress-excludes-glides")
    ]
)
def test_kokoro_notation(language: str, text: str, expected: str) -> None:
    consonants, vowels, prosody = load_conlang_configuration(language_name=language)
    tokens = tokenize_input_text(
        input_text=text, vowel_configuration=vowels, consonant_configuration=consonants
    )
    phonemes = convert_graphemes_to_phonemes(
        tokenized_input_text=tokens, vowel_configuration=vowels, consonant_configuration=consonants
    )
    assert convert_phonemes_to_kokoro_notation(
        phonemic_representation=phonemes,
        vowel_configuration=vowels,
        consonant_configuration=consonants,
        prosody_configuration=prosody
    ) == expected


def test_separate_consonants_are_never_combined() -> None:
    assert convert_phonemes_to_kokoro_notation(
        phonemic_representation=["d", "z", " ", "dz"],
        vowel_configuration={"vowels": []},
        consonant_configuration={"consonants": [{"ipa": "dz", "manner": "affricate"}]},
        prosody_configuration={"prosody": {}}
    ) == "dz ʣ"


def test_long_phrases_split_at_word_boundaries_without_truncation() -> None:
    phrase = "a" * 510 + " bo, co?! do"
    assert list(split_kokoro_segments(phrase)) == ["a" * 510, "bo,", "co?!", "do"]
    with pytest.raises(ValueError, match="510"):
        list(split_kokoro_segments("a" * 511))


def test_pcm_clips_without_wrapping_or_adding_a_header() -> None:
    audio = np.array([-1.5, -1.0, -0.5, 0, 0.5, 1, 1.5], dtype=np.float32)
    assert convert_kokoro_audio_to_pcm(audio) == struct.pack(
        "<7h", -32768, -32768, -16384, 0, 16384, 32767, 32767
    )


@pytest.mark.parametrize(
    "samples, error",
    [
        pytest.param([], EmptyAudioSamplesException, id="empty"),
        pytest.param([0, 0], EmptyAudioSamplesException, id="silent"),
        pytest.param([np.nan], InvalidKokoroAudioFormatException, id="nonfinite"),
        pytest.param([[1], [1]], InvalidKokoroAudioFormatException, id="not-mono")
    ]
)
def test_invalid_audio(samples: list, error: type[Exception]) -> None:
    with pytest.raises(error):
        convert_kokoro_audio_to_pcm(np.array(samples, dtype=np.float32))


@pytest.mark.parametrize(
    "prosody",
    [
        pytest.param({"speech_duration_multiplier": 0}, id="zero-duration"),
        pytest.param({"speech_duration_multiplier": float("nan")}, id="nan-duration"),
        pytest.param({"pauses_ms": {"comma": -1}}, id="negative-pause")
    ]
)
def test_invalid_prosody(prosody: dict) -> None:
    with pytest.raises(InvalidProsodyDefinitionException):
        get_kokoro_prosody({"prosody": prosody})


def synthesize_for_test(
    directory: Path,
    phonemes: list[str],
    *,
    backend: KokoroSpeechSynthesisBackend | None = None
) -> tuple[int, bytes]:

    consonants, vowels, prosody = load_conlang_configuration(
        language_name="WŰZSŰ"
    )

    if backend is None:
        backend = KokoroSpeechSynthesisBackend()

    return backend.synthesize(
        phonemic_representation=phonemes,
        vowel_configuration=vowels,
        consonant_configuration=consonants,
        prosody_configuration=prosody,
        project_directory=directory
    )


def test_missing_model_explains_how_to_install_it(tmp_path: Path) -> None:
    with pytest.raises(MissingKokoroModelException, match="download_kokoro_models"):
        synthesize_for_test(tmp_path, ["y"])


@pytest.fixture
def model_session(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Mock:
    """Exercise all of the adapter except neural inference on an offline CI runner."""
    directory = tmp_path / "models" / "kokoro"
    directory.mkdir(parents=True)
    (directory / "kokoro-v1.0.onnx").touch()

    with (directory / "voices-v1.0.bin").open("wb") as file:
        styles = np.arange(
            4,
            dtype=np.float32
        ).reshape(4, 1, 1)

        np.savez(
            file,
            ff_siwis=styles,
            test_voice=styles + 10
        )

    session = Mock()
    vocabulary = {"ˈ": 1, "y": 2, ",": 3, ".": 4, " ": 5}
    session.get_modelmeta.return_value.custom_metadata_map = {
        "kokoro_config": json.dumps({"vocab": vocabulary})
    }
    session.run.return_value = [np.array([0.5], dtype=np.float32)]
    monkeypatch.setattr(
        "onnxruntime.InferenceSession",
        Mock(return_value=session)
    )
    return session


def test_kokoro_inference_inputs_and_pauses(tmp_path: Path, model_session: Mock) -> None:
    sample_rate, audio = synthesize_for_test(tmp_path, ["y", ",", " ", "y", "."])
    assert sample_rate == 24_000
    assert model_session.run.call_count == 2
    inputs = model_session.run.call_args_list[0].args[1]
    assert inputs["input_ids"].tolist() == [[0, 1, 2, 3, 0]]
    assert inputs["style"].tolist() == [[2.0]]
    assert inputs["speed"].item() == pytest.approx(0.8)

    sample = struct.pack("<h", 16384)
    assert audio == sample + bytes(4800 * 2) + sample + bytes(9600 * 2)


def test_unknown_symbols_are_reported_before_inference(tmp_path: Path, model_session: Mock) -> None:
    with pytest.raises(UnsupportedKokoroPhonemeException, match="ǀ"):
        synthesize_for_test(tmp_path, ["y", ".", "ǀ"])
    model_session.run.assert_not_called()


def test_kokoro_wuzsu_lords_prayer_workflow(monkeypatch: pytest.MonkeyPatch) -> None:
    """Use the real text, voice, CLI and WAV writer when Kokoro is installed."""
    directory = PROJECT_DIRECTORY / "models" / "kokoro"
    if not any((directory / name).exists() for name in ("kokoro-v1.0.onnx", "voices-v1.0.bin")):
        pytest.skip("Install the optional Kokoro models to run real synthesis.")

    samples = PROJECT_DIRECTORY / "conlangs" / "WŰZSŰ" / "samples"
    input_path = samples / "sample_text_1_lords_prayer.txt"
    output_path = samples / "sample_text_1_lords_prayer_kokoro.wav"
    previous_time = output_path.stat().st_mtime_ns if output_path.exists() else None
    assert input_path.is_file()

    monkeypatch.setattr(
        sys, "argv",
        ["main.py", "--language", "WŰZSŰ", "--input", input_path.name, "--backend", "kokoro"]
    )
    main()

    assert output_path.is_file()
    assert output_path.stat().st_mtime_ns != previous_time
    with wave.open(str(output_path), "rb") as wav:
        assert wav.getframerate() == 24_000
        assert wav.getnchannels() == 1
        assert wav.getsampwidth() == 2
        assert wav.getcomptype() == "NONE"
        audio = wav.readframes(wav.getnframes())
        assert len(audio) == 2 * wav.getnframes()
        assert any(audio)


def test_kokoro_reads_project_ini_on_each_synthesis(
    tmp_path: Path,
    model_session: Mock,
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify that configuration changes affect subsequent synthesis."""

    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)

    backend = KokoroSpeechSynthesisBackend()

    configuration_file_path: Path = tmp_path / "config.ini"

    "Select the alternative voice"
    configuration_file_path.write_text(
        "[kokoro]\n"
        "voice_name = test_voice\n",
        encoding="utf-8-sig"
    )

    synthesize_for_test(
        tmp_path,
        ["y", "."],
        backend=backend
    )

    assert model_session.run.call_args.args[1]["style"].tolist() == [[12.0]]

    "Change the selected voice"
    configuration_file_path.write_text(
        "[kokoro]\n"
        "voice_name = ff_siwis\n",
        encoding="utf-8"
    )

    synthesize_for_test(
        tmp_path,
        ["y", "."],
        backend=backend
    )

    assert model_session.run.call_args.args[1]["style"].tolist() == [[2.0]]

def test_explicit_kokoro_voice_overrides_ini(
    tmp_path: Path,
    model_session: Mock
) -> None:
    """Verify that the constructor argument takes precedence."""

    (tmp_path / "config.ini").write_text(
        "[kokoro]\n"
        "voice_name = ff_siwis\n",
        encoding="utf-8"
    )

    backend = KokoroSpeechSynthesisBackend(
        voice_name="test_voice"
    )

    synthesize_for_test(
        tmp_path,
        ["y", "."],
        backend=backend
    )

    assert model_session.run.call_args.args[1]["style"].tolist() == [[12.0]]

@pytest.mark.parametrize(
    "contents",
    [
        pytest.param(
            "voice_name = test_voice",
            id="malformed"
        ),
        pytest.param(
            "[other]\nvoice_name = test_voice",
            id="missing-section"
        ),
        pytest.param(
            "[kokoro]\nvoice = test_voice",
            id="missing-key"
        ),
        pytest.param(
            "[kokoro]\nvoice_name =   ",
            id="empty-name"
        )
    ]
)
def test_invalid_kokoro_ini(
    tmp_path: Path,
    contents: str
) -> None:
    """Reject malformed or incomplete Kokoro configurations."""

    (tmp_path / "config.ini").write_text(
        contents,
        encoding="utf-8"
    )

    with pytest.raises(
            InvalidKokoroConfigurationException,
            match=r"config\.ini"
    ):
        synthesize_for_test(tmp_path, ["y"])


def test_unknown_kokoro_voice_uses_installed_voice_bank(
    tmp_path: Path,
    model_session: Mock
) -> None:
    """Reject voice names absent from the installed voice bank."""

    (tmp_path / "config.ini").write_text(
        "[kokoro]\n"
        "voice_name = absent\n",
        encoding="utf-8"
    )

    with pytest.raises(
            UnknownKorokoVoice,
            match="absent.*test_voice"
    ):
        synthesize_for_test(tmp_path, ["y"])

    model_session.run.assert_not_called()