"""
🔊 AUDIO PROCESSOR PORT - Interface para Processamento de Áudio
Define o contrato para processamento e manipulação de áudio
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from pathlib import Path
from ..models.audio import AudioConfig


class IAudioProcessor(ABC):
    """
    Port: Contrato para processamento de áudio
    Define operações para manipular dados de áudio
    """
    
    @abstractmethod
    def combine_audio_segments(self, audio_segments: List[bytes], audio_config: AudioConfig) -> bytes:
        """
        Combina múltiplos segmentos de áudio em um único arquivo
        
        Args:
            audio_segments: Lista de dados de áudio em bytes
            audio_config: Configuração de áudio
            
        Returns:
            Dados de áudio combinados
        """
        pass
    
    @abstractmethod
    def save_audio_file(self, audio_data: bytes, output_path: Path, audio_config: AudioConfig) -> bool:
        """
        Salva dados de áudio em arquivo
        
        Args:
            audio_data: Dados do áudio
            output_path: Caminho do arquivo de saída
            audio_config: Configuração de áudio
            
        Returns:
            True se salvou com sucesso
        """
        pass
    
    @abstractmethod
    def validate_audio_quality(self, audio_data: bytes) -> Dict[str, Any]:
        """
        Valida qualidade do áudio
        
        Args:
            audio_data: Dados do áudio
            
        Returns:
            Métricas de qualidade
        """
        pass
    
    @abstractmethod
    def normalize_audio(self, audio_data: bytes, target_lufs: float = -16.0) -> bytes:
        """
        Normaliza o áudio para um nível específico
        
        Args:
            audio_data: Dados do áudio
            target_lufs: Nível LUFS alvo
            
        Returns:
            Áudio normalizado
        """
        pass
    
    @abstractmethod
    def convert_format(self, audio_data: bytes, source_config: AudioConfig, target_config: AudioConfig) -> bytes:
        """
        Converte áudio entre formatos
        
        Args:
            audio_data: Dados do áudio
            source_config: Configuração do áudio fonte
            target_config: Configuração do áudio destino
            
        Returns:
            Áudio convertido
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