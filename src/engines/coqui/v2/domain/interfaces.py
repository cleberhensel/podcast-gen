"""
🔌 DOMAIN INTERFACES - Contratos e Protocolos
Define os contratos que as camadas externas devem implementar

Seguindo Hexagonal Architecture:
- Interfaces definem "o que" fazer, não "como" fazer
- Camadas externas implementam essas interfaces
- Domain não depende de implementações concretas
- Facilita testes com mocks e diferentes implementações
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Protocol, runtime_checkable
import numpy as np

from .models import (
    SynthesisRequest, 
    SynthesisResult, 
    VoiceProfile, 
    SynthesisParams, 
    AudioConfig,
    QualityPreset
)


# 🔌 PRIMARY PORTS (Application → Domain)

@runtime_checkable
class ITTSAdapter(Protocol):
    """
    Port: Contrato para adaptadores TTS
    Define como o domínio interage com engines TTS específicos
    """
    
    def initialize(self, config: Dict[str, Any]) -> bool:
        """
        Inicializa o adaptador TTS
        
        Args:
            config: Configurações específicas do engine
            
        Returns:
            True se inicializou com sucesso
        """
        ...
    
    def synthesize_chunk(
        self, 
        text: str, 
        voice_profile: VoiceProfile, 
        params: SynthesisParams
    ) -> np.ndarray:
        """
        Sintetiza um chunk de texto usando o engine TTS
        
        Args:
            text: Texto a ser sintetizado (já limpo e segmentado)
            voice_profile: Perfil de voz validado
            params: Parâmetros de síntese configurados
            
        Returns:
            Array numpy com dados de áudio
            
        Raises:
            TTSAdapterError: Se síntese falhar
        """
        ...
    
    def is_available(self) -> bool:
        """
        Verifica se o adaptador está disponível e funcional
        
        Returns:
            True se pode ser usado para síntese
        """
        ...
    
    def get_supported_languages(self) -> List[str]:
        """
        Retorna idiomas suportados pelo adaptador
        
        Returns:
            Lista de códigos de idioma (ex: ['pt', 'en', 'es'])
        """
        ...
    
    def validate_voice_compatibility(self, voice_profile: VoiceProfile) -> bool:
        """
        Valida se uma voz é compatível com este adaptador
        
        Args:
            voice_profile: Perfil de voz a validar
            
        Returns:
            True se compatível
        """
        ...


@runtime_checkable
class IAudioProcessor(Protocol):
    """
    Port: Contrato para processamento de áudio
    Define como o domínio processa e otimiza áudio
    """
    
    def process_audio(
        self, 
        audio: np.ndarray, 
        config: AudioConfig
    ) -> np.ndarray:
        """
        Processa áudio com configurações específicas
        
        Args:
            audio: Array de áudio bruto
            config: Configurações de processamento
            
        Returns:
            Array de áudio processado
            
        Raises:
            AudioProcessingError: Se processamento falhar
        """
        ...
    
    def concatenate_chunks(
        self, 
        chunks: List[np.ndarray], 
        pause_duration: float = 0.1
    ) -> np.ndarray:
        """
        Concatena chunks com pausas configuráveis
        
        Args:
            chunks: Lista de arrays de áudio
            pause_duration: Duração da pausa entre chunks (segundos)
            
        Returns:
            Array de áudio concatenado
        """
        ...
    
    def convert_to_bytes(
        self, 
        audio: np.ndarray, 
        sample_rate: int,
        bit_depth: int = 16
    ) -> bytes:
        """
        Converte array numpy para bytes WAV
        
        Args:
            audio: Array de áudio
            sample_rate: Taxa de amostragem
            bit_depth: Profundidade de bits
            
        Returns:
            Dados de áudio em formato WAV
        """
        ...
    
    def analyze_quality(self, audio: np.ndarray, sample_rate: int) -> Dict[str, float]:
        """
        Analisa qualidade do áudio gerado
        
        Args:
            audio: Array de áudio
            sample_rate: Taxa de amostragem
            
        Returns:
            Métricas de qualidade (SNR, LUFS, etc.)
        """
        ...
    
    def apply_enhancement(self, audio: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        Aplica melhorias de qualidade ao áudio
        
        Args:
            audio: Array de áudio
            sample_rate: Taxa de amostragem
            
        Returns:
            Array de áudio melhorado
        """
        ...


