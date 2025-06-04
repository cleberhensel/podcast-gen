"""
🚨 DOMAIN EXCEPTIONS - Exceções do Domínio CoquiTTS
Exceções específicas das regras de negócio e operações TTS

Hierarquia de exceções seguindo Domain-Driven Design:
- CoquiTTSDomainError: Base para todas as exceções do domínio
- Categorias específicas por tipo de operação
- Contexto rico para debugging e tratamento
"""

from typing import Optional, Dict, Any, List


class CoquiTTSDomainError(Exception):
    """
    Exceção base do domínio CoquiTTS
    
    Todas as exceções de negócio herdam desta classe base.
    Fornece contexto rico para debugging e tratamento de erros.
    """
    
    def __init__(
        self, 
        message: str, 
        error_code: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        suggestions: Optional[List[str]] = None
    ):
        """
        Args:
            message: Mensagem de erro legível
            error_code: Código único para categorização
            context: Contexto adicional (parâmetros, estado, etc.)
            suggestions: Sugestões para resolver o problema
        """
        super().__init__(message)
        self.message = message
        self.error_code = error_code or self.__class__.__name__
        self.context = context or {}
        self.suggestions = suggestions or []
    
    def __str__(self) -> str:
        return f"[{self.error_code}] {self.message}"
    
    def to_dict(self) -> Dict[str, Any]:
        """Converte exceção para dicionário para logging/serialização"""
        return {
            'error_type': self.__class__.__name__,
            'error_code': self.error_code,
            'message': self.message,
            'context': self.context,
            'suggestions': self.suggestions
        }


# 🎤 EXCEÇÕES DE VALIDAÇÃO DE VOZ

class VoiceValidationError(CoquiTTSDomainError):
    """Erro na validação de arquivo de voz ou perfil"""
    
    def __init__(
        self, 
        message: str, 
        voice_path: Optional[str] = None,
        validation_errors: Optional[List[str]] = None,
        **kwargs
    ):
        context = kwargs.get('context', {})
        if voice_path:
            context['voice_path'] = voice_path
        if validation_errors:
            context['validation_errors'] = validation_errors
        
        suggestions = kwargs.get('suggestions', [])
        if not suggestions:
            suggestions = [
                "Verifique se o arquivo existe e está acessível",
                "Confirme que o formato é WAV, MP3 ou FLAC",
                "Certifique-se de que o arquivo tem pelo menos 0.5 segundos",
                "Verifique se o arquivo não está corrompido"
            ]
        
        super().__init__(
            message=message,
            error_code="VOICE_VALIDATION_ERROR",
            context=context,
            suggestions=suggestions
        )


class VoiceFileNotFoundError(VoiceValidationError):
    """Arquivo de voz não encontrado"""
    
    def __init__(self, voice_path: str):
        super().__init__(
            message=f"Arquivo de voz não encontrado: {voice_path}",
            voice_path=voice_path,
            error_code="VOICE_FILE_NOT_FOUND",
            suggestions=[
                "Verifique se o caminho está correto",
                "Confirme que o arquivo existe no sistema",
                "Verifique permissões de acesso ao arquivo"
            ]
        )


class VoiceFormatNotSupportedError(VoiceValidationError):
    """Formato de arquivo de voz não suportado"""
    
    def __init__(self, voice_path: str, format_detected: str):
        super().__init__(
            message=f"Formato de voz não suportado: {format_detected}",
            voice_path=voice_path,
            context={'format_detected': format_detected},
            error_code="VOICE_FORMAT_NOT_SUPPORTED",
            suggestions=[
                "Use arquivos WAV, MP3 ou FLAC",
                "Converta o arquivo para um formato suportado",
                "Verifique se o arquivo não está corrompido"
            ]
        )


