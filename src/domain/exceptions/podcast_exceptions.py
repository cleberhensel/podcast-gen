"""
🎙️ PODCAST EXCEPTIONS - Exceções relacionadas a Podcast
Exceções específicas para operações de podcast
"""

from typing import Optional, Dict, Any
from .synthesis_exceptions import SynthesisError


class PodcastError(Exception):
    """Exceção base para erros de podcast"""
    
    def __init__(self, stage: str, reason: str, details: Optional[Dict[str, Any]] = None):
        self.stage = stage
        self.reason = reason
        self.details = details or {}
        super().__init__(f"Erro no podcast [{stage}]: {reason}")


class CharacterValidationError(PodcastError):
    """Erro de validação de personagem"""
    
    def __init__(self, character_id: str, reason: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            stage="character_validation",
            reason=f"Personagem '{character_id}': {reason}",
            details=details
        )
        self.character_id = character_id


class DialogueValidationError(PodcastError):
    """Erro de validação de diálogo"""
    
    def __init__(self, dialogue_id: str, reason: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            stage="dialogue_validation",
            reason=f"Diálogo '{dialogue_id}': {reason}",
            details=details
        )
        self.dialogue_id = dialogue_id


class ScriptParsingError(PodcastError):
    """Erro de parsing de script"""
    
    def __init__(self, line_number: Optional[int], reason: str, details: Optional[Dict[str, Any]] = None):
        stage = f"script_parsing_line_{line_number}" if line_number else "script_parsing"
        super().__init__(
            stage=stage,
            reason=reason,
            details=details
        )
        self.line_number = line_number 