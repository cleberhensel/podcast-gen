"""
🔄 LEGACY - Compatibilidade com Código Legado
Adaptadores para migração gradual para Clean Architecture
"""

from .compatibility_adapter import LegacyPodcastGeneratorAdapter
from .migration_bridge import MigrationBridge

__all__ = [
    'LegacyPodcastGeneratorAdapter',
    'MigrationBridge'
] 