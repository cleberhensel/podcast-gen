"""
🎯 QUALITY SERVICE - Controle de Qualidade
Gerencia presets de qualidade e otimizações de síntese
"""

import logging
from typing import Dict, Any

from ..domain.models import QualityPreset, SynthesisParams, AudioConfig
from ..domain.exceptions import PresetNotFoundError

logger = logging.getLogger(__name__)


class QualityService:
    """Service: Controle de qualidade e presets"""
    
    def __init__(self):
        self.current_preset = QualityPreset.BALANCED
        
    def get_synthesis_params_for_preset(self, preset: QualityPreset) -> SynthesisParams:
        """Retorna parâmetros de síntese para preset específico"""
        
        preset_configs = {
            QualityPreset.SPEED: SynthesisParams(
                temperature=0.7,
                speed=1.3,
                decoder_iterations=10,
                top_k=30
            ),
            
            QualityPreset.BALANCED: SynthesisParams(
                temperature=0.85,
                speed=1.0,
                decoder_iterations=20,
                top_k=50
            ),
            
            QualityPreset.QUALITY: SynthesisParams(
                temperature=0.9,
                speed=0.9,
                decoder_iterations=30,
                top_k=100
            ),
            
            QualityPreset.PODCAST: SynthesisParams(
                temperature=0.8,
                speed=0.95,
                decoder_iterations=25,
                top_k=75,
                repetition_penalty=8.0
            )
        }
        
        if preset not in preset_configs:
            available = list(preset_configs.keys())
            raise PresetNotFoundError(preset.value, [p.value for p in available])
        
        return preset_configs[preset]
    
    def get_audio_config_for_preset(self, preset: QualityPreset) -> AudioConfig:
        """Retorna configuração de áudio para preset específico"""
        
        audio_configs = {
            QualityPreset.SPEED: AudioConfig(
                chunk_pause=0.05,
                apply_enhancement=False
            ),
            
            QualityPreset.BALANCED: AudioConfig(
                chunk_pause=0.1,
                apply_enhancement=True
            ),
            
            QualityPreset.QUALITY: AudioConfig(
                chunk_pause=0.15,
                apply_enhancement=True,
                apply_compression=True
            ),
            
            QualityPreset.PODCAST: AudioConfig(
                target_lufs=-16.0,
                chunk_pause=0.12,
                apply_enhancement=True,
                apply_compression=True,
                apply_eq=True
            )
        }
        
        return audio_configs.get(preset, audio_configs[QualityPreset.BALANCED])
    
    def apply_preset(self, preset: QualityPreset) -> Dict[str, Any]:
        """Aplica preset de qualidade"""
        self.current_preset = preset
        
        synthesis_params = self.get_synthesis_params_for_preset(preset)
        audio_config = self.get_audio_config_for_preset(preset)
        
        logger.info(f"🎯 Preset aplicado: {preset.value}")
        
        return {
            'synthesis_params': synthesis_params,
            'audio_config': audio_config,
            'preset': preset
        } 