"""
⏱️ PERFORMANCE MONITOR PORT - Interface para Monitoramento de Performance
Define o contrato para monitoramento de performance de operações críticas
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class IPerformanceMonitor(ABC):
    """
    Port: Contrato para monitoramento de performance
    Permite que a camada de aplicação registre e acompanhe métricas de performance
    """
    
    @abstractmethod
    def start_operation(self, operation_id: str, operation_name: str, context: Optional[Dict[str, Any]] = None) -> None:
        """
        Inicia o monitoramento de uma operação
        
        Args:
            operation_id: Identificador único da operação
            operation_name: Nome da operação
            context: Contexto adicional
        """
        pass
    
    @abstractmethod
    def end_operation(self, operation_id: str, success: bool = True, error_details: Optional[str] = None) -> float:
        """
        Finaliza o monitoramento de uma operação
        
        Args:
            operation_id: Identificador único da operação
            success: Se a operação foi bem-sucedida
            error_details: Detalhes do erro (se houver)
            
        Returns:
            Tempo decorrido da operação em segundos
        """
        pass
    
    @abstractmethod
    def record_metric(self, metric_name: str, value: float, unit: str = "count", context: Optional[Dict[str, Any]] = None) -> None:
        """
        Registra uma métrica customizada
        
        Args:
            metric_name: Nome da métrica
            value: Valor da métrica
            unit: Unidade da métrica (count, seconds, bytes, etc.)
            context: Contexto adicional
        """
        pass
    
    @abstractmethod
    def get_operation_stats(self, operation_id: str) -> Optional[Dict[str, Any]]:
        """
        Obtém estatísticas de uma operação específica
        
        Args:
            operation_id: Identificador da operação
            
        Returns:
            Dicionário com estatísticas ou None se não encontrada
        """
        pass
    
    @abstractmethod
    def get_summary_stats(self) -> Dict[str, Any]:
        """
        Obtém estatísticas resumidas de todas as operações monitoradas
        
        Returns:
            Dicionário com estatísticas resumidas
        """
        pass
    
    @abstractmethod
    def is_enabled(self) -> bool:
        """
        Verifica se o monitoramento está habilitado
        
        Returns:
            True se habilitado
        """
        pass 