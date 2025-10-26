"""
⚙️ CONFIG - Configuração e Dependency Injection
Sistema de configuração e injeção de dependências para Clean Architecture
"""

from .di_container import DIContainer
from .factory import AdapterFactory, ServiceFactory
from .settings import ApplicationSettings

__all__ = [
    'DIContainer',
    'AdapterFactory',
    'ServiceFactory', 
    'ApplicationSettings'
] 