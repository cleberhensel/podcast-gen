"""
🏭 FACTORY - Factories para Criação de Adaptadores e Services
Implementa Factory Pattern para criação de instâncias
"""

from typing import Dict, Any, Type, TypeVar
from abc import ABC, abstractmethod

T = TypeVar('T')


class AdapterFactory(ABC):
    """
    Factory abstrata para criação de adaptadores
    """
    
    @abstractmethod
    def create_tts_adapter(self, adapter_type: str, config: Dict[str, Any]) -> Any:
        """Cria adaptador TTS baseado no tipo"""
        pass
    
    @abstractmethod
    def create_audio_processor(self, processor_type: str, config: Dict[str, Any]) -> Any:
        """Cria processador de áudio baseado no tipo"""
        pass


class ServiceFactory(ABC):
    """
    Factory abstrata para criação de services
    """
    
    @abstractmethod
    def create_synthesis_service(self, config: Dict[str, Any]) -> Any:
        """Cria service de síntese"""
        pass
    
    @abstractmethod
    def create_podcast_generation_service(self, config: Dict[str, Any]) -> Any:
        """Cria service de geração de podcast"""
        pass


class DefaultAdapterFactory(AdapterFactory):
    """
    Implementação padrão da factory de adaptadores
    """
    
    def create_tts_adapter(self, adapter_type: str, config: Dict[str, Any]) -> Any:
        """Cria adaptador TTS baseado no tipo"""
        if adapter_type == 'coqui':
            from ..infrastructure.tts_adapters.coqui_adapter import CoquiTTSAdapter
            adapter = CoquiTTSAdapter()
            adapter.initialize(config)
            return adapter
        elif adapter_type == 'macos':
            from ..infrastructure.tts_adapters.macos_adapter import MacOSTTSAdapter
            adapter = MacOSTTSAdapter()
            adapter.initialize(config)
            return adapter
        else:
            raise ValueError(f"Tipo de adaptador TTS não suportado: {adapter_type}")
    
    def create_audio_processor(self, processor_type: str, config: Dict[str, Any]) -> Any:
        """Cria processador de áudio baseado no tipo"""
        if processor_type == 'simple':
            from ..infrastructure.audio_processors.simple_audio_processor import SimpleAudioProcessor
            return SimpleAudioProcessor()
        else:
            raise ValueError(f"Tipo de processador de áudio não suportado: {processor_type}")


class DefaultServiceFactory(ServiceFactory):
    """
    Implementação padrão da factory de services
    """
    
    def create_synthesis_service(self, config: Dict[str, Any]) -> Any:
        """Cria service de síntese"""
        from ..application.services.synthesis_service import SynthesisService
        # Implementação seria similar ao DIContainer
        # Por agora, retorna None pois DIContainer já gerencia isso
        return None
    
    def create_podcast_generation_service(self, config: Dict[str, Any]) -> Any:
        """Cria service de geração de podcast"""
        from ..application.services.podcast_generation_service import PodcastGenerationService
        # Implementação seria similar ao DIContainer
        # Por agora, retorna None pois DIContainer já gerencia isso
        return None 