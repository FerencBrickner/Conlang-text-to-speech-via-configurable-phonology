class UnknownGraphemeException(ValueError):
    pass


class InvalidPhonologicalConfigurationException(ValueError):
    pass


class InvalidPhonologicalInventoryException(InvalidPhonologicalConfigurationException):
    pass


class InvalidPhonemeDefinitionException(InvalidPhonologicalConfigurationException):
    pass


class InvalidIPARepresentationException(InvalidPhonologicalConfigurationException):
    pass


class InvalidGraphemeCollectionException(InvalidPhonologicalConfigurationException):
    pass


class InvalidGraphemeException(InvalidPhonologicalConfigurationException):
    pass


class DuplicateGraphemeDefinitionException(InvalidPhonologicalConfigurationException):
    pass


class InvalidProsodyDefinitionException(InvalidPhonologicalConfigurationException):
    pass


class InvalidSyllableStructureException(InvalidPhonologicalConfigurationException):
    pass


class ESpeakNGLibraryLoadingException(RuntimeError):
    pass


class ESpeakNGInitializationException(RuntimeError):
    pass


class ESpeakNGVoiceSelectionException(RuntimeError):
    pass


class ESpeakNGSynthesisException(RuntimeError):
    pass


class UnsupportedESpeakNGPhonemeException(ValueError):
    pass


class InvalidSampleRateException(ValueError):
    pass


class EmptyAudioSamplesException(ValueError):
    pass


class InvalidAudioSampleLengthException(ValueError):
    pass


class MissingPiperVoiceModelException(FileNotFoundError):
    pass


class UnsupportedPiperPhonemeException(ValueError):
    pass


class InvalidPiperAudioFormatException(RuntimeError):
    pass


class UnknownKorokoVoice(RuntimeError):
    pass


class UnsupportedCoquiPhonemeException(ValueError):
    pass


class CoquiDependencyException(ImportError):
    pass


class CoquiModelLoadingException(RuntimeError):
    pass


class CoquiSynthesisException(RuntimeError):
    pass


class InvalidCoquiAudioFormatException(RuntimeError):
    pass


class InvalidKokoroConfigurationException(ValueError):
    pass