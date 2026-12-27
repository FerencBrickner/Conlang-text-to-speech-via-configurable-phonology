from pathlib import Path
import subprocess
import sys
import wave


def test_coqui_wuzsu_lords_prayer_audio_creation_workflow() -> None:
    """Read the real WŰZSŰ Lord's Prayer through the Coqui CLI and verify the WAV."""
    project_directory = Path(__file__).resolve().parents[1]
    samples_directory = project_directory / "conlangs" / "WŰZSŰ" / "samples"
    input_file_path = samples_directory / "sample_text_1_lords_prayer.txt"
    output_file_path = samples_directory / "sample_text_1_lords_prayer_coqui.wav"
    assert input_file_path.is_file()

    "Prevent a previously committed WAV from satisfying the test"
    previous_mtime = output_file_path.stat().st_mtime_ns if output_file_path.exists() else None

    "Run the actual reader with the same Python interpreter as pytest"
    subprocess.run(
        [
            sys.executable, "main.py",
            "--language", "WŰZSŰ",
            "--input", input_file_path.name,
            "--backend", "coqui"
        ],
        cwd=project_directory,
        check=True,
        timeout=600
    )

    "Verify that Coqui wrote fresh, non-silent 16-bit mono PCM"
    assert output_file_path.is_file()
    assert output_file_path.stat().st_mtime_ns != previous_mtime

    with wave.open(str(output_file_path), "rb") as wav_file:
        assert wav_file.getnchannels() == 1
        assert wav_file.getsampwidth() == 2
        assert wav_file.getframerate() == 22_050
        assert wav_file.getcomptype() == "NONE"

        number_of_frames = wav_file.getnframes()
        assert number_of_frames > 0
        audio_samples = wav_file.readframes(number_of_frames)
        assert len(audio_samples) == number_of_frames * 2
        assert any(audio_samples), "The generated WAV contains only silence."
