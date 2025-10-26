"""
⚠️ SYNTHESIS EXCEPTIONS - Exceções de Síntese TTS
Exceções específicas para operações de síntese de voz
"""

from typing import Dict, Any, Optional, List


class SynthesisError(Exception):
    """
    Exceção base para erros de síntese TTS
    Representa falhas no processo de síntese de voz
    """
    
    def __init__(
        self, 
        message: str, 
        context: Optional[Dict[str, Any]] = None,
        original_error: Optional[Exception] = None
    ):
        super().__init__(message)
        self.message = message
        self.context = context or {}
        self.original_error = original_error
    
    def __str__(self) -> str:
        base_msg = f"SynthesisError: {self.message}"
        if self.context:
            context_str = ", ".join([f"{k}={v}" for k, v in self.context.items()])
            base_msg += f" (Context: {context_str})"
        if self.original_error:
            base_msg += f" (Caused by: {self.original_error})"
        return base_msg


class VoiceValidationError(SynthesisError):
    """
    Erro de validação de perfil de voz
    Lançado quando um perfil de voz é inválido ou incompatível
    """
    
    def __init__(
        self, 
        voice_id: str, 
        validation_errors: List[str],
        context: Optional[Dict[str, Any]] = None
    ):
        self.voice_id = voice_id
        self.validation_errors = validation_errors
        
        message = f"Voz '{voice_id}' falhou na validação: {', '.join(validation_errors)}"
        super().__init__(message, context)


class TextProcessingError(SynthesisError):
    """
    Erro no processamento de texto
    Lançado quando texto não pode ser processado para síntese
    """
    
    def __init__(
        self, 
        text_excerpt: str, 
        processing_stage: str,
        reason: str,
        context: Optional[Dict[str, Any]] = None
    ):
        self.text_excerpt = text_excerpt[:100] + "..." if len(text_excerpt) > 100 else text_excerpt
        self.processing_stage = processing_stage
        self.reason = reason
        
        message = f"Erro processando texto na etapa '{processing_stage}': {reason}"
        super().__init__(message, context)


class AudioProcessingError(SynthesisError):
    """
    Erro no processamento de áudio
    Lançado quando áudio não pode ser processado ou convertido
    """
    
    def __init__(
        self, 
        processing_step: str,
        reason: str,
        audio_info: Optional[Dict[str, Any]] = None,
        context: Optional[Dict[str, Any]] = None
    ):
        self.processing_step = processing_step
        self.reason = reason
        self.audio_info = audio_info or {}
        
        message = f"Erro processando áudio na etapa '{processing_step}': {reason}"
        super().__init__(message, context)


class TTSAdapterError(SynthesisError):
    """
    Erro específico do adaptador TTS
    Lançado quando engine TTS específico falha
    """
    
    def __init__(
        self, 
        adapter_name: str,
        operation: str,
        reason: str,
        context: Optional[Dict[str, Any]] = None,
        original_error: Optional[Exception] = None
    ):
        self.adapter_name = adapter_name
        self.operation = operation
        self.reason = reason
        
        message = f"Adaptador '{adapter_name}' falhou na operação '{operation}': {reason}"
        super().__init__(message, context, original_error)


class TTSInitializationError(TTSAdapterError):
    """
    Erro na inicialização do adaptador TTS
    Lançado quando adaptador não pode ser inicializado
    """
    
    def __init__(
        self, 
        adapter_name: str,
        initialization_step: str,
        reason: str,
        required_dependencies: Optional[List[str]] = None,
        context: Optional[Dict[str, Any]] = None
    ):
        self.initialization_step = initialization_step
        self.required_dependencies = required_dependencies or []
        
        message = f"Falha inicializando '{adapter_name}' na etapa '{initialization_step}': {reason}"
        if self.required_dependencies:
            message += f" (Dependências requeridas: {', '.join(self.required_dependencies)})"
        
        super().__init__(adapter_name, "initialization", message, context)


class VoiceNotAvailableError(TTSAdapterError):
    """
    Erro quando voz específica não está disponível
    Lançado quando voz solicitada não existe ou não pode ser carregada
    """
    
    def __init__(
        self, 
        voice_id: str,
        adapter_name: str,
        available_voices: Optional[List[str]] = None,
        context: Optional[Dict[str, Any]] = None
    ):
        self.voice_id = voice_id
        self.available_voices = available_voices or []
        
        message = f"Voz '{voice_id}' não disponível"
        if self.available_voices:
            message += f" (Vozes disponíveis: {', '.join(self.available_voices[:5])}{'...' if len(self.available_voices) > 5 else ''})"
        
        super().__init__(adapter_name, "voice_selection", message, context)


class ModelNotInitializedError(TTSAdapterError):
    """
    Erro quando modelo TTS não foi inicializado
    Lançado quando tentativa de síntese é feita sem modelo carregado
    """
    
    def __init__(
        self, 
        adapter_name: str,
        model_type: str = "TTS",
        context: Optional[Dict[str, Any]] = None
    ):
        self.model_type = model_type
        
        message = f"Modelo {model_type} não foi inicializado"
        super().__init__(adapter_name, "synthesis", message, context)


class SynthesisTimeoutError(SynthesisError):
    """
    Erro de timeout na síntese
    Lançado quando síntese demora mais que o tempo limite
    """
    
    def __init__(
        self, 
        timeout_seconds: float,
        text_length: int,
        adapter_name: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ):
        self.timeout_seconds = timeout_seconds
        self.text_length = text_length
        self.adapter_name = adapter_name
        
        message = f"Síntese excedeu timeout de {timeout_seconds}s para texto de {text_length} caracteres"
        if adapter_name:
            message += f" usando adaptador '{adapter_name}'"
        
        super().__init__(message, context)


class InsufficientResourcesError(SynthesisError):
    """
    Erro de recursos insuficientes
    Lançado quando não há recursos suficientes para operação
    """
    
    def __init__(
        self, 
        resource_type: str,  # "memory", "disk", "gpu", etc.
        required: str,
        available: str,
        context: Optional[Dict[str, Any]] = None
    ):
        self.resource_type = resource_type
        self.required = required
        self.available = available
        
        message = f"Recursos insuficientes ({resource_type}): necessário {required}, disponível {available}"
        super().__init__(message, context)


class CacheError(SynthesisError):
    """
    Erro de cache
    Lançado quando operações de cache falham
    """
    
    def __init__(
        self, 
        operation: str,  # "read", "write", "clear", etc.
        cache_key: str,
        reason: str,
        context: Optional[Dict[str, Any]] = None
    ):
        self.operation = operation
        self.cache_key = cache_key
        self.reason = reason
        
        message = f"Erro de cache na operação '{operation}' para chave '{cache_key}': {reason}"
        super().__init__(message, context) 