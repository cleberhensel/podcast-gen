"""
🔧 COQUI TTS ADAPTER - Implementação do ITTSAdapter
Adapter que encapsula a lógica específica do CoquiTTS xTTS v2
"""

import logging
import time
from typing import Dict, Any, List
from pathlib import Path
import numpy as np

from ..domain.models import VoiceProfile, SynthesisParams
from ..domain.interfaces import ITTSAdapter
from ..domain.exceptions import ModelNotInitializedError, SynthesisError

logger = logging.getLogger(__name__)


class CoquiTTSAdapter:
    """Adapter: Implementação específica do CoquiTTS xTTS v2"""
    
    # Singleton para modelo
    _model_instance = None
    _device = None
    _initialized = False
    
    def __init__(self):
        self.model_name = "tts_models/multilingual/multi-dataset/xtts_v2"
        self.default_language = "pt"
        self.sample_rate = 24000
        self.max_retries = 3
        self.retry_delay = 1.0
        
    def initialize(self, config: Dict[str, Any]) -> bool:
        """Inicializa o adaptador TTS"""
        if CoquiTTSAdapter._initialized:
            return True
        
        try:
            import torch
            from TTS.api import TTS as CoquiTTSClass
            
            # Detectar dispositivo
            if torch.cuda.is_available():
                CoquiTTSAdapter._device = "cuda"
                use_gpu = True
            else:
                CoquiTTSAdapter._device = "cpu"
                use_gpu = False
            
            # Carregar modelo
            CoquiTTSAdapter._model_instance = CoquiTTSClass(
                model_name=self.model_name,
                progress_bar=False,
                gpu=use_gpu
            )
            
            CoquiTTSAdapter._initialized = True
            logger.info("✅ CoquiTTS inicializado com sucesso")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro inicializando CoquiTTS: {e}")
            return False
    
    def is_available(self) -> bool:
        """Verifica se o adaptador está disponível"""
        return CoquiTTSAdapter._initialized
    
    def get_supported_languages(self) -> List[str]:
        """Retorna idiomas suportados"""
        return ["pt", "en", "es", "fr", "de", "it"]
    
    def validate_voice_compatibility(self, voice_profile: VoiceProfile) -> bool:
        """Valida se uma voz é compatível"""
        return (voice_profile.language in self.get_supported_languages() and 
                voice_profile.validated)
    
    def synthesize_chunk(
        self, 
        text: str, 
        voice_profile: VoiceProfile, 
        params: SynthesisParams
    ) -> np.ndarray:
        """Sintetiza um chunk de texto"""
        if not self.is_available():
            raise ModelNotInitializedError("Adaptador TTS não inicializado")
        
        try:
            audio_data = CoquiTTSAdapter._model_instance.tts(
                text=text,
                speaker_wav=str(voice_profile.speaker_wav_path),
                language=voice_profile.language,
                temperature=params.temperature,
                length_penalty=params.length_penalty,
                repetition_penalty=params.repetition_penalty
            )
            
            # Converter para numpy
            if isinstance(audio_data, (list, tuple)):
                audio_data = np.array(audio_data, dtype=np.float32)
            
            if len(audio_data) == 0:
                raise SynthesisError("Síntese retornou áudio vazio")
            
            return audio_data
            
        except Exception as e:
            raise SynthesisError(f"Erro na síntese: {e}", text_chunk=text) from e 