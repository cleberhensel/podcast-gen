"""
📊 LOGGING PERFORMANCE MONITOR - Monitor de Performance com Logging
Implementa IPerformanceMonitor com coleta de métricas e logs detalhados
"""

import logging
import time
import threading
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from collections import defaultdict, deque
import statistics

from src.domain.interfaces.performance_monitor_port import IPerformanceMonitor

logger = logging.getLogger(__name__)


@dataclass
class PerformanceMetric:
    """Métrica de performance"""
    name: str
    value: float
    timestamp: float
    unit: str = ""
    context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class OperationStats:
    """Estatísticas de uma operação"""
    operation_name: str
    total_calls: int = 0
    total_time: float = 0.0
    min_time: float = float('inf')
    max_time: float = 0.0
    recent_times: deque = field(default_factory=lambda: deque(maxlen=100))
    errors: int = 0
    
    def add_measurement(self, duration: float, error: bool = False):
        """Adiciona nova medição"""
        self.total_calls += 1
        if error:
            self.errors += 1
            return
            
        self.total_time += duration
        self.min_time = min(self.min_time, duration)
        self.max_time = max(self.max_time, duration)
        self.recent_times.append(duration)
    
    def get_average_time(self) -> float:
        """Retorna tempo médio"""
        if self.total_calls == 0:
            return 0.0
        return self.total_time / (self.total_calls - self.errors)
    
    def get_recent_average(self) -> float:
        """Retorna média dos tempos recentes"""
        if not self.recent_times:
            return 0.0
        return statistics.mean(self.recent_times)
    
    def get_success_rate(self) -> float:
        """Retorna taxa de sucesso em percentual"""
        if self.total_calls == 0:
            return 0.0
        return ((self.total_calls - self.errors) / self.total_calls) * 100


class PerformanceTimer:
    """Context manager para medir tempo de operações"""
    
    def __init__(self, monitor: 'LoggingPerformanceMonitor', operation_name: str, context: Dict[str, Any] = None):
        self.monitor = monitor
        self.operation_name = operation_name
        self.context = context or {}
        self.start_time = None
        self.end_time = None
        
    def __enter__(self):
        self.start_time = time.time()
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.end_time = time.time()
        duration = self.end_time - self.start_time
        error = exc_type is not None
        
        self.monitor.record_operation_time(
            operation_name=self.operation_name,
            duration=duration,
            context=self.context,
            error=error
        )


