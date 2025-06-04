"""
📝 TEXT PROCESSOR - Processamento de Texto
Limpa, normaliza e segmenta texto para síntese TTS
"""

import logging
import re
from typing import List, Dict

from ..domain.interfaces import ITextProcessor
from ..domain.exceptions import TextProcessingError

logger = logging.getLogger(__name__)


class TextProcessor:
    """Implementação do processador de texto migrado do original"""
    
    def __init__(self):
        self.max_chunk_length = 200
        
    def clean_text(self, text: str) -> str:
        """
        Limpa e normaliza texto para TTS
        Migrado da função _clean_text_for_tts() original
        """
        try:
            cleaned_text = text.strip()
            
            # Remover pontos finais que fazem o CoquiTTS ler "ponto"
            cleaned_text = re.sub(r'\.{2,}', ' ', cleaned_text)
            cleaned_text = re.sub(r'\.$', '', cleaned_text)
            
            # Substituir múltiplos pontos por pausa natural
            cleaned_text = re.sub(r'\.{2,}', ',', cleaned_text)
            
            # Normalizar espaços
            cleaned_text = re.sub(r'\s+', ' ', cleaned_text)
            
            # Remover caracteres problemáticos
            cleaned_text = re.sub(r'[^\w\s\.,\!\?\-]', '', cleaned_text)
            
            return cleaned_text.strip()
            
        except Exception as e:
            raise TextProcessingError(f"Erro limpando texto: {e}", text_snippet=text[:100]) from e
    
    def segment_text(self, text: str, max_length: int = 200) -> List[str]:
        """
        Segmenta texto em chunks apropriados
        Migrado da função _segment_text() original
        """
        try:
            if len(text) <= max_length:
                return [text] if text.strip() else []
            
            chunks = []
            current_chunk = ""
            
            # Dividir por sentenças primeiro
            sentences = re.split(r'[.!?]+', text)
            
            for sentence in sentences:
                sentence = sentence.strip()
                if not sentence:
                    continue
                
                # Se a sentença completa cabe no chunk atual
                if len(current_chunk + " " + sentence) <= max_length:
                    if current_chunk:
                        current_chunk += " " + sentence
                    else:
                        current_chunk = sentence
                else:
                    # Adicionar chunk atual se não vazio
                    if current_chunk:
                        chunks.append(current_chunk.strip())
                    
                    # Se a sentença é muito longa, dividir por vírgulas
                    if len(sentence) > max_length:
                        sub_chunks = self._split_by_commas(sentence, max_length)
                        chunks.extend(sub_chunks[:-1])  # Adicionar todos exceto o último
                        current_chunk = sub_chunks[-1] if sub_chunks else ""
                    else:
                        current_chunk = sentence
            
            # Adicionar último chunk
            if current_chunk:
                chunks.append(current_chunk.strip())
            
            # Filtrar chunks vazios
            chunks = [chunk for chunk in chunks if chunk.strip()]
            
            return chunks
            
        except Exception as e:
            raise TextProcessingError(f"Erro segmentando texto: {e}", text_snippet=text[:100]) from e
    
    def _split_by_commas(self, text: str, max_length: int) -> List[str]:
        """Divide texto longo por vírgulas"""
        parts = text.split(',')
        chunks = []
        current_chunk = ""
        
        for part in parts:
            part = part.strip()
            if len(current_chunk + ", " + part) <= max_length:
                if current_chunk:
                    current_chunk += ", " + part
                else:
                    current_chunk = part
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                
                # Se a parte é muito longa mesmo sozinha, dividir arbitrariamente
                if len(part) > max_length:
                    while len(part) > max_length:
                        chunks.append(part[:max_length])
                        part = part[max_length:]
                    current_chunk = part if part.strip() else ""
                else:
                    current_chunk = part
        
        if current_chunk:
            chunks.append(current_chunk)
        
        return chunks
    
    def extract_pronunciation_hints(self, text: str) -> Dict[str, str]:
        """Extrai dicas de pronúncia (implementação básica)"""
        # Implementação futura para palavras específicas
        return {}
    
    def estimate_speech_duration(self, text: str, speed: float = 1.0) -> float:
        """Estima duração da fala"""
        # Média: ~150 palavras por minuto em português
        words = len(text.split())
        base_duration = (words / 150) * 60  # segundos
        return base_duration / speed 