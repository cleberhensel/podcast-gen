"""
🔌 TTS PORT - Interface para Adaptadores TTS
Define o contrato que todos os adaptadores TTS devem implementar
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
import numpy as np

from ..models.voice_profile import VoiceProfile
from ..models.synthesis import SynthesisParams, SynthesisResult


class ITTSAdapter(ABC):
    """
    Port: Contrato para adaptadores TTS
    Define como o domínio interage com engines TTS específicos
    """
    
    @abstractmethod
    def initialize(self, config: Dict[str, Any]) -> bool:
        """
        Inicializa o adaptador TTS
        
        Args:
            config: Configurações específicas do engine
            
        Returns:
            True se inicializou com sucesso
            
        Raises:
            TTSInitializationError: Se inicialização falhar
        """
        pass
    
    @abstractmethod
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
            VoiceNotAvailableError: Se voz não estiver disponível
        """
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """
        Verifica se o adaptador está disponível e funcional
        
        Returns:
            True se pode ser usado para síntese
        """
        pass
    
    @abstractmethod
    def get_supported_languages(self) -> List[str]:
        """
        Retorna idiomas suportados pelo adaptador
        
        Returns:
            Lista de códigos de idioma (ex: ['pt', 'en', 'es'])
        """
        pass
    
    @abstractmethod
    def validate_voice_compatibility(self, voice_profile: VoiceProfile) -> bool:
        """
        Valida se uma voz é compatível com este adaptador
        
        Args:
            voice_profile: Perfil de voz a validar
            
        Returns:
            True se compatível
        """
        pass
    
    @abstractmethod
    def get_engine_info(self) -> Dict[str, Any]:
        """
        Retorna informações sobre o engine
        
        Returns:
            Dicionário com informações do engine (nome, versão, etc.)
        """
        pass
    
    @abstractmethod
    def test_synthesis(self, test_text: str = "Teste de síntese") -> bool:
        """
        Testa se o adaptador está funcionando corretamente
        
        Args:
            test_text: Texto de teste para síntese
            
        Returns:
            True se teste passou
        """
        pass
    
    @abstractmethod
    def cleanup(self) -> None:
        """
        Limpa recursos utilizados pelo adaptador
        Deve ser chamado quando adaptador não for mais usado
        """
        pass
    
    # MÉTODOS OPCIONAIS (podem ter implementação padrão)
    
    def estimate_synthesis_time(self, text: str, voice_profile: VoiceProfile) -> float:
        """
        Estima tempo necessário para síntese
        
        Args:
            text: Texto a ser sintetizado
            voice_profile: Perfil de voz
            
        Returns:
            Tempo estimado em segundos
        """
        # Implementação padrão baseada no comprimento do texto
        words = len(text.split())
        return words * 0.1  # ~100ms por palavra
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """
        Retorna estatísticas de performance do adaptador
        
        Returns:
            Dicionário com métricas de performance
        """
        return {
            'synthesis_calls': 0,
            'total_time': 0.0,
            'average_time_per_word': 0.0,
            'success_rate': 1.0
        }
    
    def supports_streaming(self) -> bool:
        """
        Verifica se o adaptador suporta síntese em streaming
        
        Returns:
            True se suporta streaming
        """
        return False
    
    def get_voice_recommendations(
        self, 
        language: str, 
        gender: str, 
        style: str
    ) -> List[VoiceProfile]:
        """
        Retorna recomendações de vozes baseadas em critérios
        
        Args:
            language: Idioma desejado
            gender: Gênero desejado
            style: Estilo desejado
            
        Returns:
            Lista de perfis de voz recomendados
        """
        return [] 