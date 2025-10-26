"""
🎙️ PODCAST GENERATION SERVICE
Serviço de aplicação para geração completa de podcasts
"""

import logging
import time
from pathlib import Path
from typing import Dict, Any, Optional, Callable, List
from dataclasses import dataclass

from ...domain.models.podcast import Podcast
from ...domain.models.audio import AudioConfig, QualityPreset, AudioFormat
from ...domain.interfaces.performance_monitor_port import IPerformanceMonitor
from ...domain.interfaces.event_publisher_port import IEventPublisher
from .synthesis_service import SynthesisService
from ...domain.exceptions import PodcastError
from ...domain.models.synthesis import SynthesisRequest, SynthesisParams

logger = logging.getLogger(__name__)


@dataclass
class PodcastGenerationResult:
    """Resultado da geração de podcast"""
    success: bool
    output_path: Optional[Path] = None
    total_duration: float = 0.0
    generation_time: float = 0.0
    errors: List[str] = None
    warnings: List[str] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []
        if self.warnings is None:
            self.warnings = []
        if self.metadata is None:
            self.metadata = {}


class PodcastGenerationService:
    """
    Serviço de geração de podcast
    
    Responsabilidades:
    - Orquestrar processo completo de geração
    - Coordenar síntese de múltiplos diálogos
    - Gerenciar progresso e feedback
    - Validar qualidade final
    - Produzir arquivo final
    """
    
    def __init__(
        self,
        synthesis_service: SynthesisService,
        performance_monitor: Optional[IPerformanceMonitor] = None,
        event_publisher: Optional[IEventPublisher] = None,
        output_directory: Optional[Path] = None
    ):
        self.synthesis_service = synthesis_service
        self.performance_monitor = performance_monitor
        self.event_publisher = event_publisher
        self.output_directory = output_directory or Path("output")
        
        # Configurações padrão
        self.default_output_format = "wav"
        self.enable_quality_validation = True
        self.enable_parallel_synthesis = False  # Para implementação futura
        
        logger.info("🎙️ PodcastGenerationService inicializado")
    
    def _get_audio_config(self, podcast: Podcast) -> AudioConfig:
        """Obtém configuração de áudio, usando padrão se necessário"""
        if hasattr(podcast, 'audio_config') and podcast.audio_config:
            return podcast.audio_config
        
        # Criar configuração padrão
        return AudioConfig(
            sample_rate=22050,
            format=AudioFormat.WAV,
            quality=QualityPreset.HIGH,
            enable_normalization=True,
            target_lufs=-23.0,
            max_peak=-3.0,
            chunk_pause=0.5
        )
    
    def generate_podcast(
        self, 
        podcast: Podcast,
        progress_callback: Optional[Callable[[str, float, str], None]] = None
    ) -> PodcastGenerationResult:
        """
        Gera podcast completo
        
        Args:
            podcast: Dados do podcast
            progress_callback: Callback para progresso (stage, percentage, message)
            
        Returns:
            Resultado da geração
        """
        start_time = time.time()
        
        # Inicializar monitoramento
        if self.performance_monitor:
            self.performance_monitor.start_operation("podcast_generation", {
                'podcast_id': podcast.id,
                'dialogues_count': len(podcast.dialogues),
                'characters_count': len(podcast.characters)
            })
        
        # Publicar evento de início
        if self.event_publisher:
            self.event_publisher.publish_event("podcast_generation_started", {
                'podcast_id': podcast.id,
                'title': podcast.metadata.title,
                'estimated_duration': podcast.metadata.duration_estimate
            })
        
        try:
            logger.info(f"🎬 Iniciando geração do podcast: {podcast.metadata.title}")
            
            # 1. Validar podcast
            self._report_progress(progress_callback, "validation", 5.0, "Validando podcast...")
            validation_result = self._validate_podcast(podcast)
            if not validation_result['valid']:
                return self._create_error_result(validation_result['errors'])
            
            # 2. Preparar diretório de saída
            self._report_progress(progress_callback, "preparation", 10.0, "Preparando ambiente...")
            output_path = self._prepare_output_path(podcast)
            
            # 3. Sintetizar diálogos
            self._report_progress(progress_callback, "synthesis", 15.0, "Iniciando síntese de diálogos...")
            dialogue_results = self._synthesize_dialogues(podcast, progress_callback)
            
            # Verificar se houve falhas na síntese
            failed_syntheses = [r for r in dialogue_results if not r['success']]
            if failed_syntheses:
                errors = [f"Falha na síntese do diálogo {r['dialogue_id']}: {r['error']}" 
                         for r in failed_syntheses]
                return self._create_error_result(errors)
            
            # 4. Combinar áudios
            self._report_progress(progress_callback, "assembly", 80.0, "Combinando áudios...")
            final_audio = self._combine_dialogue_audios(dialogue_results, self._get_audio_config(podcast))
            
            # 5. Aplicar processamento final
            self._report_progress(progress_callback, "finalization", 90.0, "Aplicando processamento final...")
            processed_audio = self._apply_final_processing(final_audio, self._get_audio_config(podcast))
            
            # 6. Exportar arquivo final
            self._report_progress(progress_callback, "export", 95.0, "Exportando arquivo final...")
            export_success = self._export_final_audio(processed_audio, output_path, self._get_audio_config(podcast))
            
            if not export_success:
                return self._create_error_result(["Falha na exportação do arquivo final"])
            
            # 7. Validar qualidade final
            if self.enable_quality_validation:
                self._report_progress(progress_callback, "quality_check", 98.0, "Validando qualidade...")
                quality_result = self._validate_final_quality(output_path, self._get_audio_config(podcast))
                if not quality_result['passed']:
                    logger.warning(f"Qualidade abaixo do esperado: {quality_result['issues']}")
            
            # Finalizar
            generation_time = time.time() - start_time
            total_duration = len(processed_audio) / self._get_audio_config(podcast).sample_rate
            
            self._report_progress(progress_callback, "completed", 100.0, "Podcast gerado com sucesso!")
            
            # Criar resultado de sucesso
            result = PodcastGenerationResult(
                success=True,
                output_path=output_path,
                total_duration=total_duration,
                generation_time=generation_time,
                metadata={
                    'podcast_id': podcast.id,
                    'title': podcast.metadata.title,
                    'dialogues_synthesized': len(dialogue_results),
                    'synthesis_results': dialogue_results,
                    'audio_config': {
                        'sample_rate': self._get_audio_config(podcast).sample_rate,
                        'format': self._get_audio_config(podcast).format.value,
                        'quality': self._get_audio_config(podcast).quality.value
                    }
                }
            )
            
            # Finalizar monitoramento
            if self.performance_monitor:
                self.performance_monitor.end_operation("podcast_generation", True, {
                    'duration': total_duration,
                    'generation_time': generation_time,
                    'output_file': str(output_path)
                })
            
            # Publicar evento de sucesso
            if self.event_publisher:
                self.event_publisher.publish_event("podcast_generation_completed", {
                    'podcast_id': podcast.id,
                    'success': True,
                    'output_path': str(output_path),
                    'duration': total_duration,
                    'generation_time': generation_time
                })
            
            logger.info(f"✅ Podcast gerado: {output_path} ({total_duration:.1f}s em {generation_time:.1f}s)")
            return result
            
        except Exception as e:
            generation_time = time.time() - start_time
            error_msg = f"Erro na geração do podcast: {e}"
            logger.error(error_msg)
            
            # Finalizar monitoramento com erro
            if self.performance_monitor:
                self.performance_monitor.end_operation("podcast_generation", False, {
                    'error': str(e),
                    'generation_time': generation_time
                })
            
            # Publicar evento de erro
            if self.event_publisher:
                self.event_publisher.publish_error("podcast_generation_failed", error_msg, {
                    'podcast_id': podcast.id,
                    'generation_time': generation_time
                })
            
            return self._create_error_result([error_msg])
    
    def _validate_podcast(self, podcast: Podcast) -> Dict[str, Any]:
        """Valida dados do podcast"""
        errors = []
        warnings = []
        
        try:
            # Validar metadados básicos
            if not podcast.metadata.title:
                errors.append("Título do podcast é obrigatório")
            
            # Validar personagens
            if not podcast.characters:
                errors.append("Pelo menos um personagem é obrigatório")
            
            # Validar diálogos
            if not podcast.dialogues:
                errors.append("Pelo menos um diálogo é obrigatório")
            
            # Validar consistência entre personagens e diálogos
            character_ids = {char.id for char in podcast.characters.values()}
            dialogue_character_ids = {dialogue.character_id for dialogue in podcast.dialogues}
            
            missing_characters = dialogue_character_ids - character_ids
            if missing_characters:
                errors.append(f"Personagens não definidos nos diálogos: {missing_characters}")
            
            # Validar configuração de áudio
            audio_config = getattr(podcast, 'audio_config', None)
            if audio_config and hasattr(audio_config, 'sample_rate') and audio_config.sample_rate <= 0:
                errors.append("Sample rate deve ser positivo")
            
            # Validações de warning
            if len(podcast.dialogues) > 100:
                warnings.append("Muitos diálogos, geração pode ser lenta")
            
            total_estimated_chars = sum(len(d.text) for d in podcast.dialogues)
            if total_estimated_chars > 10000:
                warnings.append("Texto muito longo, pode exceder limites")
            
            return {
                'valid': len(errors) == 0,
                'errors': errors,
                'warnings': warnings
            }
            
        except Exception as e:
            return {
                'valid': False,
                'errors': [f"Erro na validação: {e}"],
                'warnings': []
            }
    
    def _prepare_output_path(self, podcast: Podcast) -> Path:
        """Prepara caminho de saída"""
        # Garantir que diretório existe
        self.output_directory.mkdir(parents=True, exist_ok=True)
        
        # Criar nome de arquivo limpo
        safe_title = "".join(c for c in podcast.metadata.title if c.isalnum() or c in (' ', '-', '_')).strip()
        safe_title = safe_title.replace(' ', '_')
        
        # Adicionar timestamp para evitar conflitos
        timestamp = int(time.time())
        filename = f"{safe_title}_{timestamp}.{self.default_output_format}"
        
        return self.output_directory / filename
    
    def _synthesize_dialogues(
        self, 
        podcast: Podcast, 
        progress_callback: Optional[Callable[[str, float, str], None]] = None
    ) -> List[Dict[str, Any]]:
        """Sintetiza todos os diálogos"""
        results = []
        total_dialogues = len(podcast.dialogues)
        
        for i, dialogue in enumerate(podcast.dialogues):
            try:
                # Obter personagem do mapeamento
                character = podcast.characters.get(dialogue.character_id)
                if not character:
                    raise ValueError(f"Personagem {dialogue.character_id} não encontrado")
                
                # Calcular progresso (15% - 75% do total)
                progress = 15.0 + (i / total_dialogues) * 60.0
                self._report_progress(
                    progress_callback, 
                    "synthesis", 
                    progress,
                    f"Sintetizando diálogo {i+1}/{total_dialogues}: {character.name}"
                )
                
                logger.debug(f"Sintetizando diálogo {i+1}: {dialogue.text[:50]}...")
                
                # Criar request de síntese
                synthesis_params = SynthesisParams(
                    speed=1.0,
                    temperature=0.85,
                    repetition_penalty=5.0,
                    enable_text_splitting=True
                )
                
                # Criar request
                synthesis_request = SynthesisRequest(
                    text=dialogue.text,
                    voice_profile=character.voice_profile,
                    synthesis_params=synthesis_params,
                    cache_enabled=True,
                    request_id=f"dialogue_{dialogue.id}"
                )
                
                # Sintetizar usando SynthesisService
                synthesis_result = self.synthesis_service.synthesize_text(synthesis_request)
                
                # SynthesisService sempre retorna resultado ou lança exceção
                results.append({
                    'success': True,
                    'dialogue_id': dialogue.id,
                    'audio_data': synthesis_result.audio_data,
                    'duration': synthesis_result.duration,
                    'metadata': synthesis_result.metadata
                })
                
            except Exception as e:
                logger.error(f"Erro sintetizando diálogo {dialogue.id}: {e}")
                results.append({
                    'success': False,
                    'dialogue_id': dialogue.id,
                    'error': str(e)
                })
        
        return results
    
    def _combine_dialogue_audios(self, dialogue_results: List[Dict[str, Any]], audio_config) -> Any:
        """Combina áudios dos diálogos em um só"""
        try:
            # Extrair áudios bem-sucedidos
            audio_chunks = []
            for result in dialogue_results:
                if result['success']:
                    audio_chunks.append(result['audio_data'])
            
            if not audio_chunks:
                raise PodcastError("Nenhum áudio válido para combinar")
            
            # Usar o audio processor do synthesis service para concatenar
            final_audio = self.synthesis_service.audio_processor.concatenate_chunks(
                audio_chunks, 
                audio_config
            )
            
            logger.info(f"Áudios combinados: {len(audio_chunks)} chunks -> {len(final_audio)} samples")
            return final_audio
            
        except Exception as e:
            raise PodcastError(f"Erro combinando áudios: {e}")
    
    def _apply_final_processing(self, audio_data, audio_config) -> Any:
        """Aplica processamento final ao áudio"""
        try:
            # Usar o audio processor para processamento final
            processed_audio = self.synthesis_service.audio_processor.process_audio_chunk(
                audio_data, 
                audio_config
            )
            
            logger.debug(f"Processamento final aplicado: {len(processed_audio)} samples")
            return processed_audio
            
        except Exception as e:
            logger.warning(f"Erro no processamento final, usando áudio original: {e}")
            return audio_data
    
    def _export_final_audio(self, audio_data, output_path: Path, audio_config) -> bool:
        """Exporta áudio final para arquivo"""
        try:
            success = self.synthesis_service.audio_processor.export_audio(
                audio_data,
                output_path,
                audio_config
            )
            
            if success:
                logger.info(f"Áudio exportado: {output_path}")
                return True
            else:
                logger.error(f"Falha na exportação: {output_path}")
                return False
                
        except Exception as e:
            logger.error(f"Erro exportando áudio: {e}")
            return False
    
    def _validate_final_quality(self, output_path: Path, audio_config) -> Dict[str, Any]:
        """Valida qualidade do arquivo final"""
        try:
            # Verificar se arquivo existe e tem tamanho razoável
            if not output_path.exists():
                return {
                    'passed': False,
                    'issues': ['Arquivo de saída não existe']
                }
            
            file_size = output_path.stat().st_size
            if file_size < 1000:  # Muito pequeno
                return {
                    'passed': False,
                    'issues': ['Arquivo muito pequeno']
                }
            
            # Para validação mais completa, poderia carregar e analisar o áudio
            # Por enquanto, validação básica
            return {
                'passed': True,
                'issues': [],
                'file_size': file_size
            }
            
        except Exception as e:
            return {
                'passed': False,
                'issues': [f'Erro na validação: {e}']
            }
    
    def _report_progress(
        self, 
        callback: Optional[Callable[[str, float, str], None]], 
        stage: str, 
        percentage: float, 
        message: str
    ) -> None:
        """Reporta progresso se callback fornecido"""
        if callback:
            try:
                callback(stage, percentage, message)
            except Exception as e:
                logger.warning(f"Erro no callback de progresso: {e}")
        
        # Também publicar como evento se tiver publisher
        if self.event_publisher:
            self.event_publisher.publish_progress(stage, percentage, message)
    
    def _create_error_result(self, errors: List[str]) -> PodcastGenerationResult:
        """Cria resultado de erro"""
        return PodcastGenerationResult(
            success=False,
            errors=errors
        )
    
    def get_service_info(self) -> Dict[str, Any]:
        """Informações sobre o serviço"""
        synthesis_info = self.synthesis_service.get_service_info()
        
        return {
            'name': 'PodcastGenerationService',
            'version': '1.0.0',
            'output_directory': str(self.output_directory),
            'default_output_format': self.default_output_format,
            'enable_quality_validation': self.enable_quality_validation,
            'enable_parallel_synthesis': self.enable_parallel_synthesis,
            'synthesis_service': synthesis_info,
            'capabilities': [
                'full_podcast_generation',
                'progress_reporting',
                'quality_validation',
                'error_handling',
                'performance_monitoring'
            ]
        } 