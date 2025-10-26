"""
🔄 LEGACY COMPATIBILITY ADAPTER
Adaptador para manter compatibilidade com código legado durante migração
"""

import logging
import os
import uuid # Adicionado para IDs de diálogo
from typing import Dict, Any, Optional, List
from pathlib import Path
from datetime import datetime # Adicionado para metadata

# Imports do domínio novo
from ..domain.models.synthesis import SynthesisRequest, SynthesisParams
from ..domain.models.voice_profile import VoiceProfile, VoiceGender as DomainVoiceGender
from ..domain.models.audio import AudioConfig, QualityPreset
from ..domain.models.podcast import Podcast as DomainPodcast, PodcastMetadata as DomainPodcastMetadata
from ..domain.models.dialogue import Dialogue as DomainDialogue, DialogueType as DomainDialogueType
from ..domain.models.character import Character as DomainCharacter, VoiceGender as DomainCharacterVoiceGender, VoiceStyle as DomainVoiceStyle, CharacterRole as DomainCharacterRole
from ..application.services.synthesis_service import SynthesisService
from ..application.services.podcast_generation_service import PodcastGenerationService
from ..config.di_container import DIContainer

# Imports do código legado
from ..models.character import Character as LegacyCharacter, VoiceGender as LegacyVoiceGender, VoiceStyle as LegacyVoiceStyle
from ..models.dialogue import Dialogue as LegacyDialogue
from ..models.podcast import Podcast as LegacyPodcast

logger = logging.getLogger(__name__)