class VoiceQualityTooLowError(VoiceValidationError):
    """Qualidade da voz muito baixa para síntese"""
    
    def __init__(self, voice_path: str, quality_score: float, min_quality: float = 0.5):
        super().__init__(
            message=f"Qualidade da voz muito baixa: {quality_score:.2f} (mínimo {min_quality:.2f})",
            voice_path=voice_path,
            context={
                'quality_score': quality_score,
                'min_quality': min_quality
            },
            error_code="VOICE_QUALITY_TOO_LOW",
            suggestions=[
                "Use um arquivo de áudio com melhor qualidade",
                "Certifique-se de que o áudio está claro e sem ruído",
                "Evite arquivos muito comprimidos",
                "Use gravações com pelo menos 16kHz de sample rate"
            ]
        )


# 🎚️ EXCEÇÕES DE SÍNTESE

class SynthesisError(CoquiTTSDomainError):
    """Erro durante processo de síntese TTS"""
    
    def __init__(
        self, 
        message: str,
        text_chunk: Optional[str] = None,
        voice_id: Optional[str] = None,
        attempt_number: Optional[int] = None,
        **kwargs
    ):
        context = kwargs.get('context', {})
        if text_chunk:
            context['text_chunk'] = text_chunk[:100] + "..." if len(text_chunk) > 100 else text_chunk
        if voice_id:
            context['voice_id'] = voice_id
        if attempt_number:
            context['attempt_number'] = attempt_number
        
        super().__init__(
            message=message,
            error_code="SYNTHESIS_ERROR",
            context=context,
            **kwargs
        )


class TextTooLongError(SynthesisError):
    """Texto muito longo para síntese em uma única operação"""
    
    def __init__(self, text_length: int, max_length: int):
        super().__init__(
            message=f"Texto muito longo: {text_length} chars (máximo {max_length})",
            context={
                'text_length': text_length,
                'max_length': max_length
            },
            error_code="TEXT_TOO_LONG",
            suggestions=[
                "Divida o texto em chunks menores",
                "Use a funcionalidade de segmentação automática",
                "Considere processar o texto em partes"
            ]
        )


class SynthesisTimeoutError(SynthesisError):
    """Timeout durante síntese TTS"""
    
    def __init__(self, timeout_seconds: float, chunk_index: Optional[int] = None):
        message = f"Timeout na síntese após {timeout_seconds}s"
        if chunk_index is not None:
            message += f" (chunk {chunk_index})"
        
        super().__init__(
            message=message,
            context={
                'timeout_seconds': timeout_seconds,
                'chunk_index': chunk_index
            },
            error_code="SYNTHESIS_TIMEOUT",
            suggestions=[
                "Reduza o tamanho dos chunks de texto",
                "Verifique se o modelo está funcionando corretamente",
                "Considere usar configurações mais rápidas",
                "Verifique recursos do sistema (CPU/GPU/RAM)"
            ]
        )


class ModelNotInitializedError(SynthesisError):
    """Modelo TTS não foi inicializado corretamente"""
    
    def __init__(self, model_name: Optional[str] = None):
        message = "Modelo TTS não inicializado"
        if model_name:
            message += f": {model_name}"
        
        super().__init__(
            message=message,
            context={'model_name': model_name},
            error_code="MODEL_NOT_INITIALIZED",
            suggestions=[
                "Inicialize o modelo antes de usar",
                "Verifique se o modelo foi carregado corretamente",
                "Confirme que as dependências estão instaladas",
                "Verifique logs de inicialização"
            ]
        )


# 🔊 EXCEÇÕES DE PROCESSAMENTO DE ÁUDIO

class AudioProcessingError(CoquiTTSDomainError):
    """Erro no processamento de áudio"""
    
    def __init__(
        self, 
        message: str,
        operation: Optional[str] = None,
        audio_info: Optional[Dict[str, Any]] = None,
        **kwargs
    ):
        context = kwargs.get('context', {})
        if operation:
            context['operation'] = operation
        if audio_info:
            context.update(audio_info)
        
        super().__init__(
            message=message,
            error_code="AUDIO_PROCESSING_ERROR",
            context=context,
            **kwargs
        )


