"""
🎯 QUALITY PRESETS - Presets de Qualidade
Configurações pré-definidas para diferentes casos de uso
"""

from typing import Dict, Any

from ..domain.models import QualityPreset, SynthesisParams, AudioConfig


class QualityPresets:
    """Factory para presets de qualidade"""
    
    @staticmethod
    def get_synthesis_params(preset: QualityPreset) -> SynthesisParams:
        """Retorna parâmetros de síntese para preset"""
        
        presets = {
            QualityPreset.SPEED: SynthesisParams(
                temperature=0.7,
                speed=1.3,
                decoder_iterations=10,
                top_k=30,
                repetition_penalty=3.0
            ),
            
            QualityPreset.BALANCED: SynthesisParams(
                temperature=0.85,
                speed=1.0,
                decoder_iterations=20,
                top_k=50,
                repetition_penalty=5.0
            ),
            
            QualityPreset.QUALITY: SynthesisParams(
                temperature=0.9,
                speed=0.9,
                decoder_iterations=30,
                top_k=100,
                repetition_penalty=8.0
            ),
            
            QualityPreset.PODCAST: SynthesisParams(
                temperature=0.8,
                speed=0.95,
                decoder_iterations=25,
                top_k=75,
                repetition_penalty=10.0,
                length_penalty=1.2
            )
        }
        
        return presets.get(preset, presets[QualityPreset.BALANCED])
    
    @staticmethod
    def get_audio_config(preset: QualityPreset) -> AudioConfig:
        """Retorna configuração de áudio para preset"""
        
        configs = {
            QualityPreset.SPEED: AudioConfig(
                sample_rate=22050,
                chunk_pause=0.05,
                apply_enhancement=False,
                target_lufs=-20.0
            ),
            
            QualityPreset.BALANCED: AudioConfig(
                sample_rate=24000,
                chunk_pause=0.1,
                apply_enhancement=True,
                target_lufs=-23.0
            ),
            
            QualityPreset.QUALITY: AudioConfig(
                sample_rate=24000,
                chunk_pause=0.15,
                apply_enhancement=True,
                apply_compression=True,
                target_lufs=-23.0
            ),
            
            QualityPreset.PODCAST: AudioConfig(
                sample_rate=24000,
                target_lufs=-16.0,  # Padrão podcast
                chunk_pause=0.12,
                sentence_pause=0.2,
                paragraph_pause=0.4,
                apply_enhancement=True,
                apply_compression=True,
                apply_eq=True,
                normalization_method="lufs"
            )
        }
        
        return configs.get(preset, configs[QualityPreset.BALANCED])
    
    @staticmethod
    def get_complete_config(preset: QualityPreset) -> Dict[str, Any]:
        """Retorna configuração completa para preset"""
        return {
            'synthesis_params': QualityPresets.get_synthesis_params(preset),
            'audio_config': QualityPresets.get_audio_config(preset),
            'preset': preset
        } 