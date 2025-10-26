"""
📝 TEXT PROCESSOR PORT - Interface para Processamento de Texto
Define o contrato para processamento e preparação de texto para TTS
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional


class ITextProcessor(ABC):
    """
    Port: Contrato para processamento de texto
    Define operações para preparar texto para síntese TTS
    """
    
    @abstractmethod
    def clean_text(self, text: str) -> str:
        """
        Limpa e normaliza texto para síntese
        
        Args:
            text: Texto bruto
            
        Returns:
            Texto limpo e normalizado
        """
        pass
    
    @abstractmethod
    def split_into_chunks(self, text: str, max_chunk_size: int = 180) -> List[str]:
        """
        Divide texto em chunks menores para síntese
        
        Args:
            text: Texto a ser dividido
            max_chunk_size: Tamanho máximo do chunk
            
        Returns:
            Lista de chunks de texto
        """
        pass
    
    @abstractmethod
    def validate_text_for_synthesis(self, text: str) -> Dict[str, Any]:
        """
        Valida se o texto está adequado para síntese
        
        Args:
            text: Texto a ser validado
            
        Returns:
            Resultado da validação com métricas
        """
        pass
    
    @abstractmethod
    def estimate_synthesis_time(self, text: str, speed_factor: float = 1.0) -> float:
        """
        Estima tempo de síntese baseado no texto
        
        Args:
            text: Texto a ser sintetizado
            speed_factor: Fator de velocidade
            
        Returns:
            Tempo estimado em segundos
        """
        pass
    
    @abstractmethod
    def apply_pronunciation_fixes(self, text: str, language: str = "pt-BR") -> str:
        """
        Aplica correções de pronúncia específicas do idioma
        
        Args:
            text: Texto original
            language: Idioma do texto
            
        Returns:
            Texto com correções aplicadas
        """
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """
        Verifica se o processador está disponível
        
        Returns:
            True se disponível
        """
        pass 