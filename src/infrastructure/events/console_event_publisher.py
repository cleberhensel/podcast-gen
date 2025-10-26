"""
📢 CONSOLE EVENT PUBLISHER - Publicador de Eventos para Console
Implementa IEventPublisher com saída para console e logs estruturados
"""

import logging
import time
import json
import threading
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, asdict
from collections import defaultdict, deque
from enum import Enum

from src.domain.interfaces.event_publisher_port import IEventPublisher

logger = logging.getLogger(__name__)


class EventSeverity(Enum):
    """Níveis de severidade de eventos"""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class Event:
    """Evento do sistema"""
    event_type: str
    severity: EventSeverity
    message: str
    timestamp: float
    source: str
    context: Dict[str, Any]
    session_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Converte evento para dicionário"""
        return {
            'event_type': self.event_type,
            'severity': self.severity.value,
            'message': self.message,
            'timestamp': self.timestamp,
            'source': self.source,
            'context': self.context,
            'session_id': self.session_id
        }


class ConsoleEventPublisher(IEventPublisher):
    """
    Publicador de Eventos para Console
    
    Funcionalidades:
    - Publicação de eventos estruturados
    - Filtragem por severidade e tipo
    - Formatação colorida para console
    - Histórico de eventos
    - Estatísticas de eventos
    - Subscriptions para tipos específicos
    - Rate limiting para evitar spam
    - Thread-safe
    """
    
    # Cores ANSI para output colorido
    COLORS = {
        EventSeverity.DEBUG: '\033[37m',      # Branco
        EventSeverity.INFO: '\033[32m',       # Verde
        EventSeverity.WARNING: '\033[33m',    # Amarelo
        EventSeverity.ERROR: '\033[31m',      # Vermelho
        EventSeverity.CRITICAL: '\033[35m'    # Magenta
    }
    RESET_COLOR = '\033[0m'
    
    # Ícones para diferentes tipos de evento
    ICONS = {
        EventSeverity.DEBUG: '🐛',
        EventSeverity.INFO: 'ℹ️',
        EventSeverity.WARNING: '⚠️',
        EventSeverity.ERROR: '❌',
        EventSeverity.CRITICAL: '🚨'
    }
    
    def __init__(
        self, 
        enabled: bool = True,
        min_severity: EventSeverity = EventSeverity.INFO,
        max_events_history: int = 1000,
        enable_colors: bool = True,
        enable_json_output: bool = False,
        rate_limit_per_minute: int = 1000
    ):
        self.name = "ConsoleEventPublisher"
        self.enabled = enabled
        self.min_severity = min_severity
        self.max_events_history = max_events_history
        self.enable_colors = enable_colors
        self.enable_json_output = enable_json_output
        self.rate_limit_per_minute = rate_limit_per_minute
        
        # Thread safety
        self.lock = threading.RLock()
        
        # Histórico de eventos
        self.events_history: deque = deque(maxlen=max_events_history)
        
        # Estatísticas
        self._stats = {
            'total_events': 0,
            'events_by_severity': defaultdict(int),
            'events_by_type': defaultdict(int),
            'events_by_source': defaultdict(int),
            'rate_limited_events': 0
        }
        
        # Rate limiting
        self._event_timestamps = deque(maxlen=rate_limit_per_minute)
        
        # Subscriptions (callbacks para tipos específicos)
        self._subscribers: Dict[str, List[Callable]] = defaultdict(list)
        
        # Filtros
        self._severity_order = {
            EventSeverity.DEBUG: 0,
            EventSeverity.INFO: 1,
            EventSeverity.WARNING: 2,
            EventSeverity.ERROR: 3,
            EventSeverity.CRITICAL: 4
        }
        
        logger.info(f"📢 {self.name} inicializado (enabled: {enabled})")
    
    def publish_event(
        self, 
        event_type: str, 
        message: str, 
        severity: str = "info",
        source: str = "system",
        context: Optional[Dict[str, Any]] = None,
        session_id: Optional[str] = None
    ) -> bool:
        """
        Publica evento no sistema
        
        Args:
            event_type: Tipo do evento
            message: Mensagem do evento
            severity: Severidade (debug, info, warning, error, critical)
            source: Fonte do evento
            context: Contexto adicional
            session_id: ID da sessão
            
        Returns:
            True se evento foi publicado
        """
        if not self.enabled:
            return False
            
        try:
            # Converter severidade
            try:
                event_severity = EventSeverity(severity.lower())
            except ValueError:
                event_severity = EventSeverity.INFO
                logger.warning(f"Severidade inválida '{severity}', usando INFO")
            
            # Verificar filtro de severidade mínima
            if self._severity_order[event_severity] < self._severity_order[self.min_severity]:
                return False
            
            # Rate limiting
            if not self._check_rate_limit():
                self._stats['rate_limited_events'] += 1
                return False
            
            # Criar evento
            event = Event(
                event_type=event_type,
                severity=event_severity,
                message=message,
                timestamp=time.time(),
                source=source,
                context=context or {},
                session_id=session_id
            )
            
            # Processar evento
            with self.lock:
                self._process_event(event)
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro publicando evento: {e}")
            return False
    
    def publish_synthesis_event(
        self, 
        event_type: str, 
        message: str, 
        synthesis_id: str,
        character_id: Optional[str] = None,
        duration: Optional[float] = None,
        success: bool = True
    ) -> bool:
        """
        Publica evento específico de síntese
        
        Args:
            event_type: Tipo do evento de síntese
            message: Mensagem
            synthesis_id: ID da síntese
            character_id: ID do personagem
            duration: Duração da síntese
            success: Se síntese foi bem-sucedida
            
        Returns:
            True se evento foi publicado
        """
        context = {
            'synthesis_id': synthesis_id,
            'character_id': character_id,
            'duration': duration,
            'success': success
        }
        
        severity = "info" if success else "error"
        
        return self.publish_event(
            event_type=f"synthesis.{event_type}",
            message=message,
            severity=severity,
            source="synthesis_service",
            context=context
        )
    
    def publish_podcast_event(
        self, 
        event_type: str, 
        message: str,
        podcast_id: str,
        progress: Optional[float] = None,
        total_dialogues: Optional[int] = None,
        processed_dialogues: Optional[int] = None
    ) -> bool:
        """
        Publica evento específico de podcast
        
        Args:
            event_type: Tipo do evento de podcast
            message: Mensagem
            podcast_id: ID do podcast
            progress: Progresso em percentual
            total_dialogues: Total de diálogos
            processed_dialogues: Diálogos processados
            
        Returns:
            True se evento foi publicado
        """
        context = {
            'podcast_id': podcast_id,
            'progress': progress,
            'total_dialogues': total_dialogues,
            'processed_dialogues': processed_dialogues
        }
        
        return self.publish_event(
            event_type=f"podcast.{event_type}",
            message=message,
            severity="info",
            source="podcast_service",
            context=context
        )
    
    def subscribe(self, event_type: str, callback: Callable[[Event], None]) -> bool:
        """
        Subscreve a eventos de tipo específico
        
        Args:
            event_type: Tipo de evento para subscrever
            callback: Função callback que receberá o evento
            
        Returns:
            True se subscrito com sucesso
        """
        try:
            with self.lock:
                self._subscribers[event_type].append(callback)
            
            logger.debug(f"📢 Callback subscrito para eventos '{event_type}'")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro subscrevendo a eventos: {e}")
            return False
    
    def unsubscribe(self, event_type: str, callback: Callable[[Event], None]) -> bool:
        """
        Remove subscrição de eventos
        
        Args:
            event_type: Tipo de evento
            callback: Callback a remover
            
        Returns:
            True se removido com sucesso
        """
        try:
            with self.lock:
                if event_type in self._subscribers:
                    self._subscribers[event_type].remove(callback)
            
            logger.debug(f"📢 Callback removido de eventos '{event_type}'")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro removendo subscrição: {e}")
            return False
    
    def get_events_history(
        self, 
        event_type: Optional[str] = None,
        severity: Optional[str] = None,
        source: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Obtém histórico de eventos com filtros
        
        Args:
            event_type: Filtrar por tipo de evento
            severity: Filtrar por severidade
            source: Filtrar por fonte
            limit: Limite de eventos
            
        Returns:
            Lista de eventos filtrados
        """
        with self.lock:
            filtered_events = list(self.events_history)
            
            # Aplicar filtros
            if event_type:
                filtered_events = [e for e in filtered_events if e.event_type == event_type]
            
            if severity:
                try:
                    severity_enum = EventSeverity(severity.lower())
                    filtered_events = [e for e in filtered_events if e.severity == severity_enum]
                except ValueError:
                    pass
            
            if source:
                filtered_events = [e for e in filtered_events if e.source == source]
            
            # Ordenar por timestamp (mais recentes primeiro)
            filtered_events.sort(key=lambda x: x.timestamp, reverse=True)
            
            # Aplicar limite
            filtered_events = filtered_events[:limit]
            
            # Converter para dicionários
            return [event.to_dict() for event in filtered_events]
    
    def get_statistics(self) -> Dict[str, Any]:
        """Retorna estatísticas de eventos"""
        with self.lock:
            uptime = time.time() - getattr(self, '_start_time', time.time())
            
            return {
                'name': self.name,
                'enabled': self.enabled,
                'configuration': {
                    'min_severity': self.min_severity.value,
                    'max_events_history': self.max_events_history,
                    'enable_colors': self.enable_colors,
                    'enable_json_output': self.enable_json_output,
                    'rate_limit_per_minute': self.rate_limit_per_minute
                },
                'statistics': {
                    **dict(self._stats),
                    'events_in_history': len(self.events_history),
                    'active_subscribers': sum(len(callbacks) for callbacks in self._subscribers.values()),
                    'subscriber_types': list(self._subscribers.keys()),
                    'events_per_minute': self._stats['total_events'] / (uptime / 60) if uptime > 0 else 0.0
                },
                'top_event_types': self._get_top_items(self._stats['events_by_type'], 10),
                'top_sources': self._get_top_items(self._stats['events_by_source'], 10),
                'events_by_severity': dict(self._stats['events_by_severity'])
            }
    
    def clear_history(self) -> int:
        """
        Limpa histórico de eventos
        
        Returns:
            Número de eventos removidos
        """
        with self.lock:
            count = len(self.events_history)
            self.events_history.clear()
            
            logger.info(f"📢 Histórico de eventos limpo: {count} eventos removidos")
            return count
    
    def _process_event(self, event: Event) -> None:
        """Processa evento (thread-safe)"""
        # Adicionar ao histórico
        self.events_history.append(event)
        
        # Atualizar estatísticas
        self._stats['total_events'] += 1
        self._stats['events_by_severity'][event.severity.value] += 1
        self._stats['events_by_type'][event.event_type] += 1
        self._stats['events_by_source'][event.source] += 1
        
        # Output para console
        self._output_to_console(event)
        
        # Chamar subscribers
        self._notify_subscribers(event)
    
    def _output_to_console(self, event: Event) -> None:
        """Faz output do evento para console"""
        try:
            if self.enable_json_output:
                # Output JSON estruturado
                json_output = json.dumps(event.to_dict(), ensure_ascii=False, indent=None)
                print(json_output)
            else:
                # Output formatado com cores
                self._output_formatted(event)
                
        except Exception as e:
            # Fallback para output simples
            print(f"[ERROR] Falha formatando evento: {e}")
            print(f"[{event.severity.value.upper()}] {event.message}")
    
    def _output_formatted(self, event: Event) -> None:
        """Output formatado com cores e ícones"""
        # Formatação de timestamp
        from datetime import datetime
        timestamp_str = datetime.fromtimestamp(event.timestamp).strftime("%H:%M:%S")
        
        # Cor e ícone baseados na severidade
        if self.enable_colors:
            color = self.COLORS.get(event.severity, '')
            reset = self.RESET_COLOR
        else:
            color = reset = ''
        
        icon = self.ICONS.get(event.severity, '')
        
        # Construir mensagem
        severity_str = event.severity.value.upper()
        
        # Linha principal
        main_line = f"{color}{icon} [{timestamp_str}] {severity_str}: {event.message}{reset}"
        
        # Informações adicionais
        extra_info = []
        if event.source != "system":
            extra_info.append(f"source={event.source}")
        if event.session_id:
            extra_info.append(f"session={event.session_id}")
        if event.context and any(event.context.values()):
            context_str = ", ".join(f"{k}={v}" for k, v in event.context.items() if v is not None)
            if context_str:
                extra_info.append(f"context=[{context_str}]")
        
        if extra_info:
            extra_line = f"{color}    └─ {' | '.join(extra_info)}{reset}"
            print(main_line)
            print(extra_line)
        else:
            print(main_line)
    
    def _notify_subscribers(self, event: Event) -> None:
        """Notifica subscribers do evento"""
        try:
            # Subscribers para tipo específico
            if event.event_type in self._subscribers:
                for callback in self._subscribers[event.event_type]:
                    try:
                        callback(event)
                    except Exception as e:
                        logger.error(f"❌ Erro em callback subscriber: {e}")
            
            # Subscribers para todos os eventos (wildcard)
            if "*" in self._subscribers:
                for callback in self._subscribers["*"]:
                    try:
                        callback(event)
                    except Exception as e:
                        logger.error(f"❌ Erro em callback wildcard: {e}")
                        
        except Exception as e:
            logger.error(f"❌ Erro notificando subscribers: {e}")
    
    def _check_rate_limit(self) -> bool:
        """Verifica se está dentro do rate limit"""
        current_time = time.time()
        
        # Remover timestamps antigos (mais de 1 minuto)
        cutoff_time = current_time - 60.0
        while self._event_timestamps and self._event_timestamps[0] < cutoff_time:
            self._event_timestamps.popleft()
        
        # Verificar se excedeu limite
        if len(self._event_timestamps) >= self.rate_limit_per_minute:
            return False
        
        # Adicionar timestamp atual
        self._event_timestamps.append(current_time)
        return True
    
    def _get_top_items(self, counter_dict: Dict[str, int], limit: int) -> List[Dict[str, Any]]:
        """Obtém top items de um contador"""
        sorted_items = sorted(counter_dict.items(), key=lambda x: x[1], reverse=True)
        return [{'name': name, 'count': count} for name, count in sorted_items[:limit]]
    
    def is_enabled(self) -> bool:
        """Verifica se publisher está habilitado"""
        return self.enabled
    
    def set_enabled(self, enabled: bool) -> None:
        """Habilita/desabilita publisher"""
        self.enabled = enabled
        logger.info(f"📢 {self.name} {'habilitado' if enabled else 'desabilitado'}")
    
    def is_available(self) -> bool:
        """Verifica se publisher está disponível"""
        return True  # Sempre disponível (console output) 