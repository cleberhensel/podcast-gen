"""
⚙️ APPLICATION SETTINGS - Configurações da Aplicação
Centraliza todas as configurações do sistema seguindo Clean Architecture
"""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
from pathlib import Path
import os
from enum import Enum


class TTSEngine(Enum):
    """Engines TTS suportados"""
    COQUI = "coqui"
    MACOS = "macos"


class AudioFormat(Enum):
    """Formatos de áudio suportados"""
    WAV = "wav"
    MP3 = "mp3"
    FLAC = "flac"


class LogLevel(Enum):
    """Níveis de log"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


@dataclass
class TTSSettings:
    """Configurações específicas do TTS"""
    default_engine: TTSEngine = TTSEngine.COQUI
    max_text_length: int = 180
    sample_rate: int = 24000
    enable_cache: bool = True
    retry_attempts: int = 3
    timeout_seconds: int = 120


@dataclass
class AudioSettings:
    """Configurações de áudio"""
    default_format: AudioFormat = AudioFormat.MP3
    bitrate: str = "192k"
    target_lufs: float = -16.0
    normalize_audio: bool = True
    quality_check_enabled: bool = True


@dataclass
class CacheSettings:
    """Configurações de cache"""
    enabled: bool = True
    max_size_mb: int = 1000
    ttl_hours: int = 24
    cleanup_threshold: float = 0.9


@dataclass
class MonitoringSettings:
    """Configurações de monitoramento"""
    performance_monitoring_enabled: bool = True
    event_publishing_enabled: bool = True
    log_level: LogLevel = LogLevel.INFO
    metrics_enabled: bool = True


@dataclass
class DirectorySettings:
    """Configurações de diretórios"""
    output_dir: Path = field(default_factory=lambda: Path("output/final"))
    segments_dir: Path = field(default_factory=lambda: Path("output/segments"))
    temp_dir: Path = field(default_factory=lambda: Path("output/temp"))
    cache_dir: Path = field(default_factory=lambda: Path("output/cache"))
    voices_dir: Path = field(default_factory=lambda: Path("static/speaker_samples"))


@dataclass
class ApplicationSettings:
    """
    Configurações centralizadas da aplicação
    Segue princípios de Clean Architecture
    """
    
    # Configurações por categoria
    tts: TTSSettings = field(default_factory=TTSSettings)
    audio: AudioSettings = field(default_factory=AudioSettings)
    cache: CacheSettings = field(default_factory=CacheSettings)
    monitoring: MonitoringSettings = field(default_factory=MonitoringSettings)
    directories: DirectorySettings = field(default_factory=DirectorySettings)
    
    # Configurações gerais
    max_workers: int = 4
    debug_mode: bool = False
    
    def __post_init__(self):
        """Valida e cria diretórios necessários"""
        # Criar diretórios se não existirem
        for directory in [
            self.directories.output_dir,
            self.directories.segments_dir,
            self.directories.temp_dir,
            self.directories.cache_dir
        ]:
            directory.mkdir(parents=True, exist_ok=True)
    
    @classmethod
    def from_env(cls) -> 'ApplicationSettings':
        """Cria configurações a partir de variáveis de ambiente"""
        settings = cls()
        
        # TTS Settings
        if os.getenv('TTS_ENGINE'):
            settings.tts.default_engine = TTSEngine(os.getenv('TTS_ENGINE'))
        if os.getenv('TTS_MAX_TEXT_LENGTH'):
            settings.tts.max_text_length = int(os.getenv('TTS_MAX_TEXT_LENGTH'))
        if os.getenv('TTS_SAMPLE_RATE'):
            settings.tts.sample_rate = int(os.getenv('TTS_SAMPLE_RATE'))
        
        # Audio Settings
        if os.getenv('AUDIO_FORMAT'):
            settings.audio.default_format = AudioFormat(os.getenv('AUDIO_FORMAT'))
        if os.getenv('AUDIO_BITRATE'):
            settings.audio.bitrate = os.getenv('AUDIO_BITRATE')
        
        # Cache Settings
        if os.getenv('CACHE_ENABLED'):
            settings.cache.enabled = os.getenv('CACHE_ENABLED').lower() == 'true'
        if os.getenv('CACHE_MAX_SIZE_MB'):
            settings.cache.max_size_mb = int(os.getenv('CACHE_MAX_SIZE_MB'))
        
        # Monitoring Settings
        if os.getenv('LOG_LEVEL'):
            settings.monitoring.log_level = LogLevel(os.getenv('LOG_LEVEL'))
        
        # Directory Settings
        if os.getenv('OUTPUT_DIR'):
            settings.directories.output_dir = Path(os.getenv('OUTPUT_DIR'))
        if os.getenv('VOICES_DIR'):
            settings.directories.voices_dir = Path(os.getenv('VOICES_DIR'))
        
        return settings
    
    @classmethod
    def from_dict(cls, config: Dict[str, Any]) -> 'ApplicationSettings':
        """Cria configurações a partir de dicionário"""
        settings = cls()
        
        # Aplicar configurações do dicionário
        if 'tts' in config:
            tts_config = config['tts']
            if 'default_engine' in tts_config:
                settings.tts.default_engine = TTSEngine(tts_config['default_engine'])
            if 'max_text_length' in tts_config:
                settings.tts.max_text_length = tts_config['max_text_length']
            if 'sample_rate' in tts_config:
                settings.tts.sample_rate = tts_config['sample_rate']
        
        if 'audio' in config:
            audio_config = config['audio']
            if 'default_format' in audio_config:
                settings.audio.default_format = AudioFormat(audio_config['default_format'])
            if 'bitrate' in audio_config:
                settings.audio.bitrate = audio_config['bitrate']
        
        # Continuar para outras seções conforme necessário...
        
        return settings
    
    def to_dict(self) -> Dict[str, Any]:
        """Converte configurações para dicionário"""
        return {
            'tts': {
                'default_engine': self.tts.default_engine.value,
                'max_text_length': self.tts.max_text_length,
                'sample_rate': self.tts.sample_rate,
                'enable_cache': self.tts.enable_cache,
                'retry_attempts': self.tts.retry_attempts,
                'timeout_seconds': self.tts.timeout_seconds
            },
            'audio': {
                'default_format': self.audio.default_format.value,
                'bitrate': self.audio.bitrate,
                'target_lufs': self.audio.target_lufs,
                'normalize_audio': self.audio.normalize_audio,
                'quality_check_enabled': self.audio.quality_check_enabled
            },
            'cache': {
                'enabled': self.cache.enabled,
                'max_size_mb': self.cache.max_size_mb,
                'ttl_hours': self.cache.ttl_hours,
                'cleanup_threshold': self.cache.cleanup_threshold
            },
            'monitoring': {
                'performance_monitoring_enabled': self.monitoring.performance_monitoring_enabled,
                'event_publishing_enabled': self.monitoring.event_publishing_enabled,
                'log_level': self.monitoring.log_level.value,
                'metrics_enabled': self.monitoring.metrics_enabled
            },
            'directories': {
                'output_dir': str(self.directories.output_dir),
                'segments_dir': str(self.directories.segments_dir),
                'temp_dir': str(self.directories.temp_dir),
                'cache_dir': str(self.directories.cache_dir),
                'voices_dir': str(self.directories.voices_dir)
            },
            'max_workers': self.max_workers,
            'debug_mode': self.debug_mode
        }
    
    def validate(self) -> List[str]:
        """Valida configurações e retorna lista de problemas"""
        issues = []
        
        # Validar diretórios
        if not self.directories.voices_dir.exists():
            issues.append(f"Diretório de vozes não existe: {self.directories.voices_dir}")
        
        # Validar configurações TTS
        if self.tts.max_text_length < 10:
            issues.append("max_text_length muito baixo (mínimo 10)")
        
        if not 8000 <= self.tts.sample_rate <= 48000:
            issues.append("sample_rate deve estar entre 8000 e 48000")
        
        # Validar configurações de cache
        if self.cache.max_size_mb < 10:
            issues.append("Cache size muito baixo (mínimo 10MB)")
        
        return issues 