class LoggingPerformanceMonitor(IPerformanceMonitor):
    """
    Monitor de Performance com Logging
    
    Funcionalidades:
    - Medição de tempo de operações
    - Coleta de métricas customizadas
    - Estatísticas agregadas
    - Context managers para timing
    - Alertas automáticos para performance
    - Relatórios detalhados
    - Thread-safe
    """
    
    def __init__(self, enabled: bool = True, alert_thresholds: Dict[str, float] = None):
        self.name = "LoggingPerformanceMonitor"
        self.enabled = enabled
        self.alert_thresholds = alert_thresholds or {}
        
        # Estruturas de dados thread-safe
        self.lock = threading.RLock()
        self.operation_stats: Dict[str, OperationStats] = {}
        self.metrics_history: List[PerformanceMetric] = []
        self.custom_metrics: Dict[str, List[float]] = defaultdict(list)
        
        # Configurações
        self.max_history_size = 10000
        self.max_metric_values = 1000
        
        # Estatísticas globais
        self.monitor_start_time = time.time()
        self.total_operations = 0
        self.total_errors = 0
        
        logger.info(f"📊 {self.name} inicializado (enabled: {enabled})")
    
    def start_operation(self, operation_name: str, context: Dict[str, Any] = None) -> Any:
        """
        Inicia medição de uma operação
        
        Args:
            operation_name: Nome da operação
            context: Contexto adicional
            
        Returns:
            Token para finalizar medição
        """
        if not self.enabled:
            return None
            
        return PerformanceTimer(self, operation_name, context)
    
    def end_operation(self, operation_token: Any, success: bool = True, result_metadata: Dict[str, Any] = None) -> None:
        """
        Finaliza medição de operação
        
        Args:
            operation_token: Token retornado por start_operation
            success: Se operação foi bem-sucedida
            result_metadata: Metadados do resultado
        """
        # Para este monitor, o timing é automático via context manager
        # Este método mantém compatibilidade com a interface
        pass
    
    def record_metric(self, metric_name: str, value: float, unit: str = "", context: Dict[str, Any] = None) -> None:
        """
        Registra métrica customizada
        
        Args:
            metric_name: Nome da métrica
            value: Valor da métrica
            unit: Unidade de medida
            context: Contexto adicional
        """
        if not self.enabled:
            return
            
        with self.lock:
            # Criar métrica
            metric = PerformanceMetric(
                name=metric_name,
                value=value,
                timestamp=time.time(),
                unit=unit,
                context=context or {}
            )
            
            # Adicionar ao histórico
            self.metrics_history.append(metric)
            
            # Manter tamanho do histórico
            if len(self.metrics_history) > self.max_history_size:
                self.metrics_history = self.metrics_history[-self.max_history_size:]
            
            # Adicionar à lista de valores da métrica
            self.custom_metrics[metric_name].append(value)
            if len(self.custom_metrics[metric_name]) > self.max_metric_values:
                self.custom_metrics[metric_name] = self.custom_metrics[metric_name][-self.max_metric_values:]
            
            # Verificar alertas
            self._check_alert_thresholds(metric_name, value)
            
            logger.debug(f"📊 Métrica registrada: {metric_name} = {value} {unit}")
    
    def record_operation_time(
        self, 
        operation_name: str, 
        duration: float, 
        context: Dict[str, Any] = None,
        error: bool = False
    ) -> None:
        """
        Registra tempo de execução de operação
        
        Args:
            operation_name: Nome da operação
            duration: Duração em segundos
            context: Contexto adicional
            error: Se houve erro na operação
        """
        if not self.enabled:
            return
            
        with self.lock:
            # Obter ou criar estatísticas da operação
            if operation_name not in self.operation_stats:
                self.operation_stats[operation_name] = OperationStats(operation_name)
            
            stats = self.operation_stats[operation_name]
            stats.add_measurement(duration, error)
            
            # Atualizar contadores globais
            self.total_operations += 1
            if error:
                self.total_errors += 1
            
            # Log baseado na duração e sucesso
            if error:
                logger.warning(f"⚠️ Operação falhou: {operation_name} ({duration:.3f}s)")
            elif duration > self.alert_thresholds.get(f"{operation_name}_time", 10.0):
                logger.warning(f"🐌 Operação lenta: {operation_name} ({duration:.3f}s)")
            else:
                logger.debug(f"✅ Operação: {operation_name} ({duration:.3f}s)")
            
            # Verificar alertas de tempo
            self._check_operation_alerts(operation_name, stats)
    
    def get_operation_stats(self, operation_name: str = None) -> Dict[str, Any]:
        """
        Obtém estatísticas de operações
        
        Args:
            operation_name: Nome específico da operação (ou todas se None)
            
        Returns:
            Estatísticas das operações
        """
        with self.lock:
            if operation_name:
                if operation_name not in self.operation_stats:
                    return {}
                    
                stats = self.operation_stats[operation_name]
                return {
                    'operation_name': stats.operation_name,
                    'total_calls': stats.total_calls,
                    'total_time': stats.total_time,
                    'average_time': stats.get_average_time(),
                    'recent_average': stats.get_recent_average(),
                    'min_time': stats.min_time if stats.min_time != float('inf') else 0.0,
                    'max_time': stats.max_time,
                    'success_rate': stats.get_success_rate(),
                    'errors': stats.errors
                }
            else:
                # Retornar todas as operações
                return {
                    name: {
                        'operation_name': stats.operation_name,
                        'total_calls': stats.total_calls,
                        'total_time': stats.total_time,
                        'average_time': stats.get_average_time(),
                        'recent_average': stats.get_recent_average(),
                        'min_time': stats.min_time if stats.min_time != float('inf') else 0.0,
                        'max_time': stats.max_time,
                        'success_rate': stats.get_success_rate(),
                        'errors': stats.errors
                    }
                    for name, stats in self.operation_stats.items()
                }
    
    def get_metrics_summary(self, metric_name: str = None) -> Dict[str, Any]:
        """
        Obtém sumário de métricas
        
        Args:
            metric_name: Nome específico da métrica (ou todas se None)
            
        Returns:
            Sumário das métricas
        """
        with self.lock:
            if metric_name:
                if metric_name not in self.custom_metrics:
                    return {}
                    
                values = self.custom_metrics[metric_name]
                if not values:
                    return {}
                    
                return {
                    'metric_name': metric_name,
                    'count': len(values),
                    'average': statistics.mean(values),
                    'median': statistics.median(values),
                    'min': min(values),
                    'max': max(values),
                    'stddev': statistics.stdev(values) if len(values) > 1 else 0.0,
                    'latest_value': values[-1],
                    'latest_values': values[-10:]  # Últimos 10 valores
                }
            else:
                # Retornar todas as métricas
                summary = {}
                for name, values in self.custom_metrics.items():
                    if values:
                        summary[name] = {
                            'count': len(values),
                            'average': statistics.mean(values),
                            'median': statistics.median(values),
                            'min': min(values),
                            'max': max(values),
                            'stddev': statistics.stdev(values) if len(values) > 1 else 0.0,
                            'latest_value': values[-1]
                        }
                return summary
    
    def get_performance_report(self) -> Dict[str, Any]:
        """
        Gera relatório completo de performance
        
        Returns:
            Relatório detalhado
        """
        with self.lock:
            uptime = time.time() - self.monitor_start_time
            
            # Top operações por tempo total
            top_operations_by_time = sorted(
                self.operation_stats.values(),
                key=lambda x: x.total_time,
                reverse=True
            )[:10]
            
            # Top operações por número de chamadas
            top_operations_by_calls = sorted(
                self.operation_stats.values(),
                key=lambda x: x.total_calls,
                reverse=True
            )[:10]
            
            # Operações mais lentas (por tempo médio)
            slowest_operations = sorted(
                [stats for stats in self.operation_stats.values() if stats.total_calls > 0],
                key=lambda x: x.get_average_time(),
                reverse=True
            )[:10]
            
            # Taxa de erro global
            global_error_rate = (self.total_errors / self.total_operations * 100) if self.total_operations > 0 else 0.0
            
            return {
                'monitor_info': {
                    'name': self.name,
                    'enabled': self.enabled,
                    'uptime_seconds': uptime,
                    'uptime_hours': uptime / 3600
                },
                'global_stats': {
                    'total_operations': self.total_operations,
                    'total_errors': self.total_errors,
                    'error_rate_percent': global_error_rate,
                    'operations_per_second': self.total_operations / uptime if uptime > 0 else 0.0
                },
                'top_operations_by_time': [
                    {
                        'name': stats.operation_name,
                        'total_time': stats.total_time,
                        'average_time': stats.get_average_time(),
                        'calls': stats.total_calls
                    }
                    for stats in top_operations_by_time
                ],
                'top_operations_by_calls': [
                    {
                        'name': stats.operation_name,
                        'calls': stats.total_calls,
                        'total_time': stats.total_time,
                        'average_time': stats.get_average_time()
                    }
                    for stats in top_operations_by_calls
                ],
                'slowest_operations': [
                    {
                        'name': stats.operation_name,
                        'average_time': stats.get_average_time(),
                        'max_time': stats.max_time,
                        'calls': stats.total_calls
                    }
                    for stats in slowest_operations
                ],
                'metrics_summary': self.get_metrics_summary(),
                'recent_metrics': [
                    {
                        'name': metric.name,
                        'value': metric.value,
                        'timestamp': metric.timestamp,
                        'unit': metric.unit
                    }
                    for metric in self.metrics_history[-20:]  # Últimas 20 métricas
                ]
            }
    
    def reset_statistics(self) -> None:
        """Reseta todas as estatísticas"""
        with self.lock:
            self.operation_stats.clear()
            self.metrics_history.clear()
            self.custom_metrics.clear()
            self.monitor_start_time = time.time()
            self.total_operations = 0
            self.total_errors = 0
            
            logger.info(f"📊 Estatísticas do {self.name} resetadas")
    
    def is_enabled(self) -> bool:
        """Verifica se monitor está habilitado"""
        return self.enabled
    
    def set_enabled(self, enabled: bool) -> None:
        """Habilita/desabilita monitor"""
        self.enabled = enabled
        logger.info(f"📊 {self.name} {'habilitado' if enabled else 'desabilitado'}")
    
    def _check_alert_thresholds(self, metric_name: str, value: float) -> None:
        """Verifica se métrica excede limites de alerta"""
        threshold_key = f"{metric_name}_threshold"
        if threshold_key in self.alert_thresholds:
            threshold = self.alert_thresholds[threshold_key]
            if value > threshold:
                logger.warning(f"🚨 Alerta: {metric_name} = {value} (limite: {threshold})")
    
    def _check_operation_alerts(self, operation_name: str, stats: OperationStats) -> None:
        """Verifica alertas para operações"""
        # Taxa de erro alta
        error_rate = (1 - stats.get_success_rate() / 100) * 100
        if error_rate > 10.0 and stats.total_calls > 10:  # >10% erro com pelo menos 10 chamadas
            logger.warning(f"🚨 Alta taxa de erro em {operation_name}: {error_rate:.1f}%")
        
        # Degradação de performance
        if len(stats.recent_times) >= 10:
            recent_avg = stats.get_recent_average()
            overall_avg = stats.get_average_time()
            
            if recent_avg > overall_avg * 1.5:  # 50% mais lento que média geral
                logger.warning(f"🚨 Degradação de performance em {operation_name}: "
                             f"recente {recent_avg:.3f}s vs média {overall_avg:.3f}s")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Retorna estatísticas do monitor"""
        return {
            'name': self.name,
            'enabled': self.enabled,
            'uptime_seconds': time.time() - self.monitor_start_time,
            'total_operations_monitored': self.total_operations,
            'total_errors_recorded': self.total_errors,
            'unique_operations': len(self.operation_stats),
            'unique_metrics': len(self.custom_metrics),
            'metrics_history_size': len(self.metrics_history)
        }
    
    def is_available(self) -> bool:
        """Verifica se monitor está disponível"""
        return True  # Sempre disponível (logging simples) 