class LegacyPodcastGeneratorAdapter:
    """
    Adaptador de compatibilidade para PodcastGenerator legado
    Mantém interface antiga mas usa nova arquitetura internamente
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        
        # Setup do container DI
        self.container = DIContainer()
        self.container.configure_defaults()
        
        self._apply_legacy_config()
        self.container.setup_for_podcast_generation()
        
        # Obter services necessários
        self.podcast_generation_service = self.container.get(PodcastGenerationService)
        
        self.output_dir = Path(self.config.get('output', {}).get('default_directory', 'output/final'))
        self.segments_dir = Path(self.config.get('output', {}).get('segments_directory', 'output/segments'))
        self.temp_dir = Path(self.config.get('output', {}).get('temp_directory', 'output/temp'))
        
        for directory in [self.output_dir, self.segments_dir, self.temp_dir]:
            directory.mkdir(parents=True, exist_ok=True)
        
        logger.info("🔄 LegacyPodcastGeneratorAdapter inicializado e pronto para usar PodcastGenerationService")
    
    def _apply_legacy_config(self) -> None:
        """Aplica configurações do formato legado"""
        engine_config = self.config.get('engines', {})
        preferred_engine = engine_config.get('default', 'coqui')
        self.container.register_config('tts_engine', preferred_engine)
        
        performance_config = self.config.get('performance', {})
        if 'max_workers' in performance_config:
            self.container.register_config('max_workers', performance_config['max_workers'])
        
        # Configurações de log e outras podem ser adicionadas aqui
        log_level = self.config.get('logging', {}).get('level', 'INFO').upper()
        logging.basicConfig(level=log_level)
        logger.info(f"🔧 Configurações legadas aplicadas. Nível de log: {log_level}")
    
    def generate_from_script_file(
        self, 
        script_file: str, 
        output_file: Optional[str] = None, 
        voice_mapping: Optional[Dict[str, str]] = None,
        **kwargs
    ) -> str:
        """
        Interface compatível: Gera podcast a partir de arquivo de roteiro
        
        Args:
            script_file: Caminho para arquivo de roteiro
            output_file: Arquivo de saída (opcional)
            voice_mapping: Mapeamento de IDs de personagem para caminhos de arquivo .wav
            **kwargs: Argumentos extras
            
        Returns:
            Caminho do arquivo gerado
        """
        logger.info(f"🔄 Gerando podcast (modo compatibilidade via script): {script_file}")
        try:
            from ..core.script_parser import ScriptParser
            parser = ScriptParser()
            podcast_legacy_model = parser.parse_file(script_file, **kwargs)
            
            merged_generation_params = {**self.config, **kwargs}

            return self._generate_podcast_with_new_architecture(
                legacy_podcast=podcast_legacy_model, 
                output_file=output_file, 
                voice_mapping=voice_mapping,
                generation_params=merged_generation_params
            )
        except Exception as e:
            logger.error(f"❌ Erro na geração compatível a partir do script: {e}", exc_info=True)
            raise
    
    def generate_from_content(
        self, 
        content: str, 
        title: str = "Podcast", 
        output_file: Optional[str] = None, 
        voice_mapping: Optional[Dict[str, str]] = None,
        **kwargs
    ) -> str:
        """
        Interface compatível: Gera podcast a partir de conteúdo
        
        Args:
            content: Conteúdo do roteiro
            title: Título do podcast
            output_file: Arquivo de saída (opcional)
            voice_mapping: Mapeamento de IDs de personagem para caminhos de arquivo .wav
            **kwargs: Argumentos extras
            
        Returns:
            Caminho do arquivo gerado
        """
        logger.info(f"🔄 Gerando podcast de conteúdo (modo compatibilidade): {title}")
        try:
            from ..core.script_parser import ScriptParser
            parser = ScriptParser()
            podcast_legacy_model = parser.parse_content(content, title=title, **kwargs)
            
            merged_generation_params = {**self.config, **kwargs}

            return self._generate_podcast_with_new_architecture(
                legacy_podcast=podcast_legacy_model, 
                output_file=output_file, 
                voice_mapping=voice_mapping,
                generation_params=merged_generation_params
            )
        except Exception as e:
            logger.error(f"❌ Erro na geração compatível a partir do conteúdo: {e}", exc_info=True)
            raise
    
    def _map_legacy_character_to_domain_character(self, legacy_char: LegacyCharacter, voice_mapping: Optional[Dict[str, str]]) -> DomainCharacter:
        """Converte um LegacyCharacter para um DomainCharacter."""
        voice_mapping = voice_mapping or {}
        
        domain_gender = DomainCharacterVoiceGender[legacy_char.gender.name]
        try:
            domain_style = DomainVoiceStyle[legacy_char.voice_style.name]
        except KeyError:
            logger.warning(f"Estilo de voz legado '{legacy_char.voice_style.name}' não encontrado no domínio. Usando CONVERSATIONAL como fallback.")
            domain_style = DomainVoiceStyle.CONVERSATIONAL

        # Priorizar speaker_wav de Character.speaker_wav, depois voice_mapping[id], depois voice_mapping[name.lower()]
        speaker_wav_str: Optional[str] = None
        if hasattr(legacy_char, 'speaker_wav') and legacy_char.speaker_wav: # Checar se o atributo existe e tem valor
            speaker_wav_str = str(legacy_char.speaker_wav)
        
        if not speaker_wav_str:
            speaker_wav_str = voice_mapping.get(legacy_char.id)
        if not speaker_wav_str:
             # Tentar com nome do personagem em minúsculas como fallback do voice_mapping
            speaker_wav_str = voice_mapping.get(legacy_char.name.lower()) 

        speaker_wav_path: Optional[Path] = None
        if speaker_wav_str:
            speaker_wav_path = Path(speaker_wav_str)
            if not speaker_wav_path.exists():
                logger.warning(f"Arquivo de voz customizado '{speaker_wav_path}' não encontrado para {legacy_char.name}. VoiceProfile pode falhar na validação ou usar fallback do engine.")
                # Manter o path para que o VoiceProfile tente validar, erro será mais explícito
        else:
            logger.warning(f"Nenhum voice_mapping ou speaker_wav explícito encontrado para {legacy_char.name} ({legacy_char.id}). Síntese pode usar voz padrão do engine ou falhar.")
            # Path dummy para que VoiceProfile.validate_file() falhe se for obrigatório.
            speaker_wav_path = Path(f"dummy_speaker_for_{legacy_char.id.replace(' ','_').replace('/','_')}.wav") 

        voice_profile_for_character = VoiceProfile(
            id=f"vp_{legacy_char.id.replace(' ','_').replace('/','_')}",
            name=f"VoiceProfile for {legacy_char.name}",
            speaker_wav_path=speaker_wav_path, 
            language=legacy_char.language or "pt-BR", # Fallback de idioma
            gender=domain_gender,
            description=legacy_char.description or f"Perfil de voz para {legacy_char.name}",
            preferred_speed=legacy_char.speed or 1.0 # Fallback de velocidade
        )

        return DomainCharacter(
            id=legacy_char.id,
            name=legacy_char.name,
            role=DomainCharacterRole.NARRATOR, # Default
            gender=domain_gender,
            voice_style=domain_style,
            voice_profile=voice_profile_for_character,
            speed=legacy_char.speed or 1.0,
            pitch=legacy_char.pitch or 1.0,
            volume=legacy_char.volume or 1.0,
            pause_after_sentence=legacy_char.pause_after_sentence or 0.0,
            pause_after_paragraph=legacy_char.pause_after_paragraph or 0.0,
            language=legacy_char.language or "pt-BR",
            accent=legacy_char.accent,
            description=legacy_char.description or ""
        )

    def _convert_legacy_podcast_to_domain_podcast(self, legacy_podcast: LegacyPodcast, voice_mapping: Optional[Dict[str, str]]) -> DomainPodcast:
        """Converte um objeto Podcast legado para o novo modelo de domínio Podcast."""
        
        domain_characters = {
            char_id: self._map_legacy_character_to_domain_character(legacy_char, voice_mapping)
            for char_id, legacy_char in legacy_podcast.characters.items()
        }
        
        domain_dialogues = []
        for i, legacy_dialogue in enumerate(legacy_podcast.dialogues):
            domain_dialogues.append(DomainDialogue(
                id=str(uuid.uuid4()),
                character_id=legacy_dialogue.character_id,
                text=legacy_dialogue.text,
                sequence=i,
                dialogue_type=DomainDialogueType.SPEECH
            ))
            
        domain_metadata = DomainPodcastMetadata(
            title=legacy_podcast.title,
            created_at=datetime.now()
        )
        
        return DomainPodcast(
            title=legacy_podcast.title,
            dialogues=domain_dialogues,
            characters=domain_characters,
            metadata=domain_metadata
        )

    def _generate_podcast_with_new_architecture(
        self, 
        legacy_podcast: LegacyPodcast, 
        output_file: Optional[str] = None, 
        voice_mapping: Optional[Dict[str, str]] = None, 
        generation_params: Optional[Dict[str, Any]] = None
    ) -> str:
        generation_params = generation_params or self.config # Fallback para self.config se não fornecido

        try:
            logger.debug(f"Convertendo modelo de podcast legado '{legacy_podcast.title}' para modelo de domínio...")
            # Usar o voice_mapping passado como argumento
            domain_podcast_model = self._convert_legacy_podcast_to_domain_podcast(legacy_podcast, voice_mapping)
            logger.info(f"Modelo de domínio criado para '{domain_podcast_model.title}' com {len(domain_podcast_model.dialogues)} diálogos e {len(domain_podcast_model.characters)} personagens.")

            final_output_path: Path
            if not output_file:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                # Usar slug seguro para nome de arquivo
                safe_title = legacy_podcast.title.replace(' ', '_').replace('/','_').replace(':','-')
                final_output_path = self.output_dir / f"{safe_title}_{timestamp}.wav"
            else:
                final_output_path = Path(output_file)
            
            final_output_path.parent.mkdir(parents=True, exist_ok=True)

            logger.info(f"🎯 Chamando PodcastGenerationService para gerar: {domain_podcast_model.title}")
            logger.info(f"   • Arquivo de saída planejado: {final_output_path}")

            quality_arg = generation_params.get('quality_level', 'medium')
            audio_config_to_use: Optional[AudioConfig] = None
            if quality_arg == 'high':
                audio_config_to_use = AudioConfig.create_preset(QualityPreset.QUALITY)
            elif quality_arg == 'low':
                audio_config_to_use = AudioConfig.create_preset(QualityPreset.SPEED)
            else:
                audio_config_to_use = AudioConfig.create_preset(QualityPreset.BALANCED)
                
            run_quality_check_arg = generation_params.get('run_quality_check', True)

            generation_result = self.podcast_generation_service.generate_podcast(
                podcast_domain_model=domain_podcast_model,
                output_file=final_output_path,
                audio_config_override=audio_config_to_use,
                run_quality_check=run_quality_check_arg
            )

            if generation_result.success and generation_result.output_file:
                logger.info(f"✅ Podcast gerado com sucesso pela nova arquitetura: {generation_result.output_file}")
                return str(generation_result.output_file)
            else:
                logger.error(f"❌ Falha na geração do podcast pela nova arquitetura. Erros: {generation_result.errors}")
                raise Exception(f"Falha na geração do podcast. Detalhes: {generation_result.errors}")

        except Exception as e:
            logger.error(f"❌ Erro crítico durante a chamada ao PodcastGenerationService: {e}", exc_info=True)
            raise

    def validate_setup(self) -> Dict[str, Any]:
        """Valida configuração (interface compatível)"""
        try:
            container_status = self.container.validate_configuration()
            synthesis_service_status = self.container.get(SynthesisService).get_service_status()
            podcast_gen_service_stats = self.podcast_generation_service.get_service_stats()
            from ..domain.interfaces.tts_port import ITTSAdapter # Movido para dentro para evitar importação no init do módulo
            tts_adapter = self.container.get(ITTSAdapter)
            tts_adapter_info = tts_adapter.get_engine_info() if hasattr(tts_adapter, 'get_engine_info') else {'name': 'Unknown', 'error': 'get_engine_info not available'}
            
            return {
                'valid': container_status['valid'],
                'container_issues': container_status.get('issues', []),
                'container_warnings': container_status.get('warnings', []),
                'tts_adapter_info': tts_adapter_info,
                'synthesis_service_status': synthesis_service_status,
                'podcast_generation_service_stats': podcast_gen_service_stats,
                'output_directories': {
                    'output_dir': str(self.output_dir),
                    'segments_dir': str(self.segments_dir),
                    'temp_dir': str(self.temp_dir)
                }
            }
        except Exception as e:
            logger.error(f"Erro validando setup: {e}", exc_info=True)
            return {
                'valid': False,
                'error': str(e)
            }
    
    def get_statistics(self) -> Dict[str, Any]:
        """Retorna estatísticas (interface compatível)"""
        try:
            container_stats = self.container.get_status()
            from ..domain.interfaces.tts_port import ITTSAdapter # Movido para dentro
            tts_adapter = self.container.get(ITTSAdapter)
            tts_stats = tts_adapter.get_performance_stats() if hasattr(tts_adapter, 'get_performance_stats') else {}
            synthesis_service_status = self.container.get(SynthesisService).get_service_status()
            podcast_gen_service_stats = self.podcast_generation_service.get_service_stats()
            
            return {
                'di_container_status': container_stats,
                'tts_adapter_performance': tts_stats,
                'synthesis_service_status': synthesis_service_status,
                'podcast_generation_service_stats': podcast_gen_service_stats
            }
        except Exception as e:
            logger.error(f"Erro obtendo estatísticas: {e}", exc_info=True)
            return {
                'error': str(e)
            } 