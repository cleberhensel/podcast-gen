"""
📢 EVENT PUBLISHER PORT - Interface para Publicação de Eventos
Define o contrato para publicação de eventos de domínio e aplicação
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

# Importar modelos de eventos se necessário (ex: SynthesisRequest, SynthesisResult)
# from ..models.synthesis import SynthesisRequest, SynthesisResult 


class IEventPublisher(ABC):
    """
    Port: Contrato para publicação de eventos
    Permite que a camada de aplicação desacople a lógica de notificação
    """
    
    @abstractmethod
    def publish_event(self, event_name: str, payload: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> None:
        """
        Publica um evento genérico
        
        Args:
            event_name: Nome do evento (ex: 'synthesis_started', 'podcast_completed')
            payload: Dados do evento
            context: Contexto adicional
        """
        pass
    
    # Eventos específicos podem ser adicionados para maior clareza e type safety
    # Exemplo:
    # @abstractmethod
    # def publish_synthesis_started(self, request: SynthesisRequest) -> None:
    #     pass
    
    # @abstractmethod
    # def publish_synthesis_completed(self, result: SynthesisResult) -> None:
    #     pass
        
    # @abstractmethod
    # def publish_synthesis_failed(self, error: Exception, request: SynthesisRequest) -> None:
    #     pass
        
    @abstractmethod
    def is_enabled(self) -> bool:
        """
        Verifica se a publicação de eventos está habilitada
        
        Returns:
            True se habilitada
        """
        pass 