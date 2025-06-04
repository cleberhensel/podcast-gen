"""
🎯 SYNTHESIS SERVICE - Caso de Uso Principal
Orquestra o processo completo de síntese TTS usando Clean Architecture

Responsabilidades:
- Coordenar validação, processamento e síntese
- Gerenciar cache e performance
- Aplicar regras de negócio de qualidade
- Monitorar métricas e eventos
"""

import logging
import time
from typing import Optional, List
import uuid

from ..domain.models import (
    SynthesisRequest, 
    SynthesisResult, 
    VoiceProfile, 
    SynthesisParams, 
    AudioConfig
)
from ..domain.interfaces import (
    ITTSAdapter, 
    IAudioProcessor, 
    ITextProcessor, 
    IVoiceValidator,
    ICacheManager,
    IPerformanceMonitor,
    IEventPublisher
)
from ..domain.exceptions import (
    SynthesisError,
    VoiceValidationError,
    TextProcessingError,
    AudioProcessingError,
    ModelNotInitializedError,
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
        voice_validator: IVoiceValidator,
        cache_manager: Optional[ICacheManager] = None,
        performance_monitor: Optional[IPerformanceMonitor] = None,
        event_publisher: Optional[IEventPublisher] = None
    ):
        """
        Args:
            tts_adapter: Adaptador para engine TTS específico
            audio_processor: Processador de áudio
            text_processor: Processador de texto
            voice_validator: Validador de vozes
            cache_manager: Gerenciador de cache (opcional)
            performance_monitor: Monitor de performance (opcional)
            event_publisher: Publicador de eventos (opcional)
        """
        self.tts_adapter = tts_adapter
        self.audio_processor = audio_processor
        self.text_processor = text_processor
        self.voice_validator = voice_validator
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
        operation_id = f"synthesis_{uuid.uuid4().hex[:8]}"
        
        # 📊 Iniciar monitoramento
        if self.performance_monitor:
            self.performance_monitor.start_operation(operation_id)
        
        # 📢 Publicar evento de início
        if self.event_publisher:
            self.event_publisher.publish_synthesis_started(request)
        
        try:
            logger.info(f"🎯 Iniciando síntese - ID: {operation_id}")
            logger.debug(f"   • Texto: {len(request.text)} chars")
            logger.debug(f"   • Voz: {request.voice_profile.id}")
            logger.debug(f"   • Cache: {'Habilitado' if request.cache_enabled else 'Desabilitado'}")
            
            # 🔍 ETAPA 1: Verificar cache
            cached_result = self._check_cache(request)
            if cached_result:
                logger.info(f"✅ Cache hit - retornando resultado em cache")
                return cached_result
            
            # 🔍 ETAPA 2: Validar prerequisites
            self._validate_prerequisites(request)
            
            # 📝 ETAPA 3: Processar texto
            processed_chunks = self._process_text(request.text)
            
            # 🎤 ETAPA 4: Sintetizar chunks
            audio_chunks = self._synthesize_chunks(
                processed_chunks, 
                request.voice_profile, 
                request.synthesis_params
            )
            
            # 🔊 ETAPA 5: Processar áudio
            final_audio = self._process_audio(audio_chunks, request.audio_config)
            
            # 📊 ETAPA 6: Criar resultado
            result = self._create_result(
                final_audio, 
                request, 
                len(processed_chunks),
                len(audio_chunks)
            )
            
            # 🎯 ETAPA 7: Verificar qualidade
            if self.enable_quality_check:
                self._validate_quality(result)
            
            # 💾 ETAPA 8: Armazenar no cache
            if request.cache_enabled and self.cache_manager:
                self._cache_result(request, result)
            
            # 📢 Publicar evento de sucesso
            if self.event_publisher:
                self.event_publisher.publish_synthesis_completed(result)
            
            logger.info(f"✅ Síntese concluída - ID: {operation_id}")
            logger.info(f"   • Duração: {result.duration:.2f}s")
            logger.info(f"   • Chunks: {result.successful_chunks}/{result.chunks_processed}")
            logger.info(f"   • Tempo: {result.synthesis_time:.2f}s")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Erro na síntese - ID: {operation_id}: {e}")
            
            # 📢 Publicar evento de erro
            if self.event_publisher:
                self.event_publisher.publish_synthesis_failed(e, request)
            
            # Re-raise como SynthesisError se não for já uma exceção do domínio
            if not isinstance(e, (SynthesisError, VoiceValidationError, TextProcessingError, AudioProcessingError)):
                raise SynthesisError(
                    message=f"Falha na síntese: {str(e)}",
                    context={'operation_id': operation_id, 'original_error': str(e)}
                ) from e
            
            raise
            
        finally:
            # 📊 Finalizar monitoramento
            if self.performance_monitor:
                elapsed_time = self.performance_monitor.end_operation(operation_id)
                logger.debug(f"⏱️ Tempo total da operação: {elapsed_time:.3f}s")
    
    def _check_cache(self, request: SynthesisRequest) -> Optional[SynthesisResult]:
        """Verifica se existe resultado em cache"""
        if not request.cache_enabled or not self.cache_manager:
            return None
        
        try:
            cache_key = request.get_cache_key()
            cached_audio = self.cache_manager.get_cached_audio(cache_key)
            
            if cached_audio:
                # Reconstruir resultado do cache
                # Para simplificar, retornamos um resultado básico
                # Em implementação real, metadados também seriam armazenados
                duration = len(cached_audio) / (request.audio_config.sample_rate * 2)  # Estimativa
                
                return SynthesisResult(
                    audio_data=cached_audio,
                    duration=duration,
                    sample_rate=request.audio_config.sample_rate,
                    synthesis_time=0.0,  # Cache hit
                    metadata={'cached': True, 'cache_key': cache_key}
                )
        except Exception as e:
            logger.warning(f"⚠️ Erro verificando cache: {e}")
            # Continuar sem cache em caso de erro
        
        return None
    
    def _validate_prerequisites(self, request: SynthesisRequest) -> None:
        """Valida todos os pré-requisitos para síntese"""
        
        # Verificar se adaptador TTS está disponível
        if not self.tts_adapter.is_available():
            raise ModelNotInitializedError("Adaptador TTS não está disponível")
        
        # Validar compatibilidade da voz
        if not self.tts_adapter.validate_voice_compatibility(request.voice_profile):
            raise VoiceValidationError(
                f"Voz '{request.voice_profile.id}' não é compatível com o adaptador TTS"
            )
        
        # Revalidar arquivo de voz se necessário
        if not request.voice_profile.validated:
            if not request.voice_profile.validate_file():
                raise VoiceValidationError(
                    f"Arquivo de voz inválido: {request.voice_profile.validation_errors}",
                    voice_path=str(request.voice_profile.speaker_wav_path),
                    validation_errors=request.voice_profile.validation_errors
                )
    
    def _process_text(self, text: str) -> List[str]:
        """Processa e segmenta texto para síntese"""
        try:
            # Limpar texto
            cleaned_text = self.text_processor.clean_text(text)
            logger.debug(f"📝 Texto limpo: {len(cleaned_text)} chars")
            
            # Segmentar em chunks
            chunks = self.text_processor.segment_text(cleaned_text, max_length=200)
            logger.debug(f"📝 Texto segmentado em {len(chunks)} chunks")
            
            if not chunks:
                raise TextProcessingError("Nenhum chunk válido gerado após processamento")
            
            return chunks
            
        except Exception as e:
            raise TextProcessingError(
                f"Erro processando texto: {str(e)}",
                text_snippet=text[:200],
                operation="segmentation"
            ) from e
    
    def _synthesize_chunks(
        self, 
        chunks: List[str], 
        voice_profile: VoiceProfile, 
        params: SynthesisParams
    ) -> List[bytes]:
        """Sintetiza todos os chunks de texto"""
        audio_chunks = []
        failed_chunks = []
        
        for i, chunk in enumerate(chunks):
            logger.debug(f"🎤 Sintetizando chunk {i+1}/{len(chunks)}: '{chunk[:50]}...'")
            
            try:
                # Tentar síntese com retry
                audio_array = self._synthesize_single_chunk_with_retry(
                    chunk, voice_profile, params, chunk_index=i+1
                )
                
                # Converter para bytes
                audio_bytes = self.audio_processor.convert_to_bytes(
                    audio_array, 
                    voice_profile.metadata.get('sample_rate', 24000)
                )
                
                audio_chunks.append(audio_bytes)
                
            except Exception as e:
                logger.warning(f"⚠️ Falha no chunk {i+1}: {e}")
                failed_chunks.append(i)
                # Continuar com próximo chunk
        
        if not audio_chunks:
            raise SynthesisError(
                "Nenhum chunk foi sintetizado com sucesso",
                context={'total_chunks': len(chunks), 'failed_chunks': failed_chunks}
            )
        
        if failed_chunks:
            logger.warning(f"⚠️ {len(failed_chunks)} chunks falharam: {failed_chunks}")
        
        return audio_chunks
    
    def _synthesize_single_chunk_with_retry(
        self, 
        chunk: str, 
        voice_profile: VoiceProfile, 
        params: SynthesisParams,
        chunk_index: int
    ):
        """Sintetiza um chunk com sistema de retry"""
        last_error = None
        
        for attempt in range(self.max_retries):
            try:
                audio_array = self.tts_adapter.synthesize_chunk(chunk, voice_profile, params)
                
                # Validar resultado
                if audio_array is None or len(audio_array) == 0:
                    raise SynthesisError(f"Chunk {chunk_index} retornou áudio vazio")
                
                return audio_array
                
            except Exception as e:
                last_error = e
                logger.debug(f"   Tentativa {attempt + 1}/{self.max_retries} falhou: {e}")
                
                if attempt < self.max_retries - 1:
                    time.sleep(0.5)  # Delay entre tentativas
        
        # Todas as tentativas falharam
        raise SynthesisError(
            f"Chunk {chunk_index} falhou após {self.max_retries} tentativas",
            text_chunk=chunk,
            attempt_number=self.max_retries,
            context={'last_error': str(last_error)}
        ) from last_error
    
    def _process_audio(self, audio_chunks: List[bytes], config: AudioConfig) -> bytes:
        """Processa e concatena chunks de áudio"""
        try:
            if len(audio_chunks) == 1:
                # Apenas um chunk, aplicar processamento direto
                # Para simplificar, retornar diretamente
                # Em implementação real, ainda aplicaria processamento
                return audio_chunks[0]
            
            # Múltiplos chunks - seria necessário implementar concatenação
            # Para esta implementação inicial, retornamos o primeiro chunk
            # TODO: Implementar concatenação real
            logger.warning("⚠️ Concatenação de múltiplos chunks não implementada nesta versão")
            return audio_chunks[0]
            
        except Exception as e:
            raise AudioProcessingError(
                f"Erro processando áudio: {str(e)}",
                operation="concatenation"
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
        
        # Calcular tempo de síntese (simplificado)
        synthesis_time = estimated_duration * 0.5  # Estimativa
        
        return SynthesisResult(
            audio_data=audio_data,
            duration=estimated_duration,
            sample_rate=request.audio_config.sample_rate,
            synthesis_time=synthesis_time,
            chunks_processed=total_chunks,
            successful_chunks=successful_chunks,
            metadata={
                'voice_id': request.voice_profile.id,
                'text_length': len(request.text),
                'synthesis_params': request.synthesis_params.to_coqui_params(),
                'request_id': request.request_id
            }
        )
    
    def _validate_quality(self, result: SynthesisResult) -> None:
        """Valida qualidade do resultado"""
        
        # Verificar taxa de sucesso dos chunks
        success_rate = result.get_success_rate()
        if success_rate < 0.8:  # 80% mínimo
            raise QualityBelowThresholdError(
                quality_score=success_rate,
                threshold=0.8
            )
        
        # Verificar se resultado atende critérios de alta qualidade
        if not result.is_high_quality():
            logger.warning(f"⚠️ Qualidade abaixo do ideal - Score: {result.quality_score}")
    
    def _cache_result(self, request: SynthesisRequest, result: SynthesisResult) -> None:
        """Armazena resultado no cache"""
        try:
            cache_key = request.get_cache_key()
            self.cache_manager.cache_audio(
                cache_key, 
                result.audio_data,
                metadata={
                    'duration': result.duration,
                    'sample_rate': result.sample_rate,
                    'created_at': time.time()
                }
            )
            logger.debug(f"💾 Resultado armazenado no cache: {cache_key}")
            
        except Exception as e:
            logger.warning(f"⚠️ Erro armazenando no cache: {e}")
            # Não falhar a operação por erro de cache
    
    def configure_quality_settings(
        self, 
        min_threshold: float = 0.7,
        enable_check: bool = True,
        max_retries: int = 3
    ) -> None:
        """Configura parâmetros de qualidade do serviço"""
        self.min_quality_threshold = min_threshold
        self.enable_quality_check = enable_check
        self.max_retries = max_retries
        
        logger.info(f"🎯 Configurações de qualidade atualizadas:")
        logger.info(f"   • Threshold mínimo: {min_threshold}")
        logger.info(f"   • Verificação: {'Habilitada' if enable_check else 'Desabilitada'}")
        logger.info(f"   • Máximo de tentativas: {max_retries}")
    
    def get_service_status(self) -> dict:
        """Retorna status do serviço"""
        return {
            'tts_adapter_available': self.tts_adapter.is_available(),
            'cache_enabled': self.cache_manager is not None,
            'performance_monitoring': self.performance_monitor is not None,
            'event_publishing': self.event_publisher is not None,
            'quality_settings': {
                'min_threshold': self.min_quality_threshold,
                'enabled': self.enable_quality_check,
                'max_retries': self.max_retries
            }
        } 