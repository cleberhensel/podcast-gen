"""
🎯 SYNTHESIS SERVICE - Caso de Uso Principal de Síntese
Orquestra o processo completo de síntese TTS usando Clean Architecture

Responsabilidades:
- Coordenar validação, processamento e síntese
- Gerenciar cache e performance
- Aplicar regras de negócio de qualidade
- Monitorar métricas e eventos
"""

import logging
import time
from typing import Optional, List, Dict, Any
import uuid

from ...domain.models.synthesis import SynthesisRequest, SynthesisResult, SynthesisParams
from ...domain.models.voice_profile import VoiceProfile
from ...domain.models.audio import AudioConfig
from ...domain.interfaces.tts_port import ITTSAdapter
from ...domain.interfaces.audio_processor_port import IAudioProcessor
from ...domain.interfaces.text_processor_port import ITextProcessor
from ...domain.interfaces.cache_port import ICacheManager
from ...domain.interfaces.performance_monitor_port import IPerformanceMonitor
from ...domain.interfaces.event_publisher_port import IEventPublisher
from ...domain.exceptions import (
    SynthesisError,
    VoiceValidationError,
    TextProcessingError,
    AudioProcessingError,
    QualityBelowThresholdError
)

logger = logging.getLogger(__name__)


class SynthesisService:
    """
    Service: Síntese de texto para voz
    
    Implementa o caso de uso principal de síntese seguindo Clean Architecture.
    Coordena todos os aspectos da síntese sem depender de implementações específicas.
    """
    
    def __init__(
        self,
        tts_adapter: ITTSAdapter,
        audio_processor: IAudioProcessor,
        text_processor: ITextProcessor,
        cache_manager: Optional[ICacheManager] = None,
        performance_monitor: Optional[IPerformanceMonitor] = None,
        event_publisher: Optional[IEventPublisher] = None
    ):
        """
        Args:
            tts_adapter: Adaptador para engine TTS específico
            audio_processor: Processador de áudio
            text_processor: Processador de texto
            cache_manager: Gerenciador de cache (opcional)
            performance_monitor: Monitor de performance (opcional)
            event_publisher: Publicador de eventos (opcional)
        """
        self.tts_adapter = tts_adapter
        self.audio_processor = audio_processor
        self.text_processor = text_processor
        self.cache_manager = cache_manager
        self.performance_monitor = performance_monitor
        self.event_publisher = event_publisher
        
        # Configurações de qualidade
        self.min_quality_threshold = 0.7
        self.max_retries = 3
        self.enable_quality_check = True
        
        logger.info("🎯 SynthesisService inicializado com sucesso")
    
    def synthesize_text(self, request: SynthesisRequest) -> SynthesisResult:
        """
        Caso de uso principal: Sintetizar texto para voz
        
        Args:
            request: Requisição completa de síntese
            
        Returns:
            Resultado da síntese com áudio e metadados
            
        Raises:
            SynthesisError: Se síntese falhar
            VoiceValidationError: Se voz for inválida
            TextProcessingError: Se processamento de texto falhar
        """
        operation_id = f"synthesis_{request.request_id or uuid.uuid4().hex[:8]}"
        operation_name = "synthesis_text_operation"

        # 📊 Iniciar monitoramento
        if self.performance_monitor and self.performance_monitor.is_enabled():
            self.performance_monitor.start_operation(
                operation_name=operation_id, 
                context={
                    'request_id': request.request_id, 
                    'text_length': len(request.text)
                }
            )
        
        # 📢 Publicar evento de início
        if self.event_publisher and self.event_publisher.is_enabled():
            start_payload = {
                'request_id': request.request_id,
                'text_length': len(request.text),
                'voice_id': request.voice_profile.id,
                'cache_enabled': request.cache_enabled
            }
            self.event_publisher.publish_event("synthesis_started", start_payload)
        
        try:
            logger.info(f"🎯 Iniciando síntese - ID: {operation_id}")
            logger.debug(f"   • Texto: {len(request.text)} chars")
            logger.debug(f"   • Voz: {request.voice_profile.id}")
            logger.debug(f"   • Cache: {'Habilitado' if request.cache_enabled else 'Desabilitado'}")
            
            # 🔍 ETAPA 1: Verificar cache
            cached_result = self._check_cache(request)
            if cached_result:
                logger.info(f"✅ Cache hit - retornando resultado em cache")
                if self.performance_monitor and self.performance_monitor.is_enabled():
                    self.performance_monitor.end_operation(operation_name=operation_id, success=True)
                if self.event_publisher and self.event_publisher.is_enabled():
                    cache_hit_payload = {
                        'request_id': request.request_id,
                        'cache_key': request.get_cache_key(),
                        'duration': cached_result.duration
                    }
                    self.event_publisher.publish_event("synthesis_cache_hit", cache_hit_payload)
                return cached_result
            
            # 🔍 ETAPA 2: Validar prerequisites
            self._validate_prerequisites(request)
            
            # 📝 ETAPA 3: Processar texto
            processed_chunks = self._process_text(request.text)
            
            # 🎤 ETAPA 4: Sintetizar chunks
            synthesis_start_time = time.perf_counter()
            audio_chunks_data = self._synthesize_chunks(
                processed_chunks, 
                request.voice_profile, 
                request.synthesis_params
            )
            actual_synthesis_time = time.perf_counter() - synthesis_start_time
            if self.performance_monitor and self.performance_monitor.is_enabled():
                self.performance_monitor.record_metric(
                    metric_name="actual_tts_synthesis_time", 
                    value=actual_synthesis_time, 
                    context={'operation_id': operation_id, 'unit': 'seconds'}
                )

            # 🔊 ETAPA 5: Processar áudio
            final_audio = self._process_audio(audio_chunks_data['audio_chunks'], AudioConfig())
            
            # 📊 ETAPA 6: Criar resultado
            result = self._create_result(
                final_audio, 
                request, 
                len(processed_chunks),
                audio_chunks_data['successful_chunks_count'],
                actual_synthesis_time
            )
            
            # 🎯 ETAPA 7: Verificar qualidade
            if self.enable_quality_check:
                self._validate_quality(result)
            
            # 💾 ETAPA 8: Armazenar no cache
            if request.cache_enabled and self.cache_manager:
                self._cache_result(request, result)
            
            # 📢 Publicar evento de sucesso
            if self.event_publisher and self.event_publisher.is_enabled():
                completed_payload = {
                    'request_id': request.request_id,
                    'duration': result.duration,
                    'chunks_processed': result.chunks_processed,
                    'successful_chunks': result.successful_chunks,
                    'synthesis_time': result.synthesis_time,
                    'output_size_bytes': len(result.audio_data)
                }
                self.event_publisher.publish_event("synthesis_completed", completed_payload)
            
            logger.info(f"✅ Síntese concluída - ID: {operation_id}")
            logger.info(f"   • Duração: {result.duration:.2f}s")
            logger.info(f"   • Chunks: {result.successful_chunks}/{result.chunks_processed}")
            logger.info(f"   • Tempo real TTS: {actual_synthesis_time:.2f}s")
            logger.info(f"   • Tempo total (serviço): {result.synthesis_time:.2f}s")
            
            if self.performance_monitor and self.performance_monitor.is_enabled():
                self.performance_monitor.end_operation(operation_name=operation_id, success=True)
            return result
            
        except Exception as e:
            logger.error(f"❌ Erro na síntese - ID: {operation_id}: {e}")
            
            # 📢 Publicar evento de erro
            if self.event_publisher and self.event_publisher.is_enabled():
                failed_payload = {
                    'request_id': request.request_id,
                    'error_type': type(e).__name__,
                    'error_message': str(e)
                }
                if hasattr(e, 'context'):
                    failed_payload['error_context'] = getattr(e, 'context')
                self.event_publisher.publish_event("synthesis_failed", failed_payload)
            
            if self.performance_monitor and self.performance_monitor.is_enabled():
                self.performance_monitor.end_operation(operation_name=operation_id, success=False)

            # Re-raise como SynthesisError se não for já uma exceção do domínio
            if not isinstance(e, (SynthesisError, VoiceValidationError, TextProcessingError, AudioProcessingError, QualityBelowThresholdError)):
                raise SynthesisError(
                    message=f"Falha na síntese: {str(e)}",
                    context={'operation_id': operation_id, 'original_error_type': type(e).__name__, 'original_error_message': str(e)}
                ) from e
            
            raise
            
    def _check_cache(self, request: SynthesisRequest) -> Optional[SynthesisResult]:
        """Verifica se existe resultado em cache"""
        if not request.cache_enabled or not self.cache_manager:
            return None
        
        try:
            cache_key = request.get_cache_key()
            cached_audio = self.cache_manager.get_cached_audio(cache_key)
            
            if cached_audio:
                # Recuperar metadados do cache para reconstruir SynthesisResult mais completo
                # Esta parte precisaria que o ICacheManager também armazenasse/recuperasse metadados
                # Por ora, simplificamos.
                cached_metadata = self.cache_manager.get_cached_metadata(cache_key) if hasattr(self.cache_manager, 'get_cached_metadata') else {}
                
                return SynthesisResult(
                    audio_data=cached_audio,
                    duration=cached_metadata.get('duration', request.estimate_duration()),
                    sample_rate=cached_metadata.get('sample_rate', 24000),
                    synthesis_time=0.0,
                    chunks_processed=cached_metadata.get('chunks_processed', 1),
                    successful_chunks=cached_metadata.get('successful_chunks', 1),
                    metadata={'from_cache': True, 'cache_key': cache_key, **cached_metadata.get('user_metadata', {})}
                )
        except Exception as e:
            logger.warning(f"Erro verificando cache: {e}")
        
        return None
    
    def _validate_prerequisites(self, request: SynthesisRequest) -> None:
        """Valida pré-requisitos para síntese"""
        # Validar adaptador TTS
        if not self.tts_adapter.is_available():
            raise SynthesisError("Adaptador TTS não está disponível")
        
        # Validar voice profile
        if not request.voice_profile.validated:
            # Tentar validar o arquivo se ainda não foi validado explicitamente
            if not request.voice_profile.validate_file(): 
                raise VoiceValidationError(
                    voice_id=request.voice_profile.id,
                    validation_errors=request.voice_profile.validation_errors
                )
        
        # Validar compatibilidade da voz com adaptador
        if not self.tts_adapter.validate_voice_compatibility(request.voice_profile):
            raise VoiceValidationError(
                voice_id=request.voice_profile.id,
                validation_errors=["Voz incompatível com adaptador TTS atual"]
            )
    
    def _process_text(self, text: str) -> List[str]:
        """Processa texto para síntese"""
        try:
            # Limpar texto
            cleaned_text = self.text_processor.clean_text(text)
            
            # Segmentar em chunks
            chunks = self.text_processor.segment_text(cleaned_text, max_length=1000)
            
            if not chunks:
                raise TextProcessingError(
                    text_excerpt=text[:100],
                    processing_stage="segmentation",
                    reason="Nenhum chunk válido gerado"
                )
            
            logger.debug(f"📝 Texto processado em {len(chunks)} chunks")
            return chunks
            
        except Exception as e:
            raise TextProcessingError(
                text_excerpt=text[:100],
                processing_stage="processing",
                reason=str(e)
            ) from e
    
    def _synthesize_chunks(
        self, 
        chunks: List[str], 
        voice_profile: VoiceProfile, 
        params: SynthesisParams
    ) -> List[bytes]:
        """Sintetiza chunks de texto individualmente"""
        audio_chunks = []
        successful_chunks = 0
        
        for i, chunk in enumerate(chunks):
            try:
                # Sintetizar chunk com retry
                audio_array = self._synthesize_single_chunk_with_retry(
                    chunk, voice_profile, params, i
                )
                
                # Converter para bytes
                audio_bytes = self.audio_processor.convert_to_bytes(
                    audio_array, 
                    sample_rate=24000
                )
                
                audio_chunks.append(audio_bytes)
                successful_chunks += 1
                
            except Exception as e:
                logger.warning(f"Falha sintetizando chunk {i}: {e}")
                # Continuar com próximo chunk em vez de falhar completamente
                continue
        
        if successful_chunks == 0:
            raise SynthesisError(
                message="Nenhum chunk foi sintetizado com sucesso",
                context={'total_chunks': len(chunks)}
            )
        
        logger.debug(f"🎤 {successful_chunks}/{len(chunks)} chunks sintetizados")
        return audio_chunks
    
    def _synthesize_single_chunk_with_retry(
        self, 
        chunk: str, 
        voice_profile: VoiceProfile, 
        params: SynthesisParams,
        chunk_index: int
    ):
        """Sintetiza um chunk com retry automático"""
        last_error = None
        
        for attempt in range(self.max_retries):
            try:
                return self.tts_adapter.synthesize_chunk(chunk, voice_profile, params)
            except Exception as e:
                last_error = e
                logger.warning(f"Tentativa {attempt + 1}/{self.max_retries} falhou para chunk {chunk_index}: {e}")
                
                if attempt < self.max_retries - 1:
                    time.sleep(0.5 * (attempt + 1))  # Backoff exponencial
        
        raise SynthesisError(
            message=f"Falha sintetizando chunk {chunk_index} após {self.max_retries} tentativas",
            context={'chunk_text': chunk[:50] + '...', 'chunk_index': chunk_index},
            original_error=last_error
        )
    
    def _process_audio(self, audio_chunks: List[bytes], config: AudioConfig) -> bytes:
        """Processa e combina chunks de áudio"""
        try:
            if len(audio_chunks) == 1:
                # Apenas um chunk, aplicar processamento direto
                return audio_chunks[0]
            
            # Combinar múltiplos chunks
            combined_audio = self.audio_processor.concatenate_chunks(
                audio_chunks, 
                pause_duration=config.chunk_pause
            )
            
            # Aplicar processamento adicional se configurado
            if config.apply_enhancement:
                combined_audio = self.audio_processor.apply_enhancement(combined_audio)
            
            return combined_audio
            
        except Exception as e:
            raise AudioProcessingError(
                processing_step="combination",
                reason=str(e),
                audio_info={'chunks_count': len(audio_chunks)}
            ) from e
    
    def _create_result(
        self, 
        audio_data: bytes, 
        request: SynthesisRequest,
        total_chunks: int,
        successful_chunks: int
    ) -> SynthesisResult:
        """Cria resultado da síntese"""
        # Calcular duração estimada
        estimated_duration = request.estimate_duration()
        
        # Criar resultado
        return SynthesisResult(
            audio_data=audio_data,
            duration=estimated_duration,
            sample_rate=24000,
            synthesis_time=time.time(),  # Simplificado para demo
            chunks_processed=total_chunks,
            successful_chunks=successful_chunks,
            metadata={
                'request_id': request.request_id,
                'voice_signature': request.voice_profile.get_signature(),
                'text_stats': request.get_text_stats()
            }
        )
    
    def _validate_quality(self, result: SynthesisResult) -> None:
        """Valida qualidade do resultado"""
        if not result.is_high_quality():
            if result.get_success_rate() < self.min_quality_threshold:
                raise QualityBelowThresholdError(
                    f"Taxa de sucesso muito baixa: {result.get_success_rate():.2f} < {self.min_quality_threshold}"
                )
    
    def _cache_result(self, request: SynthesisRequest, result: SynthesisResult) -> None:
        """Armazena resultado no cache"""
        try:
            cache_key = request.get_cache_key()
            self.cache_manager.cache_audio(
                cache_key=cache_key,
                audio_data=result.audio_data,
                metadata=result.metadata
            )
            logger.debug(f"💾 Resultado armazenado no cache: {cache_key}")
        except Exception as e:
            logger.warning(f"Erro armazenando no cache: {e}")
    
    def configure_quality_settings(
        self, 
        min_threshold: float = 0.7,
        enable_check: bool = True,
        max_retries: int = 3
    ) -> None:
        """Configura parâmetros de qualidade"""
        self.min_quality_threshold = min_threshold
        self.enable_quality_check = enable_check
        self.max_retries = max_retries
        
        logger.info(f"🎯 Configurações de qualidade atualizadas:")
        logger.info(f"   • Threshold mínimo: {min_threshold}")
        logger.info(f"   • Verificação habilitada: {enable_check}")
        logger.info(f"   • Máximo de tentativas: {max_retries}")
    
    def get_service_status(self) -> dict:
        """Retorna status do service"""
        return {
            'tts_adapter_available': self.tts_adapter.is_available(),
            'cache_enabled': self.cache_manager is not None,
            'performance_monitoring': self.performance_monitor is not None,
            'event_publishing': self.event_publisher is not None,
            'quality_settings': {
                'min_threshold': self.min_quality_threshold,
                'check_enabled': self.enable_quality_check,
                'max_retries': self.max_retries
            }
        }
    
    def get_service_info(self) -> Dict[str, Any]:
        """Retorna informações detalhadas do serviço"""
        return {
            'service_name': 'SynthesisService',
            'tts_adapter': {
                'name': type(self.tts_adapter).__name__,
                'available': self.tts_adapter.is_available(),
                'status': 'OK' if self.tts_adapter.is_available() else 'UNAVAILABLE'
            },
            'audio_processor': {
                'name': type(self.audio_processor).__name__,
                'available': self.audio_processor.is_available() if hasattr(self.audio_processor, 'is_available') else True
            },
            'text_processor': {
                'name': type(self.text_processor).__name__,
                'available': self.text_processor.is_available() if hasattr(self.text_processor, 'is_available') else True
            },
            'cache_manager': {
                'enabled': self.cache_manager is not None,
                'name': type(self.cache_manager).__name__ if self.cache_manager else None,
                'available': self.cache_manager.is_enabled() if self.cache_manager else False
            },
            'performance_monitor': {
                'enabled': self.performance_monitor is not None,
                'name': type(self.performance_monitor).__name__ if self.performance_monitor else None
            },
            'event_publisher': {
                'enabled': self.event_publisher is not None,
                'name': type(self.event_publisher).__name__ if self.event_publisher else None
            },
            'quality_settings': {
                'min_threshold': self.min_quality_threshold,
                'check_enabled': self.enable_quality_check,
                'max_retries': self.max_retries
            }
        } 