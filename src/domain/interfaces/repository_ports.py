"""
📁 REPOSITORY PORTS - Interfaces para Persistência
Define contratos para persistência de dados do domínio
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from ..models.voice_profile import VoiceProfile


class IVoiceRepository(ABC):
    """
    Port: Contrato para persistência de perfis de voz
    """
    
    @abstractmethod
    def save(self, voice_profile: VoiceProfile) -> bool:
        """
        Salva perfil de voz
        
        Args:
            voice_profile: Perfil a ser salvo
            
        Returns:
            True se salvou com sucesso
        """
        pass
    
    @abstractmethod
    def get_by_id(self, voice_id: str) -> Optional[VoiceProfile]:
        """
        Obtém perfil por ID
        
        Args:
            voice_id: ID do perfil
            
        Returns:
            Perfil de voz ou None
        """
        pass
    
    @abstractmethod
    def list_all(self) -> List[VoiceProfile]:
        """
        Lista todos os perfis de voz
        
        Returns:
            Lista de perfis
        """
        pass
    
    @abstractmethod
    def delete(self, voice_id: str) -> bool:
        """
        Remove perfil de voz
        
        Args:
            voice_id: ID do perfil
            
        Returns:
            True se removeu com sucesso
        """
        pass
    
    @abstractmethod
    def find_by_language(self, language: str) -> List[VoiceProfile]:
        """
        Encontra perfis por idioma
        
        Args:
            language: Código do idioma
            
        Returns:
            Lista de perfis compatíveis
        """
        pass


class IConfigRepository(ABC):
    """
    Port: Contrato para persistência de configurações
    """
    
    @abstractmethod
    def save_config(self, key: str, value: Any) -> bool:
        """
        Salva configuração
        
        Args:
            key: Chave da configuração
            value: Valor da configuração
            
        Returns:
            True se salvou com sucesso
        """
        pass
    
    @abstractmethod
    def get_config(self, key: str, default: Any = None) -> Any:
        """
        Obtém configuração
        
        Args:
            key: Chave da configuração
            default: Valor padrão
            
        Returns:
            Valor da configuração
        """
        pass
    
    @abstractmethod
    def delete_config(self, key: str) -> bool:
        """
        Remove configuração
        
        Args:
            key: Chave da configuração
            
        Returns:
            True se removeu com sucesso
        """
        pass
    
    @abstractmethod
    def list_configs(self) -> Dict[str, Any]:
        """
        Lista todas as configurações
        
        Returns:
            Dicionário com configurações
        """
        pass 