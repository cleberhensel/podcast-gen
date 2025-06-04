"""
⚙️ COQUI TTS SETTINGS - Configurações Centralizadas
Configurações unificadas para toda a arquitetura
"""

from dataclasses import dataclass
from typing import Dict, Any, Optional
from pathlib import Path

from ..domain.models import QualityPreset


@dataclass
class CoquiTTSSettings:
    """Configurações centralizadas do CoquiTTS"""
    
    # 🔧 CONFIGURAÇÕES DO MODELO
    model_name: str = "tts_models/multilingual/multi-dataset/xtts_v2"
    default_language: str = "pt"
    sample_rate: int = 24000
    
    # 🎯 CONFIGURAÇÕES DE QUALIDADE
    quality_preset: QualityPreset = QualityPreset.BALANCED
    enable_quality_check: bool = True
    min_quality_threshold: float = 0.7
    
    # 🔄 CONFIGURAÇÕES DE RETRY
    max_retries: int = 3
    retry_delay: float = 1.0
    fallback_chunk_size: int = 100
    
    # 📝 CONFIGURAÇÕES DE TEXTO
    max_text_length: int = 200
    
    # 💾 CONFIGURAÇÕES DE CACHE
    enable_cache: bool = True
    cache_ttl: int = 3600  # segundos
    
    # 📊 CONFIGURAÇÕES DE MONITORAMENTO
    enable_performance_monitoring: bool = True
    enable_event_publishing: bool = False
    
    # 📁 CONFIGURAÇÕES DE DIRETÓRIO
    voice_samples_dir: Path = Path("static/speaker_samples")
    output_dir: Path = Path("output")
    cache_dir: Path = Path(".cache/coqui")
    
    @classmethod
    def for_podcast(cls) -> 'CoquiTTSSettings':
        """Configurações otimizadas para podcast"""
        return cls(
            quality_preset=QualityPreset.PODCAST,
            min_quality_threshold=0.8,
            max_retries=5,
            enable_cache=True,
            enable_performance_monitoring=True
        )
    
    @classmethod
    def for_speed(cls) -> 'CoquiTTSSettings':
        """Configurações otimizadas para velocidade"""
        return cls(
            quality_preset=QualityPreset.SPEED,
            min_quality_threshold=0.5,
            max_retries=1,
            enable_quality_check=False
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Converte para dicionário"""
        return {
            'model_name': self.model_name,
            'default_language': self.default_language,
            'sample_rate': self.sample_rate,
            'quality_preset': self.quality_preset.value,
            'enable_quality_check': self.enable_quality_check,
            'min_quality_threshold': self.min_quality_threshold,
            'max_retries': self.max_retries,
            'retry_delay': self.retry_delay,
            'max_text_length': self.max_text_length,
            'enable_cache': self.enable_cache,
            'cache_ttl': self.cache_ttl
        } 