class AudioFormatError(AudioProcessingError):
    """Erro de formato de áudio"""
    
    def __init__(self, expected_format: str, actual_format: str):
        super().__init__(
            message=f"Formato de áudio incorreto: esperado {expected_format}, recebido {actual_format}",
            context={
                'expected_format': expected_format,
                'actual_format': actual_format
            },
            error_code="AUDIO_FORMAT_ERROR",
            suggestions=[
                "Verifique o formato do áudio de entrada",
                "Use conversão de formato se necessário",
                "Confirme que os parâmetros de áudio estão corretos"
            ]
        )


class AudioTooShortError(AudioProcessingError):
    """Áudio muito curto para processamento"""
    
    def __init__(self, duration: float, min_duration: float):
        super().__init__(
            message=f"Áudio muito curto: {duration:.2f}s (mínimo {min_duration:.2f}s)",
            context={
                'duration': duration,
                'min_duration': min_duration
            },
            error_code="AUDIO_TOO_SHORT",
            suggestions=[
                "Use texto mais longo para gerar áudio maior",
                "Verifique se o texto foi processado corretamente",
                "Confirme que a síntese foi bem-sucedida"
            ]
        )


class AudioConcatenationError(AudioProcessingError):
    """Erro ao concatenar chunks de áudio"""
    
    def __init__(self, chunk_count: int, failed_chunks: List[int]):
        super().__init__(
            message=f"Falha ao concatenar {len(failed_chunks)} de {chunk_count} chunks",
            context={
                'chunk_count': chunk_count,
                'failed_chunks': failed_chunks
            },
            error_code="AUDIO_CONCATENATION_ERROR",
            suggestions=[
                "Verifique se todos os chunks foram gerados corretamente",
                "Confirme que os formatos de áudio são compatíveis",
                "Tente processar chunks individuais primeiro"
            ]
        )


# 📝 EXCEÇÕES DE PROCESSAMENTO DE TEXTO

class TextProcessingError(CoquiTTSDomainError):
    """Erro no processamento de texto"""
    
    def __init__(
        self, 
        message: str,
        text_snippet: Optional[str] = None,
        operation: Optional[str] = None,
        **kwargs
    ):
        context = kwargs.get('context', {})
        if text_snippet:
            # Limitar tamanho do snippet para logs
            context['text_snippet'] = text_snippet[:200] + "..." if len(text_snippet) > 200 else text_snippet
        if operation:
            context['operation'] = operation
        
        super().__init__(
            message=message,
            error_code="TEXT_PROCESSING_ERROR",
            context=context,
            **kwargs
        )


class TextCleaningError(TextProcessingError):
    """Erro na limpeza/normalização de texto"""
    
    def __init__(self, text_snippet: str, cleaning_step: str):
        super().__init__(
            message=f"Erro na limpeza de texto na etapa: {cleaning_step}",
            text_snippet=text_snippet,
            operation=cleaning_step,
            error_code="TEXT_CLEANING_ERROR",
            suggestions=[
                "Verifique se o texto contém caracteres especiais problemáticos",
                "Tente pré-processar o texto manualmente",
                "Remova caracteres não suportados"
            ]
        )


class TextSegmentationError(TextProcessingError):
    """Erro na segmentação de texto"""
    
    def __init__(self, text_length: int, max_chunk_length: int):
        super().__init__(
            message=f"Erro ao segmentar texto de {text_length} chars com limite {max_chunk_length}",
            context={
                'text_length': text_length,
                'max_chunk_length': max_chunk_length
            },
            error_code="TEXT_SEGMENTATION_ERROR",
            suggestions=[
                "Aumente o tamanho máximo dos chunks",
                "Verifique se o texto contém pontuação adequada",
                "Considere segmentação manual"
            ]
        )


# ⚙️ EXCEÇÕES DE CONFIGURAÇÃO