@runtime_checkable
class ITextProcessor(Protocol):
    """
    Port: Contrato para processamento de texto
    Define como o domínio prepara texto para síntese
    """
    
    def clean_text(self, text: str) -> str:
        """
        Limpa e normaliza texto para TTS
        
        Args:
            text: Texto bruto
            
        Returns:
            Texto limpo e normalizado
        """
        ...
    
    def segment_text(self, text: str, max_length: int) -> List[str]:
        """
        Segmenta texto em chunks apropriados para TTS
        
        Args:
            text: Texto a segmentar
            max_length: Comprimento máximo por chunk
            
        Returns:
            Lista de chunks de texto
        """
        ...
    
    def extract_pronunciation_hints(self, text: str) -> Dict[str, str]:
        """
        Extrai dicas de pronúncia do texto
        
        Args:
            text: Texto a analisar
            
        Returns:
            Dicionário palavra -> pronúncia
        """
        ...
    
    def estimate_speech_duration(self, text: str, speed: float = 1.0) -> float:
        """
        Estima duração da fala para um texto
        
        Args:
            text: Texto a analisar
            speed: Velocidade de fala
            
        Returns:
            Duração estimada em segundos
        """
        ...


@runtime_checkable
class IVoiceValidator(Protocol):
    """
    Port: Contrato para validação de vozes
    Define como o domínio valida arquivos de voz
    """
    
    def validate_voice_file(self, file_path: str) -> bool:
        """
        Valida arquivo de voz para qualidade e compatibilidade
        
        Args:
            file_path: Caminho para arquivo de áudio
            
        Returns:
            True se válido
        """
        ...
    
    def analyze_voice_characteristics(self, file_path: str) -> Dict[str, Any]:
        """
        Analisa características da voz
        
        Args:
            file_path: Caminho para arquivo de áudio
            
        Returns:
            Características detectadas (gênero, idade estimada, etc.)
        """
        ...
    
    def get_voice_quality_score(self, file_path: str) -> float:
        """
        Calcula score de qualidade da voz
        
        Args:
            file_path: Caminho para arquivo de áudio
            
        Returns:
            Score de 0.0 a 1.0
        """
        ...
    
    def suggest_optimal_settings(self, voice_profile: VoiceProfile) -> SynthesisParams:
        """
        Sugere configurações ótimas para uma voz específica
        
        Args:
            voice_profile: Perfil de voz
            
        Returns:
            Parâmetros de síntese recomendados
        """
        ...


