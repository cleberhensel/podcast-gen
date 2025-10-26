"""
⚠️ DOMAIN EXCEPTIONS - Exceções de Domínio
Exceções específicas do domínio seguindo princípios de Clean Architecture
"""

from .synthesis_exceptions import (
    SynthesisError,
    VoiceValidationError,
    TextProcessingError,
    AudioProcessingError,
    TTSAdapterError,
    TTSInitializationError,
    VoiceNotAvailableError,
    ModelNotInitializedError,
    SynthesisTimeoutError,
    InsufficientResourcesError,
    CacheError
)

from .podcast_exceptions import (
    PodcastError,
    CharacterValidationError,
    DialogueValidationError,
    ScriptParsingError
)

from .quality_exceptions import (
    QualityBelowThresholdError,
    AudioQualityError,
    PerformanceError
)

__all__ = [
    # Synthesis Exceptions
    'SynthesisError',
    'VoiceValidationError', 
    'TextProcessingError',
    'AudioProcessingError',
    'TTSAdapterError',
    'TTSInitializationError',
    'VoiceNotAvailableError',
    'ModelNotInitializedError',
    'SynthesisTimeoutError',
    'InsufficientResourcesError',
    'CacheError',
    
    # Podcast Exceptions
    'PodcastError',
    'CharacterValidationError',
    'DialogueValidationError',
    'ScriptParsingError',
    
    # Quality Exceptions
    'QualityBelowThresholdError',
    'AudioQualityError',
    'PerformanceError'
] 