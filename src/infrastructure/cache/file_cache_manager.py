"""
💾 FILE CACHE MANAGER - Gerenciador de Cache em Arquivos
Implementa ICacheManager com cache persistente baseado em arquivos
"""

import logging
import json
import hashlib
import time
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
import threading
import pickle

from src.domain.interfaces.cache_port import ICacheManager
from src.domain.exceptions import CacheError

logger = logging.getLogger(__name__)


@dataclass
class CacheEntry:
    """Entrada do cache com metadados"""
    key: str
    value_path: str
    value_type: str
    created_at: float
    last_accessed: float
    access_count: int
    size_bytes: int
    ttl: Optional[float] = None
    tags: List[str] = None
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []
    
    def is_expired(self) -> bool:
        """Verifica se entrada expirou"""
        if self.ttl is None:
            return False
        return time.time() > (self.created_at + self.ttl)
    
    def touch(self) -> None:
        """Atualiza último acesso"""
        self.last_accessed = time.time()
        self.access_count += 1


class FileCacheManager(ICacheManager):
    """
    Gerenciador de Cache em Arquivos
    
    Funcionalidades:
    - Cache persistente em disco
    - TTL (Time to Live) configurável
    - Limitação de tamanho total
    - Estratégias de eviction (LRU, LFU)
    - Compressão opcional
    - Tags para organização
    - Estatísticas detalhadas
    - Thread-safe
    """
    
    def __init__(
        self, 
        cache_dir: str = "cache/tts",
        max_cache_size_mb: int = 1000,
        default_ttl: Optional[float] = 86400.0,  # 24 horas
        eviction_strategy: str = "lru",  # lru, lfu, fifo
        enable_compression: bool = True
    ):
        self.name = "FileCacheManager"
        
        # Configurações
        self.cache_dir = Path(cache_dir)
        self.max_cache_size_bytes = max_cache_size_mb * 1024 * 1024
        self.default_ttl = default_ttl
        self.eviction_strategy = eviction_strategy.lower()
        self.enable_compression = enable_compression
        
        # Estrutura interna
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.index_file = self.cache_dir / "cache_index.json"
        self.entries: Dict[str, CacheEntry] = {}
        self.lock = threading.RLock()
        
        # Estatísticas
        self._stats = {
            'hits': 0,
            'misses': 0,
            'evictions': 0,
            'total_size_bytes': 0,
            'entry_count': 0,
            'expired_entries_removed': 0,
            'compression_saves_bytes': 0
        }
        
        # Inicializar
        self._load_index()
        self._cleanup_expired()
        
        logger.info(f"💾 {self.name} inicializado")
        logger.info(f"   Diretório: {self.cache_dir}")
        logger.info(f"   Tamanho máximo: {max_cache_size_mb}MB")
        logger.info(f"   TTL padrão: {default_ttl}s")
        logger.info(f"   Entradas carregadas: {len(self.entries)}")
    
    def get(self, key: str) -> Optional[Any]:
        """
        Obtém valor do cache
        
        Args:
            key: Chave do cache
            
        Returns:
            Valor do cache ou None se não encontrado
        """
        with self.lock:
            try:
                # Verificar se existe
                if key not in self.entries:
                    self._stats['misses'] += 1
                    return None
                
                entry = self.entries[key]
                
                # Verificar se expirou
                if entry.is_expired():
                    self._remove_entry(key)
                    self._stats['misses'] += 1
                    self._stats['expired_entries_removed'] += 1
                    return None
                
                # Carregar valor do arquivo
                value_path = self.cache_dir / entry.value_path
                if not value_path.exists():
                    # Arquivo foi removido, limpar entrada
                    del self.entries[key]
                    self._stats['misses'] += 1
                    return None
                
                # Ler valor
                value = self._load_value(value_path, entry.value_type)
                
                # Atualizar estatísticas de acesso
                entry.touch()
                self._stats['hits'] += 1
                
                logger.debug(f"✅ Cache hit: {key}")
                return value
                
            except Exception as e:
                logger.error(f"❌ Erro obtendo cache {key}: {e}")
                self._stats['misses'] += 1
                return None
    
    def set(
        self, 
        key: str, 
        value: Any, 
        ttl: Optional[float] = None,
        tags: Optional[List[str]] = None
    ) -> bool:
        """
        Armazena valor no cache
        
        Args:
            key: Chave do cache
            value: Valor a armazenar
            ttl: Time to live em segundos
            tags: Tags para organização
            
        Returns:
            True se armazenado com sucesso
        """
        with self.lock:
            try:
                # Usar TTL padrão se não especificado
                if ttl is None:
                    ttl = self.default_ttl
                
                # Gerar nome do arquivo
                file_name = self._generate_filename(key)
                value_path = self.cache_dir / file_name
                
                # Salvar valor
                value_type = type(value).__name__
                saved_size = self._save_value(value, value_path, value_type)
                
                # Remover entrada existente se houver
                if key in self.entries:
                    self._remove_entry(key)
                
                # Criar nova entrada
                entry = CacheEntry(
                    key=key,
                    value_path=file_name,
                    value_type=value_type,
                    created_at=time.time(),
                    last_accessed=time.time(),
                    access_count=1,
                    size_bytes=saved_size,
                    ttl=ttl,
                    tags=tags or []
                )
                
                self.entries[key] = entry
                self._stats['entry_count'] = len(self.entries)
                self._stats['total_size_bytes'] += saved_size
                
                # Verificar se precisa fazer eviction
                self._enforce_size_limit()
                
                # Salvar índice
                self._save_index()
                
                logger.debug(f"✅ Cache set: {key} ({saved_size} bytes)")
                return True
                
            except Exception as e:
                logger.error(f"❌ Erro salvando cache {key}: {e}")
                return False
    
    def delete(self, key: str) -> bool:
        """
        Remove entrada do cache
        
        Args:
            key: Chave a remover
            
        Returns:
            True se removido com sucesso
        """
        with self.lock:
            try:
                if key in self.entries:
                    self._remove_entry(key)
                    self._save_index()
                    logger.debug(f"✅ Cache delete: {key}")
                    return True
                return False
                
            except Exception as e:
                logger.error(f"❌ Erro removendo cache {key}: {e}")
                return False
    
    def exists(self, key: str) -> bool:
        """
        Verifica se chave existe no cache
        
        Args:
            key: Chave a verificar
            
        Returns:
            True se existe e não expirou
        """
        with self.lock:
            if key not in self.entries:
                return False
            
            entry = self.entries[key]
            if entry.is_expired():
                self._remove_entry(key)
                return False
            
            return True
    
    def clear(self, pattern: Optional[str] = None, tags: Optional[List[str]] = None) -> int:
        """
        Limpa cache com filtros opcionais
        
        Args:
            pattern: Padrão de chave (regex)
            tags: Tags a remover
            
        Returns:
            Número de entradas removidas
        """
        with self.lock:
            try:
                import re
                
                keys_to_remove = []
                
                for key, entry in self.entries.items():
                    remove = False
                    
                    # Verificar padrão
                    if pattern and re.search(pattern, key):
                        remove = True
                    
                    # Verificar tags
                    if tags and any(tag in entry.tags for tag in tags):
                        remove = True
                    
                    # Se nem padrão nem tags especificados, remover tudo
                    if not pattern and not tags:
                        remove = True
                    
                    if remove:
                        keys_to_remove.append(key)
                
                # Remover entradas
                for key in keys_to_remove:
                    self._remove_entry(key)
                
                if keys_to_remove:
                    self._save_index()
                
                logger.info(f"🧹 Cache clear: {len(keys_to_remove)} entradas removidas")
                return len(keys_to_remove)
                
            except Exception as e:
                logger.error(f"❌ Erro limpando cache: {e}")
                return 0
    
    def get_statistics(self) -> Dict[str, Any]:
        """Retorna estatísticas do cache"""
        with self.lock:
            total_size_mb = self._stats['total_size_bytes'] / (1024 * 1024)
            hit_rate = 0.0
            
            total_requests = self._stats['hits'] + self._stats['misses']
            if total_requests > 0:
                hit_rate = self._stats['hits'] / total_requests * 100
            
            return {
                'name': self.name,
                'configuration': {
                    'cache_dir': str(self.cache_dir),
                    'max_size_mb': self.max_cache_size_bytes / (1024 * 1024),
                    'default_ttl': self.default_ttl,
                    'eviction_strategy': self.eviction_strategy,
                    'compression_enabled': self.enable_compression
                },
                'statistics': {
                    **self._stats,
                    'hit_rate_percent': hit_rate,
                    'total_size_mb': total_size_mb,
                    'entries': len(self.entries)
                },
                'top_accessed_entries': self._get_top_accessed_entries(5)
            }
    
    def _generate_filename(self, key: str) -> str:
        """Gera nome de arquivo baseado na chave"""
        # Usar hash SHA256 para gerar nome único e seguro
        hash_obj = hashlib.sha256(key.encode('utf-8'))
        return f"cache_{hash_obj.hexdigest()[:16]}.dat"
    
    def _save_value(self, value: Any, file_path: Path, value_type: str) -> int:
        """
        Salva valor em arquivo
        
        Returns:
            Tamanho em bytes do arquivo salvo
        """
        try:
            # Serializar valor
            if value_type in ['str', 'int', 'float', 'bool']:
                # Tipos simples como JSON
                data = json.dumps(value, ensure_ascii=False).encode('utf-8')
            else:
                # Objetos complexos com pickle
                data = pickle.dumps(value)
            
            # Comprimir se habilitado
            if self.enable_compression and len(data) > 1024:  # Comprimir apenas >1KB
                try:
                    import gzip
                    compressed_data = gzip.compress(data)
                    
                    # Só usar compressão se vale a pena (>10% economia)
                    if len(compressed_data) < len(data) * 0.9:
                        data = compressed_data
                        self._stats['compression_saves_bytes'] += len(data) - len(compressed_data)
                        file_path = file_path.with_suffix('.dat.gz')
                except ImportError:
                    pass  # gzip não disponível
            
            # Salvar arquivo
            with open(file_path, 'wb') as f:
                f.write(data)
            
            return len(data)
            
        except Exception as e:
            raise CacheError(
                operation="save_value",
                cache_key=str(file_path),
                error_type="serialization_error",
                message=f"Erro salvando valor: {e}"
            )
    
    def _load_value(self, file_path: Path, value_type: str) -> Any:
        """Carrega valor de arquivo"""
        try:
            # Ler arquivo
            with open(file_path, 'rb') as f:
                data = f.read()
            
            # Descomprimir se necessário
            if file_path.suffix == '.gz':
                try:
                    import gzip
                    data = gzip.decompress(data)
                except ImportError:
                    raise CacheError(
                        operation="load_value",
                        cache_key=str(file_path),
                        error_type="decompression_error",
                        message="gzip não disponível para descompressão"
                    )
            
            # Deserializar
            if value_type in ['str', 'int', 'float', 'bool']:
                # JSON para tipos simples
                return json.loads(data.decode('utf-8'))
            else:
                # Pickle para objetos complexos
                return pickle.loads(data)
                
        except Exception as e:
            raise CacheError(
                operation="load_value",
                cache_key=str(file_path),
                error_type="deserialization_error",
                message=f"Erro carregando valor: {e}"
            )
    
    def _remove_entry(self, key: str) -> None:
        """Remove entrada e arquivo associado"""
        if key not in self.entries:
            return
        
        entry = self.entries[key]
        
        # Remover arquivo
        file_path = self.cache_dir / entry.value_path
        if file_path.exists():
            file_path.unlink()
        
        # Versão comprimida também
        gz_path = file_path.with_suffix('.dat.gz')
        if gz_path.exists():
            gz_path.unlink()
        
        # Atualizar estatísticas
        self._stats['total_size_bytes'] -= entry.size_bytes
        
        # Remover do índice
        del self.entries[key]
        self._stats['entry_count'] = len(self.entries)
    
    def _enforce_size_limit(self) -> None:
        """Aplica limite de tamanho, removendo entradas antigas"""
        if self._stats['total_size_bytes'] <= self.max_cache_size_bytes:
            return
        
        # Ordenar entradas para eviction
        if self.eviction_strategy == "lru":
            # Least Recently Used
            sorted_entries = sorted(
                self.entries.items(),
                key=lambda x: x[1].last_accessed
            )
        elif self.eviction_strategy == "lfu":
            # Least Frequently Used
            sorted_entries = sorted(
                self.entries.items(),
                key=lambda x: x[1].access_count
            )
        else:  # fifo
            # First In, First Out
            sorted_entries = sorted(
                self.entries.items(),
                key=lambda x: x[1].created_at
            )
        
        # Remover entradas até ficar dentro do limite
        removed_count = 0
        for key, entry in sorted_entries:
            if self._stats['total_size_bytes'] <= self.max_cache_size_bytes:
                break
            
            self._remove_entry(key)
            removed_count += 1
            self._stats['evictions'] += 1
        
        if removed_count > 0:
            logger.info(f"🧹 Eviction: {removed_count} entradas removidas ({self.eviction_strategy})")
    
    def _cleanup_expired(self) -> None:
        """Remove entradas expiradas"""
        expired_keys = []
        
        for key, entry in self.entries.items():
            if entry.is_expired():
                expired_keys.append(key)
        
        for key in expired_keys:
            self._remove_entry(key)
            self._stats['expired_entries_removed'] += 1
        
        if expired_keys:
            logger.info(f"🧹 Cleanup: {len(expired_keys)} entradas expiradas removidas")
    
    def _load_index(self) -> None:
        """Carrega índice do cache"""
        try:
            if not self.index_file.exists():
                return
            
            with open(self.index_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Carregar entradas
            for entry_data in data.get('entries', []):
                entry = CacheEntry(**entry_data)
                self.entries[entry.key] = entry
            
            # Calcular estatísticas
            self._stats['total_size_bytes'] = sum(entry.size_bytes for entry in self.entries.values())
            self._stats['entry_count'] = len(self.entries)
            
        except Exception as e:
            logger.warning(f"Erro carregando índice do cache: {e}")
            self.entries.clear()
    
    def _save_index(self) -> None:
        """Salva índice do cache"""
        try:
            data = {
                'version': '1.0',
                'created_at': time.time(),
                'entries': [asdict(entry) for entry in self.entries.values()]
            }
            
            # Salvar atomicamente
            temp_file = self.index_file.with_suffix('.tmp')
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            temp_file.replace(self.index_file)
            
        except Exception as e:
            logger.error(f"Erro salvando índice do cache: {e}")
    
    def _get_top_accessed_entries(self, limit: int) -> List[Dict[str, Any]]:
        """Retorna entradas mais acessadas"""
        sorted_entries = sorted(
            self.entries.values(),
            key=lambda x: x.access_count,
            reverse=True
        )
        
        return [
            {
                'key': entry.key,
                'access_count': entry.access_count,
                'size_mb': entry.size_bytes / (1024 * 1024),
                'created_at': entry.created_at,
                'tags': entry.tags
            }
            for entry in sorted_entries[:limit]
        ]
    
    def is_available(self) -> bool:
        """Verifica se cache está disponível"""
        try:
            # Verificar se diretório está acessível
            test_file = self.cache_dir / ".test"
            test_file.touch()
            test_file.unlink()
            return True
        except Exception:
            return False 