"""Install the two Kokoro v1.0 assets locally. Synthesis itself stays offline."""

from hashlib import file_digest
from pathlib import Path
from shutil import copyfileobj
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
import logging

class ChecksumError(Exception):
    pass


RELEASE_URL = (
    "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1"
)

MODEL_CHECKSUMS = {
    "kokoro-v1.0.onnx": "beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"
}


def configure_logging(*, level=logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(message)s"
    )


def verify_checksum(file_path: Path, expected_checksum: str) -> None:
    with file_path.open("rb") as model_file:
        if file_digest(model_file, "sha256").hexdigest() != expected_checksum:
            raise ChecksumError(
                f"SHA-256 mismatch for {file_path}. "
                "Check the file and move it aside before retrying."
            )


def download_kokoro_models(model_directory: Path) -> None:
    model_directory.mkdir(parents=True, exist_ok=True)

    for file_name, expected_checksum in MODEL_CHECKSUMS.items():
        destination = model_directory / file_name
        if destination.exists():
            verify_checksum(destination, expected_checksum)
            logging.info(f"Verified {destination}")
            continue

        logging.info(f"Downloading {file_name} ...")
        with NamedTemporaryFile(dir=model_directory, suffix=".part", delete=False) as temporary_file:
            temporary_path = Path(temporary_file.name)

        try:
            with urlopen(f"{RELEASE_URL}/{file_name}", timeout=120) as response:
                with temporary_path.open("wb") as output_file:
                    copyfileobj(response, output_file, length=1024 * 1024)
            verify_checksum(temporary_path, expected_checksum)
            temporary_path.replace(destination)
            logging.warning(f"Installed {destination}")
        finally:
            temporary_path.unlink(missing_ok=True)


def main(*args, **kwargs) -> None:
    configure_logging()
    download_kokoro_models(Path(__file__).resolve().parents[1] / "models" / "kokoro")


if __name__ == "__main__":
    main()
