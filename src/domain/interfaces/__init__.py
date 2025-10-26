"""
🔌 DOMAIN INTERFACES - Contratos e Protocolos
Define os contratos que as camadas externas devem implementar

Seguindo Hexagonal Architecture:
- Interfaces definem "o que" fazer, não "como" fazer
- Camadas externas implementam essas interfaces
- Domain não depende de implementações concretas
"""

from .tts_port import ITTSAdapter
from .audio_processor_port import IAudioProcessor
from .text_processor_port import ITextProcessor
from .cache_port import ICacheManager
from .repository_ports import IVoiceRepository, IConfigRepository
from .event_publisher_port import IEventPublisher
from .performance_monitor_port import IPerformanceMonitor

__all__ = [
    'ITTSAdapter',
    'IAudioProcessor', 
    'ITextProcessor',
    'ICacheManager',
    'IVoiceRepository',
    'IConfigRepository',
    'IEventPublisher',
    'IPerformanceMonitor'
] 