@runtime_checkable
class ICacheManager(Protocol):
    """
    Port: Contrato para gerenciamento de cache
    Define como o domínio armazena e recupera áudio do cache
    """
    
    def get_cached_audio(self, cache_key: str) -> Optional[bytes]:
        """
        Obtém áudio do cache
        
        Args:
            cache_key: Chave única do cache
            
        Returns:
            Dados de áudio ou None se não encontrado
        """
        ...
    
    def cache_audio(
        self, 
        cache_key: str, 
        audio_data: bytes, 
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Armazena áudio no cache
        
        Args:
            cache_key: Chave única do cache
            audio_data: Dados de áudio
            metadata: Metadados opcionais
        """
        ...
    
    def invalidate_cache(self, pattern: Optional[str] = None) -> int:
        """
        Invalida entradas do cache
        
        Args:
            pattern: Padrão para filtrar (None = limpar tudo)
            
        Returns:
            Número de entradas removidas
        """
        ...
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Retorna estatísticas do cache
        
        Returns:
            Estatísticas (hit rate, size, etc.)
        """
        ...


@runtime_checkable
class IPerformanceMonitor(Protocol):
    """
    Port: Contrato para monitoramento de performance
    Define como o domínio monitora e otimiza performance
    """
    
    def start_operation(self, operation_id: str) -> None:
        """
        Inicia monitoramento de uma operação
        
        Args:
            operation_id: Identificador único da operação
        """
        ...
    
    def end_operation(self, operation_id: str) -> float:
        """
        Finaliza monitoramento de uma operação
        
        Args:
            operation_id: Identificador único da operação
            
        Returns:
            Tempo decorrido em segundos
        """
        ...
    
    def record_metric(self, metric_name: str, value: float) -> None:
        """
        Registra uma métrica
        
        Args:
            metric_name: Nome da métrica
            value: Valor da métrica
        """
        ...
    
    def get_performance_report(self) -> Dict[str, Any]:
        """
        Gera relatório de performance
        
        Returns:
            Relatório com métricas e estatísticas
        """
        ...


# 🔌 SECONDARY PORTS (Domain → Infrastructure)

class IConfigurationRepository(ABC):
    """
    Port: Contrato para persistência de configurações
    Define como o domínio persiste e recupera configurações
    """
    
    @abstractmethod
    def save_voice_profile(self, voice_profile: VoiceProfile) -> None:
        """Salva perfil de voz"""
        pass
    
    @abstractmethod
    def load_voice_profile(self, voice_id: str) -> Optional[VoiceProfile]:
        """Carrega perfil de voz"""
        pass
    
    @abstractmethod
    def list_voice_profiles(self) -> List[VoiceProfile]:
        """Lista todos os perfis de voz"""
        pass
    
    @abstractmethod
    def save_preset(self, name: str, preset: Dict[str, Any]) -> None:
        """Salva preset de configuração"""
        pass
    
    @abstractmethod
    def load_preset(self, name: str) -> Optional[Dict[str, Any]]:
        """Carrega preset de configuração"""
        pass


class IEventPublisher(ABC):
    """
    Port: Contrato para publicação de eventos
    Define como o domínio comunica mudanças de estado
    """
    
    @abstractmethod
    def publish_synthesis_started(self, request: SynthesisRequest) -> None:
        """Publica evento de início de síntese"""
        pass
    
    @abstractmethod
    def publish_synthesis_completed(self, result: SynthesisResult) -> None:
        """Publica evento de síntese completada"""
        pass
    
    @abstractmethod
    def publish_synthesis_failed(self, error: Exception, request: SynthesisRequest) -> None:
        """Publica evento de falha na síntese"""
        pass
    
    @abstractmethod
    def publish_voice_validated(self, voice_profile: VoiceProfile) -> None:
        """Publica evento de voz validada"""
        pass


# 🎯 DOMAIN SERVICES (Business Logic)

class IQualityAssessmentService(ABC):
    """
    Domain Service: Avaliação de qualidade
    Encapsula lógica complexa de avaliação de qualidade de áudio
    """
    
    @abstractmethod
    def assess_synthesis_quality(
        self, 
        audio_data: bytes, 
        original_text: str,
        voice_profile: VoiceProfile
    ) -> float:
        """
        Avalia qualidade da síntese
        
        Args:
            audio_data: Dados de áudio gerados
            original_text: Texto original
            voice_profile: Perfil de voz usado
            
        Returns:
            Score de qualidade (0.0 - 1.0)
        """
        pass
    
    @abstractmethod
    def suggest_quality_improvements(
        self, 
        result: SynthesisResult
    ) -> List[Dict[str, Any]]:
        """
        Sugere melhorias de qualidade
        
        Args:
            result: Resultado da síntese
            
        Returns:
            Lista de sugestões de melhoria
        """
        pass


class IVoiceMatchingService(ABC):
    """
    Domain Service: Matching de vozes
    Encapsula lógica de seleção e matching de vozes
    """
    
    @abstractmethod
    def find_best_voice(
        self, 
        requirements: Dict[str, Any],
        available_voices: List[VoiceProfile]
    ) -> Optional[VoiceProfile]:
        """
        Encontra a melhor voz baseada em requisitos
        
        Args:
            requirements: Requisitos de voz (gênero, idioma, etc.)
            available_voices: Vozes disponíveis
            
        Returns:
            Melhor voz encontrada ou None
        """
        pass
    
    @abstractmethod
    def calculate_voice_similarity(
        self, 
        voice1: VoiceProfile, 
        voice2: VoiceProfile
    ) -> float:
        """
        Calcula similaridade entre duas vozes
        
        Args:
            voice1: Primeira voz
            voice2: Segunda voz
            
        Returns:
            Score de similaridade (0.0 - 1.0)
        """
        pass


# 🎯 FACTORY INTERFACES

class IPresetFactory(ABC):
    """
    Factory: Criação de presets
    Define como criar configurações pré-definidas
    """
    
    @abstractmethod
    def create_quality_preset(self, preset_type: QualityPreset) -> Dict[str, Any]:
        """Cria preset de qualidade"""
        pass
    
    @abstractmethod
    def create_voice_preset(self, voice_type: str) -> VoiceProfile:
        """Cria preset de voz"""
        pass
    
    @abstractmethod
    def create_audio_config_preset(self, use_case: str) -> AudioConfig:
        """Cria preset de configuração de áudio"""
        pass 