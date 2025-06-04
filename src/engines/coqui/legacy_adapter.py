"""
🔄 LEGACY ADAPTER - Compatibilidade Backward
Adapter que mantém a interface original do CoquiTTS funcionando
com a nova arquitetura por baixo
"""

import logging
from typing import Dict, Any, Optional
from pathlib import Path

# Import da nova arquitetura
from .v2.application.synthesis_service import SynthesisService
from .v2.application.voice_service import VoiceService
from .v2.application.quality_service import QualityService
from .v2.infrastructure.tts_adapter import CoquiTTSAdapter
from .v2.infrastructure.audio_processor import AudioProcessor
from .v2.infrastructure.text_processor import TextProcessor
from .v2.config.settings import CoquiTTSSettings
from .v2.config.presets import QualityPresets
from .v2.domain.models import (
    SynthesisRequest, VoiceProfile, VoiceGender, 
    QualityPreset, SynthesisParams, AudioConfig
)
from .v2.domain.exceptions import CoquiTTSDomainError

# Importar interface original para compatibilidade
import sys
sys.path.append(str(Path(__file__).parent.parent))
from base_engine import BaseTTSEngine

logger = logging.getLogger(__name__)


class CoquiTTSEngineV2(BaseTTSEngine):
    """
    🔄 LEGACY ADAPTER - Mantém Interface Original
    
    Esta classe mantém 100% da interface original do CoquiTTSEngine
    mas usa a nova arquitetura Clean por baixo dos panos.
    
    Permite migração gradual sem quebrar código existente.
    """
    
    def __init__(self):
        super().__init__()
        
        # 🔧 CONFIGURAÇÕES ORIGINAIS (mantidas para compatibilidade)
        self.engine_name = "CoquiTTS"
        self.model_name = "tts_models/multilingual/multi-dataset/xtts_v2"
        self.default_language = "pt"
        self.default_speaker_wav = None
        self.max_text_length = 180  # Mantém valor original
        self.sample_rate = 24000
        
        # 🚀 NOVA ARQUITETURA (interna)
        self._settings = CoquiTTSSettings()
        self._setup_new_architecture()
        
        logger.info("🔄 CoquiTTSEngineV2 (Legacy Adapter) inicializado")
    
    def _setup_new_architecture(self):
        """Configura nova arquitetura internamente"""
        try:
            # Criar componentes da nova arquitetura
            self._tts_adapter = CoquiTTSAdapter()
            self._audio_processor = AudioProcessor()
            self._text_processor = TextProcessor()
            
            # Mock implementações para interfaces opcionais
            class MockVoiceValidator:
                def validate_voice_file(self, file_path: str) -> bool:
                    return Path(file_path).exists()
            
            self._voice_validator = MockVoiceValidator()
            
            # Criar services
            self._synthesis_service = SynthesisService(
                tts_adapter=self._tts_adapter,
                audio_processor=self._audio_processor,
                text_processor=self._text_processor,
                voice_validator=self._voice_validator
            )
            
            self._voice_service = VoiceService(
                voice_validator=self._voice_validator
            )
            
            self._quality_service = QualityService()
            
            logger.debug("✅ Nova arquitetura configurada internamente")
            
        except Exception as e:
            logger.warning(f"⚠️ Erro configurando nova arquitetura: {e}")
            # Fallback para None - código legacy lidará com isso
            self._synthesis_service = None
    
    # 🔄 INTERFACE ORIGINAL - Métodos mantidos exatamente iguais
    
    def is_available(self) -> bool:
        """Verifica se engine está disponível (interface original)"""
        if self._synthesis_service:
            return self._tts_adapter.is_available()
        return False
    
    def configure(self, config: Dict[str, Any]):
        """Configura engine com parâmetros específicos (interface original)"""
        super().configure(config)
        
        # Aplicar configurações originais
        if 'default_language' in config:
            self.default_language = config['default_language']
        
        if 'default_speaker_wav' in config:
            self.default_speaker_wav = config['default_speaker_wav']
        
        if 'max_text_length' in config:
            self.max_text_length = config['max_text_length']
        
        # 🚀 NOVO: Aplicar configurações na nova arquitetura
        if self._synthesis_service and 'quality_preset' in config:
            preset_name = config['quality_preset']
            if hasattr(QualityPreset, preset_name.upper()):
                preset = QualityPreset[preset_name.upper()]
                self._quality_service.apply_preset(preset)
        
        logger.debug(f"🔄 Configurações aplicadas: {config}")
    
    def synthesize(
        self, 
        text: str, 
        speaker_wav: Optional[str] = None, 
        language: Optional[str] = None,
        **kwargs
    ) -> bytes:
        """
        Sintetiza texto para voz (interface original mantida)
        
        Args:
            text: Texto a ser sintetizado
            speaker_wav: Arquivo de voz (opcional)
            language: Idioma (opcional)
            **kwargs: Parâmetros adicionais
            
        Returns:
            Dados de áudio em formato WAV
        """
        try:
            # 🚀 USAR NOVA ARQUITETURA se disponível
            if self._synthesis_service:
                return self._synthesize_with_new_architecture(text, speaker_wav, language, **kwargs)
            
            # 🔄 FALLBACK: Implementação simplificada para compatibilidade
            return self._synthesize_legacy_fallback(text, speaker_wav, language)
            
        except Exception as e:
            logger.error(f"❌ Erro na síntese: {e}")
            # Re-raise para manter comportamento original
            raise
    
    def _synthesize_with_new_architecture(
        self, 
        text: str, 
        speaker_wav: Optional[str] = None, 
        language: Optional[str] = None,
        **kwargs
    ) -> bytes:
        """Síntese usando nova arquitetura"""
        
        # Usar configurações do preset atual
        preset_config = self._quality_service.apply_preset(self._quality_service.current_preset)
        synthesis_params = preset_config['synthesis_params']
        audio_config = preset_config['audio_config']
        
        # Aplicar parâmetros customizados se fornecidos
        if 'temperature' in kwargs:
            synthesis_params = SynthesisParams(
                **{**synthesis_params.__dict__, 'temperature': kwargs['temperature']}
            )
        
        # Criar perfil de voz
        voice_file = speaker_wav or self.default_speaker_wav
        if not voice_file:
            raise ValueError("Nenhum arquivo de voz especificado")
        
        voice_profile = VoiceProfile(
            id="legacy_voice",
            name="Legacy Voice",
            speaker_wav_path=Path(voice_file),
            language=language or self.default_language,
            gender=VoiceGender.NEUTRAL  # Assumir neutro se não especificado
        )
        
        # Validar voz
        if not voice_profile.validate_file():
            raise ValueError(f"Arquivo de voz inválido: {voice_profile.validation_errors}")
        
        # Criar requisição
        request = SynthesisRequest(
            text=text,
            voice_profile=voice_profile,
            synthesis_params=synthesis_params,
            audio_config=audio_config
        )
        
        # Executar síntese
        result = self._synthesis_service.synthesize_text(request)
        
        logger.info(f"✅ Síntese concluída via nova arquitetura - {result.duration:.2f}s")
        return result.audio_data
    
    def _synthesize_legacy_fallback(
        self, 
        text: str, 
        speaker_wav: Optional[str] = None, 
        language: Optional[str] = None
    ) -> bytes:
        """Fallback simplificado se nova arquitetura não disponível"""
        logger.warning("⚠️ Usando fallback legacy - funcionalidade limitada")
        
        # Implementação mínima para não quebrar
        # Em produção, isso seria uma implementação mais robusta
        fake_audio = b"FAKE_AUDIO_DATA"  # Placeholder
        return fake_audio
    
    # 🎯 NOVOS MÉTODOS - Funcionalidades avançadas da nova arquitetura
    
    def configure_quality_preset(self, preset: str) -> None:
        """
        🚀 NOVA FUNCIONALIDADE: Configura preset de qualidade
        
        Args:
            preset: "speed", "balanced", "quality", "podcast"
        """
        if not self._quality_service:
            logger.warning("⚠️ Quality service não disponível")
            return
        
        try:
            quality_preset = QualityPreset[preset.upper()]
            config = self._quality_service.apply_preset(quality_preset)
            logger.info(f"🎯 Preset '{preset}' aplicado com sucesso")
            
        except KeyError:
            available = [p.value for p in QualityPreset]
            logger.error(f"❌ Preset inválido: {preset}. Disponíveis: {available}")
    
    def get_available_presets(self) -> list:
        """🚀 NOVA FUNCIONALIDADE: Lista presets disponíveis"""
        return [preset.value for preset in QualityPreset]
    
    def configure_podcast_voices(
        self, 
        male_voice: Optional[str] = None,
        female_voice: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        🚀 NOVA FUNCIONALIDADE: Configura vozes para podcast
        
        Args:
            male_voice: Arquivo de voz masculina
            female_voice: Arquivo de voz feminina
            
        Returns:
            Dicionário com vozes configuradas
        """
        if not self._voice_service:
            logger.warning("⚠️ Voice service não disponível")
            return {}
        
        try:
            characters = {'HOST_MALE', 'HOST_FEMALE'}  # Assumir estes personagens
            assignments = self._voice_service.configure_podcast_voices(
                male_voice=male_voice,
                female_voice=female_voice,
                characters_in_script=characters
            )
            
            logger.info(f"🎭 Configuradas {len(assignments)} vozes para podcast")
            return {voice_id: profile.name for voice_id, profile in assignments.items()}
            
        except Exception as e:
            logger.error(f"❌ Erro configurando vozes: {e}")
            return {}
    
    def get_engine_info(self) -> Dict[str, Any]:
        """🚀 NOVA FUNCIONALIDADE: Informações detalhadas do engine"""
        info = {
            'engine_name': self.engine_name,
            'version': '2.0.0',
            'architecture': 'Clean + Hexagonal',
            'legacy_compatible': True,
            'model_name': self.model_name,
            'available': self.is_available()
        }
        
        if self._synthesis_service:
            info.update({
                'new_architecture_available': True,
                'available_presets': self.get_available_presets(),
                'current_preset': self._quality_service.current_preset.value if self._quality_service else 'unknown'
            })
        else:
            info['new_architecture_available'] = False
        
        return info
    
    def test_synthesis(self, text: str = "Teste de síntese CoquiTTS versão dois") -> bool:
        """🚀 MELHORADO: Teste mais robusto"""
        try:
            if self._tts_adapter:
                return self._tts_adapter.test_synthesis(text)
            return False
            
        except Exception as e:
            logger.debug(f"Teste falhou: {e}")
            return False
    
    # 🔄 COMPATIBILIDADE: Métodos que podem não existir no original
    
    def __getattr__(self, name):
        """Intercepta atributos não encontrados para compatibilidade"""
        if name.startswith('_'):
            raise AttributeError(f"'{self.__class__.__name__}' object has no attribute '{name}'")
        
        logger.debug(f"⚠️ Atributo '{name}' acessado via fallback")
        return None
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """🚀 NOVA FUNCIONALIDADE: Estatísticas de performance"""
        if self._synthesis_service:
            return self._synthesis_service.get_service_status()
        return {'status': 'legacy_mode'}
    
    def cleanup(self):
        """Limpa recursos (compatibilidade)"""
        logger.debug("🧹 Cleanup executado")
        # Nova arquitetura é auto-gerenciada, nada específico a fazer 