from pathlib import Path
import sys
import wave

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1]))

from main import main


def test_wuzsu_lords_prayer_audio_creation_workflow(
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test WŰZSŰ Lords Prayer Audio Creation workflow"""
    "Determine the input and expected output file paths"
    project_directory: Path = Path(__file__).resolve().parents[1]

    samples_directory: Path = (
        project_directory / "conlangs" / "WŰZSŰ" / "samples"
    )

    input_file_path: Path = (
        samples_directory / "sample_text_1_lords_prayer.txt"
    )

    output_file_path: Path = (
        samples_directory / "sample_text_1_lords_prayer_piper.wav"
    )

    "Validate the existence of the input text file"
    assert input_file_path.is_file(), f"Missing input file: {input_file_path}"

    "Remove previously generated audio to prevent false positives"
    output_file_path.unlink(missing_ok=True)

    "Configure the command-line arguments"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            str(project_directory / "main.py"),
            "--language", "WŰZSŰ",
            "--input", input_file_path.name
        ]
    )

    "Execute the entire speech synthesis workflow"
    main()

    "Validate the existence of the generated WAV file"
    assert output_file_path.is_file(), f"Missing output file: {output_file_path}"

    "Validate the WAV file format and audio samples"
    with wave.open(str(output_file_path), "rb") as wav_file:

        assert wav_file.getnchannels() == 1
        assert wav_file.getsampwidth() == 2
        assert wav_file.getframerate() > 0
        assert wav_file.getcomptype() == "NONE"

        number_of_frames: int = wav_file.getnframes()
        assert number_of_frames > 0

        audio_samples: bytes = wav_file.readframes(number_of_frames)

        assert len(audio_samples) == number_of_frames * 2
        assert any(audio_samples), "The generated audio contains only silence."
