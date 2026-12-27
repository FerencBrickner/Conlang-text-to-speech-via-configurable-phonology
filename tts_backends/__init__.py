from .base import SpeechSynthesisBackend
from .coqui import CoquiSpeechSynthesisBackend
from .kokoro import KokoroSpeechSynthesisBackend
from .piper import PiperSpeechSynthesisBackend


DEFAULT_SPEECH_SYNTHESIS_BACKEND: str = "piper"

SPEECH_SYNTHESIS_BACKENDS: dict[str, SpeechSynthesisBackend] = {
    "piper": PiperSpeechSynthesisBackend(),
    "kokoro": KokoroSpeechSynthesisBackend(),
    "coqui": CoquiSpeechSynthesisBackend()
}
