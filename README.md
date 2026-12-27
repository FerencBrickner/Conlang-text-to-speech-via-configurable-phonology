[![Tests](https://github.com/FerencBrickner/Conlang-text-to-speech-via-configurable-phonology/actions/workflows/tests.yml/badge.svg?branch=master)](https://github.com/FerencBrickner/Conlang-text-to-speech-via-configurable-phonology/actions/workflows/tests.yml)

# Conlang Text-to-Speech via Configurable Phonology

A small Python CLI application for reading constructed languages aloud,
with configurable consonant inventories, vowel inventories,
orthography, and prosody.

The speech synthesis backend selectable:
- Piper TTS
- Kokoro
- coqui

Currently only supporting conclangs whose phonology is a subset of Hungarian phonology.

## Installation

```bash
python -m pip install -r requirements.txt
```

Piper TTS models are part of the repository.

Coqui models are automatically downloaded upon first usage.

For Kokoro, the models can be downloaded via:
```bash
python .\scripts\download_kokoro_models.py
``` 

## Example usage
```bash
python main.py --language WŰZSŰ --input sample_text_1_lords_prayer.txt
```

## Example usage with specifying backend via a flag
```bash
python main.py --language WŰZSŰ --input sample_text_1_lords_prayer.txt --backend piper
```