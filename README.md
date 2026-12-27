# Conlang Text-to-Speech via Configurable Phonology

[![Tests](https://github.com/FerencBrickner/Conlang-text-to-speech-via-configurable-phonology/actions/workflows/tests.yml/badge.svg?branch=master)](https://github.com/FerencBrickner/Conlang-text-to-speech-via-configurable-phonology/actions/workflows/tests.yml)

A Python command-line tool that reads constructed languages aloud. You define the spelling, sounds, and prosody in YAML. The reader converts text to the International Phonetic Alphabet (IPA), then generates a WAV file with Piper TTS, Kokoro, or Coqui TTS.

The repository includes language configurations and sample texts for [WŰZSŰ](conlangs/WŰZSŰ) and [Esperanto](conlangs/Esperanto).

## Audio samples

Compare the three backends reading the same passage in WŰZSŰ: [Lord’s Prayer](conlangs/WŰZSŰ/samples/sample_text_1_lords_prayer.txt).

[Piper TTS (WAV)](https://raw.githubusercontent.com/FerencBrickner/Conlang-text-to-speech-via-configurable-phonology/master/conlangs/W%C5%B0ZS%C5%B0/samples/sample_text_1_lords_prayer_piper.wav) · [Kokoro (WAV)](https://raw.githubusercontent.com/FerencBrickner/Conlang-text-to-speech-via-configurable-phonology/master/conlangs/W%C5%B0ZS%C5%B0/samples/sample_text_1_lords_prayer_kokoro.wav) · [Coqui TTS (WAV)](https://raw.githubusercontent.com/FerencBrickner/Conlang-text-to-speech-via-configurable-phonology/master/conlangs/W%C5%B0ZS%C5%B0/samples/sample_text_1_lords_prayer_coqui.wav)

## Quick start

To synthesize your own text, place a UTF-8-encoded `.txt` file in
`conlangs/<language>/samples/` and supply its filename through
the `--input` flag.

Run these commands from the repository root. The project is tested with Python 3.12.

```bash
python -m pip install -r requirements.txt
python main.py --language WŰZSŰ --input sample_text_1_lords_prayer.txt
```

**Piper TTS is the default.** The second command writes `conlangs/WŰZSŰ/samples/sample_text_1_lords_prayer_piper.wav`.

## Choose a backend

| Backend | CLI flag | Model setup |
| --- | --- | --- |
| Piper TTS | `--backend piper` | Hungarian voices are included in the repository. |
| Kokoro | `--backend kokoro` | Run `python scripts/download_kokoro_models.py` once. |
| Coqui TTS | `--backend coqui` | The Hungarian model downloads automatically on first use. |

To compare Coqui with Piper, run the same input with a different backend.

```bash
python main.py --language WŰZSŰ --input sample_text_1_lords_prayer.txt --backend coqui
```

Each backend writes its own WAV beside the input file. Repeating a command overwrites that backend's recording.

## Configure pronunciation

Each language has three files under `conlangs/<language>/`.

- `consonants.yaml` and `vowels.yaml` map spellings to IPA. The reader matches the longest spelling first, so WŰZSŰ `DZS` becomes a single affricate /d͡ʒ/.
- `prosody.yaml` defines stress, speech duration, and punctuation pauses.

Pronunciation depends on the selected voice. Piper and Coqui use Hungarian voices and approximate some sounds outside the Hungarian inventory. For example, the reader transcribes Esperanto `Ŭ` as /w/, which the Piper backend approximates with /u/.

## Run the tests

```bash
python -m pytest
```
Integration tests regenerate sample WAV files and may download the Coqui model on first use.

IPA regression tests do not have global side effects.