"""
⚙️ DEPENDENCY INJECTION CONTAINER
Container para gerenciar dependências seguindo Clean Architecture
"""

import logging
from typing import Dict, Any, Type, TypeVar, Optional, Callable
from abc import ABC
from pathlib import Path

from ..domain.interfaces.tts_port import ITTSAdapter
from ..domain.interfaces.audio_processor_port import IAudioProcessor
from ..domain.interfaces.text_processor_port import ITextProcessor
from ..domain.interfaces.cache_port import ICacheManager
from ..domain.interfaces.performance_monitor_port import IPerformanceMonitor
from ..domain.interfaces.event_publisher_port import IEventPublisher

logger = logging.getLogger(__name__)

T = TypeVar('T')


class DIContainer:
    """
    Container de Injeção de Dependências
    Gerencia instâncias e suas dependências seguindo princípios SOLID
    """
    
    def __init__(self, initial_config: Optional[Dict[str, Any]] = None):
        self._services: Dict[Type, Any] = {}
        self._singletons: Dict[Type, Any] = {}
        self._factories: Dict[Type, Callable] = {}
        self._configs: Dict[str, Any] = {}
        
        # Aplicar configuração inicial se fornecida
        if initial_config:
            self._configs.update(initial_config)
        
        logger.info("🏗️ DIContainer inicializado")
    
    def register_singleton(self, interface: Type[T], implementation: T) -> None:
        """
        Registra uma instância singleton
        
        Args:
            interface: Interface/tipo a ser registrado
            implementation: Implementação concreta
        """
        self._singletons[interface] = implementation
        logger.debug(f"🔧 Singleton registrado: {interface.__name__} -> {type(implementation).__name__}")
    
    def register_factory(self, interface: Type[T], factory: Callable[[], T]) -> None:
        """
        Registra factory para criar instâncias
        
        Args:
            interface: Interface/tipo a ser registrado
            factory: Factory function que cria instâncias
        """
        self._factories[interface] = factory
        logger.debug(f"🏭 Factory registrada: {interface.__name__}")
    
    def register_config(self, key: str, value: Any) -> None:
        """
        Registra configuração
        
        Args:
            key: Chave da configuração
            value: Valor da configuração
        """
        self._configs[key] = value
        logger.debug(f"⚙️ Configuração registrada: {key}")
    
    def get(self, interface: Type[T]) -> T:
        """
        Obtém instância do tipo especificado
        
        Args:
            interface: Interface/tipo desejado
            
        Returns:
            Instância do tipo
            
        Raises:
            ValueError: Se tipo não está registrado
        """
        # Verificar singletons primeiro
        if interface in self._singletons:
            return self._singletons[interface]
        
        # Verificar factories
        if interface in self._factories:
            instance = self._factories[interface]()
            logger.debug(f"🏭 Instância criada via factory: {interface.__name__}")
            return instance
        
        # Verificar se é uma implementação concreta registrada
        if interface in self._services:
            return self._services[interface]
        
        raise ValueError(f"Tipo não registrado: {interface.__name__}")
    
    def get_config(self, key: str, default: Any = None) -> Any:
        """
        Obtém configuração
        
        Args:
            key: Chave da configuração
            default: Valor padrão se não encontrar
            
        Returns:
            Valor da configuração
        """
        return self._configs.get(key, default)
    
    def has(self, interface: Type) -> bool:
        """
        Verifica se tipo está registrado
        
        Args:
            interface: Interface/tipo a verificar
            
        Returns:
            True se registrado
        """
        return (
            interface in self._singletons or 
            interface in self._factories or 
            interface in self._services
        )
    
    def configure_defaults(self) -> None:
        """Configura dependências padrão do sistema"""
        logger.info("🔧 Configurando dependências padrão...")
        
        # Registrar factories para adaptadores
        self.register_factory(ITTSAdapter, self._create_default_tts_adapter)
        self.register_factory(IAudioProcessor, self._create_default_audio_processor)
        self.register_factory(ITextProcessor, self._create_default_text_processor)
        self.register_factory(ICacheManager, self._create_default_cache_manager)
        self.register_factory(IPerformanceMonitor, self._create_default_performance_monitor)
        self.register_factory(IEventPublisher, self._create_default_event_publisher)
        
        # Configurações padrão
        self.register_config('tts_engine', 'coqui')
        self.register_config('audio_sample_rate', 24000)
        self.register_config('max_text_length', 180)
        self.register_config('cache_enabled', True)
        self.register_config('cache_size_mb', 1000)
        self.register_config('audio_processor', 'simple')
        self.register_config('text_processor', 'basic')
        self.register_config('performance_monitoring_enabled', True)
        self.register_config('event_publishing_enabled', True)
        
        logger.info("✅ Dependências padrão configuradas")
    
    def _create_default_tts_adapter(self) -> ITTSAdapter:
        """Cria adaptador TTS padrão"""
        config = {
            'max_text_length': self.get_config('max_text_length', 180),
            'sample_rate': self.get_config('audio_sample_rate', 24000),
            'enable_gpu': self.get_config('enable_gpu', True),
            'model_cache_size': self.get_config('model_cache_size', 2),
            'use_speaker_cloning': self.get_config('use_speaker_cloning', True),
            'synthesis_timeout': self.get_config('synthesis_timeout', 30.0),
            'model_name': self.get_config('model_name', 'tts_models/pt/cv/vits')
        }
        
        # Escolher adaptador TTS baseado na configuração
        tts_engine = self.get_config('tts_engine', 'coqui').lower()
        
        if tts_engine == 'coqui':
            from src.infrastructure.tts_adapters import CoquiTTSAdapter
            tts_adapter = CoquiTTSAdapter(
                enable_gpu=config['enable_gpu'],
                model_cache_size=config['model_cache_size']
            )
        elif tts_engine == 'piper':
            from src.infrastructure.tts_adapters import PiperTTSAdapter
            tts_adapter = PiperTTSAdapter(
                piper_executable=self.get_config('piper_executable'),
                models_directory=self.get_config('piper_models_directory'),
                auto_download=self.get_config('piper_auto_download', True),
                max_cache_size=self.get_config('piper_cache_size', 5)
            )
        else:
            # Fallback para adaptador simples local
            from src.infrastructure.tts_adapters.simple_coqui_adapter import SimpleCoquiAdapter
            tts_adapter = SimpleCoquiAdapter()
        
        # Inicializar adaptador TTS com configurações completas
        tts_adapter.initialize(config)
        return tts_adapter
    
    def _create_default_audio_processor(self) -> IAudioProcessor:
        """Cria processador de áudio padrão"""
        from ..infrastructure.audio_processors.simple_audio_processor import SimpleAudioProcessor
        return SimpleAudioProcessor()
    
    def _create_default_text_processor(self) -> ITextProcessor:
        """Cria processador de texto padrão"""
        from ..infrastructure.text_processors.basic_text_processor import BasicTextProcessor
        return BasicTextProcessor()
    
    def _create_default_cache_manager(self) -> ICacheManager:
        """Cria gerenciador de cache padrão"""
        from ..infrastructure.cache.file_cache_manager import FileCacheManager
        
        cache_size_mb = self.get_config('cache_size_mb', 1000)
        return FileCacheManager(max_cache_size_mb=cache_size_mb)
    
    def _create_default_performance_monitor(self) -> IPerformanceMonitor:
        """Cria monitor de performance padrão"""
        from ..infrastructure.monitoring.logging_performance_monitor import LoggingPerformanceMonitor
        enabled = self.get_config('performance_monitoring_enabled', True)
        return LoggingPerformanceMonitor(enabled=enabled)
    
    def _create_default_event_publisher(self) -> IEventPublisher:
        """Cria publicador de eventos padrão"""
        from ..infrastructure.events.console_event_publisher import ConsoleEventPublisher
        return ConsoleEventPublisher(
            enabled=self.get_config('event_publishing_enabled', True)
        )
    
    def configure_tts(
        self, 
        engine: str = "coqui", 
        model_name: str = "tts_models/pt/cv/vits",
        device: str = "auto",
        enable_gpu: bool = True
    ) -> None:
        """
        Configura engine TTS
        
        Args:
            engine: Engine TTS (coqui, piper, etc.)
            model_name: Nome do modelo
            device: Dispositivo (auto, cpu, cuda, mps)
            enable_gpu: Habilitar GPU se disponível
        """
        self.register_config('tts_engine', engine)
        self.register_config('model_name', model_name)
        self.register_config('device', device)
        self.register_config('enable_gpu', enable_gpu)
        
        logger.info(f"🗣️ TTS configurado: {engine} ({model_name})")
    
    def configure_cache(
        self,
        cache_dir: str = "cache/tts",
        max_cache_size_mb: int = 1000,
        default_ttl: float = 86400.0,
        enabled: bool = True
    ) -> None:
        """
        Configura cache
        
        Args:
            cache_dir: Diretório do cache
            max_cache_size_mb: Tamanho máximo em MB
            default_ttl: TTL padrão em segundos
            enabled: Habilitar cache
        """
        self.register_config('cache_enabled', enabled)
        self.register_config('cache_dir', cache_dir)
        self.register_config('cache_size_mb', max_cache_size_mb)
        self.register_config('cache_ttl', default_ttl)
        
        logger.info(f"💾 Cache configurado: {cache_dir} ({max_cache_size_mb}MB)")
    
    def configure_monitoring(
        self,
        enabled: bool = True,
        alert_thresholds: Dict[str, float] = None
    ) -> None:
        """
        Configura monitoramento de performance
        
        Args:
            enabled: Habilitar monitoramento
            alert_thresholds: Limites para alertas
        """
        self.register_config('performance_monitoring_enabled', enabled)
        self.register_config('alert_thresholds', alert_thresholds or {})
        
        logger.info(f"📊 Monitoramento configurado: {'ativo' if enabled else 'inativo'}")
    
    def configure_events(
        self,
        enabled: bool = True,
        enable_colors: bool = True,
        enable_json_output: bool = False,
        min_severity: str = "info"
    ) -> None:
        """
        Configura publicação de eventos
        
        Args:
            enabled: Habilitar eventos
            enable_colors: Habilitar cores no console
            enable_json_output: Output JSON estruturado
            min_severity: Severidade mínima
        """
        self.register_config('event_publishing_enabled', enabled)
        self.register_config('events_enable_colors', enable_colors)
        self.register_config('events_json_output', enable_json_output)
        self.register_config('events_min_severity', min_severity)
        
        logger.info(f"📢 Eventos configurados: {'ativo' if enabled else 'inativo'}")

    def configure_audio(
        self,
        sample_rate: int = 22050,
        quality: str = "high",
        enable_normalization: bool = True,
        target_lufs: float = -16.0
    ) -> None:
        """
        Configura processamento de áudio
        
        Args:
            sample_rate: Taxa de amostragem
            quality: Qualidade (low, medium, high)
            enable_normalization: Habilitar normalização
            target_lufs: LUFS alvo
        """
        self.register_config('audio_sample_rate', sample_rate)
        self.register_config('audio_quality', quality)
        self.register_config('audio_enable_normalization', enable_normalization)
        self.register_config('audio_target_lufs', target_lufs)
        
        logger.info(f"🔊 Áudio configurado: {sample_rate}Hz ({quality})")

    def configure_text_processing(
        self,
        max_chunk_length: int = 180,
        min_chunk_length: int = 20,
        language: str = "pt-BR"
    ) -> None:
        """
        Configura processamento de texto
        
        Args:
            max_chunk_length: Tamanho máximo do chunk
            min_chunk_length: Tamanho mínimo do chunk
            language: Idioma para processamento
        """
        self.register_config('max_text_length', max_chunk_length)
        self.register_config('min_text_length', min_chunk_length)
        self.register_config('text_language', language)
        
        logger.info(f"📝 Texto configurado: chunks {min_chunk_length}-{max_chunk_length} ({language})")

    def get_tts_adapter(self) -> ITTSAdapter:
        """Obtém adaptador TTS configurado"""
        return self.get(ITTSAdapter)
    
    def get_audio_processor(self) -> IAudioProcessor:
        """Obtém processador de áudio configurado"""
        return self.get(IAudioProcessor)
    
    def get_text_processor(self) -> ITextProcessor:
        """Obtém processador de texto configurado"""
        return self.get(ITextProcessor)
    
    def get_cache_manager(self) -> ICacheManager:
        """Obtém gerenciador de cache configurado"""
        return self.get(ICacheManager)
    
    def get_performance_monitor(self) -> IPerformanceMonitor:
        """Obtém monitor de performance configurado"""
        return self.get(IPerformanceMonitor)
    
    def get_event_publisher(self) -> IEventPublisher:
        """Obtém publicador de eventos configurado"""
        return self.get(IEventPublisher)

    def get_synthesis_service(self):
        """Obtém serviço de síntese configurado"""
        from ..application.services.synthesis_service import SynthesisService
        
        if not hasattr(self, '_synthesis_service'):
            self._synthesis_service = SynthesisService(
                tts_adapter=self.get_tts_adapter(),
                text_processor=self.get_text_processor(),
                audio_processor=self.get_audio_processor(),
                cache_manager=self.get_cache_manager(),
                performance_monitor=self.get_performance_monitor(),
                event_publisher=self.get_event_publisher()
            )
        
        return self._synthesis_service

    def get_podcast_generation_service(self):
        """Obtém serviço de geração de podcast configurado"""
        from ..application.services.podcast_generation_service import PodcastGenerationService
        
        if not hasattr(self, '_podcast_service'):
            self._podcast_service = PodcastGenerationService(
                synthesis_service=self.get_synthesis_service(),
                performance_monitor=self.get_performance_monitor(),
                event_publisher=self.get_event_publisher(),
                output_directory=Path(self.get_config('output_directory', 'output'))
            )
        
        return self._podcast_service
    
    def setup_for_podcast_generation(self) -> None:
        """Configura container para geração de podcast"""
        logger.info("🎯 Configurando container para geração de podcast...")
        
        # Importar services
        from ..application.services.synthesis_service import SynthesisService
        from ..application.services.podcast_generation_service import PodcastGenerationService
        
        # Registrar factory para SynthesisService
        def create_synthesis_service() -> SynthesisService:
            tts_adapter = self.get(ITTSAdapter)
            audio_processor = self.get(IAudioProcessor)
            text_processor = self.get(ITextProcessor)
            cache_manager = self.get(ICacheManager) if self.get_config('cache_enabled', True) else None
            performance_monitor = self.get(IPerformanceMonitor)
            event_publisher = self.get(IEventPublisher)
            
            return SynthesisService(
                tts_adapter=tts_adapter,
                audio_processor=audio_processor,
                text_processor=text_processor,
                cache_manager=cache_manager,
                performance_monitor=performance_monitor,
                event_publisher=event_publisher
            )
        
        self.register_factory(SynthesisService, create_synthesis_service)
        
        # Registrar factory para PodcastGenerationService
        def create_podcast_generation_service() -> PodcastGenerationService:
            synthesis_service = self.get(SynthesisService)
            performance_monitor = self.get(IPerformanceMonitor)
            event_publisher = self.get(IEventPublisher)
            
            return PodcastGenerationService(
                synthesis_service=synthesis_service,
                performance_monitor=performance_monitor,
                event_publisher=event_publisher,
            )
        
        self.register_factory(PodcastGenerationService, create_podcast_generation_service)
        
        logger.info("✅ Container configurado para geração de podcast")
    
    def create_podcast_generation_service(self):
        """Método simplificado para criar PodcastGenerationService"""
        # Configurar padrões se não configurado
        if not self.has(ITTSAdapter):
            self.configure_defaults()
            self.setup_for_podcast_generation()
        
        # Importar PodcastGenerationService
        from ..application.services.podcast_generation_service import PodcastGenerationService
        
        # Retornar instância
        return self.get(PodcastGenerationService)
    
    def get_status(self) -> Dict[str, Any]:
        """Retorna status do container"""
        return {
            'singletons_count': len(self._singletons),
            'factories_count': len(self._factories),
            'services_count': len(self._services),
            'configs_count': len(self._configs),
            'registered_types': [
                t.__name__ for t in 
                list(self._singletons.keys()) + 
                list(self._factories.keys()) + 
                list(self._services.keys())
            ],
            'configurations': list(self._configs.keys())
        }
    
    def validate_configuration(self) -> Dict[str, Any]:
        """
        Valida configuração do container
        
        Returns:
            Relatório de validação
        """
        report = {
            'valid': True,
            'issues': [],
            'warnings': []
        }
        
        # Verificar se TTS adapter está registrado
        if not self.has(ITTSAdapter):
            report['issues'].append("ITTSAdapter não registrado")
            report['valid'] = False
        
        # Verificar interfaces de monitoramento e eventos
        if not self.has(IPerformanceMonitor):
            report['warnings'].append("IPerformanceMonitor não registrado (usará fallback se service permitir None)")
        if not self.has(IEventPublisher):
            report['warnings'].append("IEventPublisher não registrado (usará fallback se service permitir None)")

        # Verificar configurações essenciais
        essential_configs = ['tts_engine', 'audio_sample_rate']
        for config_key in essential_configs:
            if config_key not in self._configs:
                report['warnings'].append(f"Configuração '{config_key}' não definida")
        
        # Tentar criar instâncias críticas
        critical_interfaces = [ITTSAdapter, IAudioProcessor, ITextProcessor, ICacheManager, IPerformanceMonitor, IEventPublisher]
        for interface in critical_interfaces:
            try:
                instance = self.get(interface)
                if hasattr(instance, 'is_available') and callable(getattr(instance, 'is_available')) and not instance.is_available():
                     report['warnings'].append(f"Instância de {interface.__name__} não está disponível/habilitada.")
                elif hasattr(instance, 'is_enabled') and callable(getattr(instance, 'is_enabled')) and not instance.is_enabled():
                     report['warnings'].append(f"Instância de {interface.__name__} não está habilitada.")
            except Exception as e:
                report['issues'].append(f"Erro criando instância de {interface.__name__}: {e}")
                if interface in [ITTSAdapter, IAudioProcessor, ITextProcessor]: # Considerar CacheManager crítico também
                    report['valid'] = False
        
        return report 