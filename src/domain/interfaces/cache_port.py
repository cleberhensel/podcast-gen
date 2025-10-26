"""
💾 CACHE PORT - Interface para Gerenciamento de Cache
Define o contrato para cache de dados de síntese
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from datetime import datetime


class ICacheManager(ABC):
    """
    Port: Contrato para gerenciamento de cache
    Define operações para cache de dados de síntese
    """
    
    @abstractmethod
    def get(self, key: str) -> Optional[bytes]:
        """
        Obtém dados do cache
        
        Args:
            key: Chave do cache
            
        Returns:
            Dados em bytes ou None se não encontrado
        """
        pass
    
    @abstractmethod
    def set(self, key: str, data: bytes, ttl_hours: Optional[int] = None) -> bool:
        """
        Armazena dados no cache
        
        Args:
            key: Chave do cache
            data: Dados a serem armazenados
            ttl_hours: Tempo de vida em horas
            
        Returns:
            True se armazenou com sucesso
        """
        pass
    
    @abstractmethod
    def exists(self, key: str) -> bool:
        """
        Verifica se chave existe no cache
        
        Args:
            key: Chave do cache
            
        Returns:
            True se existe
        """
        pass
    
    @abstractmethod
    def delete(self, key: str) -> bool:
        """
        Remove item do cache
        
        Args:
            key: Chave do cache
            
        Returns:
            True se removeu com sucesso
        """
        pass
    
    @abstractmethod
    def clear(self) -> bool:
        """
        Limpa todo o cache
        
        Returns:
            True se limpou com sucesso
        """
        pass
    
    @abstractmethod
    def get_stats(self) -> Dict[str, Any]:
        """
        Obtém estatísticas do cache
        
        Returns:
            Dicionário com estatísticas
        """
        pass
    
    @abstractmethod
    def cleanup_expired(self) -> int:
        """
        Remove itens expirados do cache
        
        Returns:
            Número de itens removidos
        """
        pass
    
    @abstractmethod
    def is_enabled(self) -> bool:
        """
        Verifica se o cache está habilitado
        
        Returns:
            True se habilitado
        """
        pass 