class ConfigurationError(CoquiTTSDomainError):
    """Erro de configuração de parâmetros"""
    
    def __init__(
        self, 
        message: str,
        parameter_name: Optional[str] = None,
        parameter_value: Optional[Any] = None,
        valid_range: Optional[str] = None,
        **kwargs
    ):
        context = kwargs.get('context', {})
        if parameter_name:
            context['parameter_name'] = parameter_name
        if parameter_value is not None:
            context['parameter_value'] = parameter_value
        if valid_range:
            context['valid_range'] = valid_range
        
        super().__init__(
            message=message,
            error_code="CONFIGURATION_ERROR",
            context=context,
            **kwargs
        )


class InvalidParameterError(ConfigurationError):
    """Parâmetro com valor inválido"""
    
    def __init__(self, parameter_name: str, value: Any, valid_range: str):
        super().__init__(
            message=f"Parâmetro '{parameter_name}' inválido: {value} (válido: {valid_range})",
            parameter_name=parameter_name,
            parameter_value=value,
            valid_range=valid_range,
            error_code="INVALID_PARAMETER",
            suggestions=[
                f"Use um valor dentro do range: {valid_range}",
                "Consulte a documentação para valores válidos",
                "Verifique se o tipo do parâmetro está correto"
            ]
        )


class PresetNotFoundError(ConfigurationError):
    """Preset de configuração não encontrado"""
    
    def __init__(self, preset_name: str, available_presets: List[str]):
        super().__init__(
            message=f"Preset '{preset_name}' não encontrado",
            context={
                'preset_name': preset_name,
                'available_presets': available_presets
            },
            error_code="PRESET_NOT_FOUND",
            suggestions=[
                f"Use um dos presets disponíveis: {', '.join(available_presets)}",
                "Verifique se o nome do preset está correto",
                "Considere criar um preset customizado"
            ]
        )


# 🎯 EXCEÇÕES DE QUALIDADE

class QualityError(CoquiTTSDomainError):
    """Erro relacionado à qualidade de áudio ou síntese"""
    
    def __init__(
        self, 
        message: str,
        quality_score: Optional[float] = None,
        quality_threshold: Optional[float] = None,
        **kwargs
    ):
        context = kwargs.get('context', {})
        if quality_score is not None:
            context['quality_score'] = quality_score
        if quality_threshold is not None:
            context['quality_threshold'] = quality_threshold
        
        super().__init__(
            message=message,
            error_code="QUALITY_ERROR",
            context=context,
            **kwargs
        )


class QualityBelowThresholdError(QualityError):
    """Qualidade do resultado abaixo do threshold mínimo"""
    
    def __init__(self, quality_score: float, threshold: float):
        super().__init__(
            message=f"Qualidade abaixo do threshold: {quality_score:.2f} < {threshold:.2f}",
            quality_score=quality_score,
            quality_threshold=threshold,
            error_code="QUALITY_BELOW_THRESHOLD",
            suggestions=[
                "Use configurações de qualidade mais alta",
                "Verifique a qualidade do arquivo de voz de referência",
                "Tente ajustar parâmetros de síntese",
                "Use um texto mais adequado para síntese"
            ]
        )


# 🔄 EXCEÇÕES DE CACHE E PERFORMANCE

class CacheError(CoquiTTSDomainError):
    """Erro relacionado ao sistema de cache"""
    
    def __init__(self, message: str, cache_key: Optional[str] = None, **kwargs):
        context = kwargs.get('context', {})
        if cache_key:
            context['cache_key'] = cache_key
        
        super().__init__(
            message=message,
            error_code="CACHE_ERROR",
            context=context,
            **kwargs
        )


class PerformanceError(CoquiTTSDomainError):
    """Erro relacionado à performance do sistema"""
    
    def __init__(
        self, 
        message: str,
        operation_time: Optional[float] = None,
        timeout_threshold: Optional[float] = None,
        **kwargs
    ):
        context = kwargs.get('context', {})
        if operation_time is not None:
            context['operation_time'] = operation_time
        if timeout_threshold is not None:
            context['timeout_threshold'] = timeout_threshold
        
        super().__init__(
            message=message,
            error_code="PERFORMANCE_ERROR",
            context=context,
            **kwargs
        ) 