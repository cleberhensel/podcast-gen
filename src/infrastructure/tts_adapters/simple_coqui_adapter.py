"""
🔌 SIMPLE COQUI ADAPTER - Adaptador TTS Simples
Implementação básica para fallback quando CoquiTTS avançado não está disponível
"""

import logging
import numpy as np
import tempfile
from pathlib import Path
from typing import Dict, Any, List, Optional

from src.domain.interfaces.tts_port import ITTSAdapter
from src.domain.models.voice_profile import VoiceProfile
from src.domain.models.synthesis import SynthesisParams
from src.domain.exceptions import (
    TTSAdapterError,
    TTSInitializationError,
    ModelNotInitializedError
)

logger = logging.getLogger(__name__)


class SimpleCoquiAdapter(ITTSAdapter):
    """
    Adaptador CoquiTTS simplificado
    
    Funcionalidades básicas:
    - Síntese de texto usando CoquiTTS padrão
    - Configuração mínima
    - Fallback robusto
    """
    
    def __init__(self):
        self.name = "SimpleCoquiTTS"
        self._initialized = False
        self._tts_model = None
        self.sample_rate = 22050
        
        logger.info(f"🔌 {self.name} criado")
    
    def initialize(self, config: Dict[str, Any]) -> bool:
        """Inicialização básica do CoquiTTS"""
        if self._initialized:
            logger.info(f"✅ {self.name} já inicializado.")
            return True
        
        logger.info(f"🔌 Inicializando {self.name}...")
        
        try:
            # Tentar importar CoquiTTS
            from TTS.api import TTS
            
            # Usar modelo padrão português
            model_name = config.get('model_name', 'tts_models/pt/cv/vits')
            
            # Carregar modelo
            self._tts_model = TTS(model_name=model_name)
            
            self._initialized = True
            logger.info(f"✅ {self.name} inicializado com modelo: {model_name}")
            return True
            
        except ImportError:
            logger.error("❌ CoquiTTS não instalado. Instale com: pip install TTS")
            raise TTSInitializationError(
                adapter_name=self.name,
                initialization_step="import",
                reason="CoquiTTS não encontrado",
                required_dependencies=["TTS"]
            )
        except Exception as e:
            logger.error(f"❌ Erro na inicialização: {e}")
            raise TTSInitializationError(
                adapter_name=self.name,
                initialization_step="model_loading",
                reason=str(e)
            )
    
    def synthesize_chunk(self, text: str, voice_profile: VoiceProfile, params: SynthesisParams) -> np.ndarray:
        """Síntese básica de texto"""
        if not self._initialized:
            raise ModelNotInitializedError(self.name, "CoquiTTS")
        
        try:
            logger.debug(f"Sintetizando: {text[:50]}...")
            
            # Síntese básica
            audio_data = self._tts_model.tts(text=text)
            
            # Converter para numpy array
            audio_array = np.array(audio_data, dtype=np.float32)
            
            # Normalização básica
            if len(audio_array) > 0:
                max_val = np.max(np.abs(audio_array))
                if max_val > 0:
                    audio_array = audio_array / max_val * 0.95
            
            logger.debug(f"✅ Síntese concluída: {len(audio_array)} samples")
            return audio_array
            
        except Exception as e:
            logger.error(f"❌ Erro na síntese: {e}")
            raise TTSAdapterError(self.name, "synthesis", str(e))
    
    def is_available(self) -> bool:
        """Verifica se adaptador está disponível"""
        return self._initialized and self._tts_model is not None
    
    def get_supported_languages(self) -> List[str]:
        """Lista idiomas suportados"""
        return ["pt-BR", "en"]
    
    def validate_voice_compatibility(self, voice_profile: VoiceProfile) -> bool:
        """Valida compatibilidade da voz"""
        return voice_profile.language in self.get_supported_languages()
    
    def get_engine_info(self) -> Dict[str, Any]:
        """Informações do engine"""
        return {
            'name': self.name,
            'version': "Simple",
            'initialized': self._initialized,
            'sample_rate': self.sample_rate,
            'supported_languages': self.get_supported_languages()
        }
    
    def test_synthesis(self, test_text: str = "Olá, este é um teste básico.") -> bool:
        """Teste básico de síntese"""
        if not self.is_available():
            return False
        
        try:
            # Criar perfil de teste simples
            from src.domain.models.voice_profile import VoiceGender
            
            test_vp = VoiceProfile(
                id="test_simple",
                name="Test Simple",
                speaker_wav_path=Path("dummy.wav"),
                language="pt-BR",
                gender=VoiceGender.NEUTRAL
            )
            
            test_params = SynthesisParams()
            
            audio_data = self.synthesize_chunk(test_text, test_vp, test_params)
            
            if audio_data is not None and len(audio_data) > 0:
                logger.info(f"✅ Teste de síntese bem-sucedido: {len(audio_data)} samples")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"❌ Teste de síntese falhou: {e}")
            return False
    
    def cleanup(self) -> None:
        """Limpeza de recursos"""
        logger.info(f"🧹 Limpando {self.name}...")
        
        self._tts_model = None
        self._initialized = False
        
        logger.info(f"✅ {self.name} limpo")
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Estatísticas básicas"""
        return {
            'adapter_name': self.name,
            'initialized': self._initialized,
            'available': self.is_available()
        } 