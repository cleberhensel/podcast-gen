"""
📝 BASIC TEXT PROCESSOR - Processador de Texto Básico
Implementa ITextProcessor com funcionalidades essenciais de preparação de texto para TTS
"""

import logging
import re
from typing import List, Dict, Any
from dataclasses import dataclass

from src.domain.interfaces.text_processor_port import ITextProcessor
from src.domain.exceptions import TextProcessingError

logger = logging.getLogger(__name__)


@dataclass
class TextChunk:
    """Chunk de texto processado"""
    text: str
    sequence: int
    metadata: Dict[str, Any]


class BasicTextProcessor(ITextProcessor):
    """
    Processador de Texto Básico
    
    Funcionalidades:
    - Normalização de texto
    - Limpeza de caracteres especiais
    - Divisão em chunks por pontuação
    - Ajuste de velocidade de leitura
    - Expansão de abreviações comuns
    - Validação de texto para TTS
    """
    
    # Abreviações comuns em português
    ABBREVIATIONS = {
        'Dr.': 'Doutor',
        'Dra.': 'Doutora',
        'Sr.': 'Senhor',
        'Sra.': 'Senhora',
        'Prof.': 'Professor',
        'Profa.': 'Professora',
        'etc.': 'etcetera',
        'ex.': 'exemplo',
        'p.ex.': 'por exemplo',
        'R$': 'reais',
        'km': 'quilômetros',
        'kg': 'quilogramas',
        'cm': 'centímetros',
        'mm': 'milímetros',
        'nº': 'número',
        'º': 'graus',
        '%': 'por cento'
    }
    
    # Padrões de limpeza
    CLEANUP_PATTERNS = [
        (r'\s+', ' '),                    # Múltiplos espaços
        (r'[^\w\s\.,;:!?\-\(\)]', ''),    # Caracteres especiais
        (r'\.{2,}', '.'),                 # Múltiplos pontos
        (r'\,{2,}', ','),                 # Múltiplas vírgulas
        (r'\s*([,;:!?])\s*', r'\1 '),     # Espaçamento após pontuação
        (r'\s*\.\s*', '. '),              # Espaçamento após ponto
    ]
    
    def __init__(self, max_chunk_length: int = 180, min_chunk_length: int = 20):
        self.name = "BasicTextProcessor"
        self.max_chunk_length = max_chunk_length
        self.min_chunk_length = min_chunk_length
        self._stats = {
            'texts_processed': 0,
            'chunks_created': 0,
            'abbreviations_expanded': 0,
            'cleanup_operations': 0
        }
        
        logger.info(f"📝 {self.name} inicializado (max_chunk: {max_chunk_length})")
    
    def process_text(self, text: str, options: Dict[str, Any] = None) -> List[str]:
        """
        Processa texto e retorna lista de chunks
        
        Args:
            text: Texto a processar
            options: Opções de processamento
            
        Returns:
            Lista de chunks de texto processados
        """
        if not text or not text.strip():
            raise TextProcessingError(
                operation="process_text",
                text_length=len(text) if text else 0,
                error_type="empty_text",
                message="Texto vazio ou apenas espaços"
            )
        
        try:
            self._stats['texts_processed'] += 1
            
            # 1. Normalização inicial
            processed_text = self._normalize_text(text)
            
            # 2. Expandir abreviações
            processed_text = self._expand_abbreviations(processed_text)
            
            # 3. Limpeza de caracteres
            processed_text = self._cleanup_text(processed_text)
            
            # 4. Validação
            self._validate_processed_text(processed_text)
            
            # 5. Divisão em chunks
            chunks = self._split_into_chunks(processed_text, options or {})
            
            self._stats['chunks_created'] += len(chunks)
            
            logger.debug(f"✅ Texto processado: {len(text)} chars → {len(chunks)} chunks")
            
            return chunks
            
        except Exception as e:
            logger.error(f"❌ Erro processando texto: {e}")
            raise TextProcessingError(
                operation="process_text",
                text_length=len(text),
                error_type="processing_failed",
                message=str(e)
            )
    
    def _normalize_text(self, text: str) -> str:
        """Normalização básica do texto"""
        # Remover quebras de linha múltiplas
        text = re.sub(r'\n+', ' ', text)
        
        # Normalizar espaços
        text = re.sub(r'\s+', ' ', text)
        
        # Trim
        text = text.strip()
        
        return text
    
    def _expand_abbreviations(self, text: str) -> str:
        """Expande abreviações comuns"""
        expanded_count = 0
        
        for abbrev, expansion in self.ABBREVIATIONS.items():
            if abbrev in text:
                text = text.replace(abbrev, expansion)
                expanded_count += 1
        
        self._stats['abbreviations_expanded'] += expanded_count
        
        return text
    
    def _cleanup_text(self, text: str) -> str:
        """Limpeza de caracteres e formatação"""
        cleanup_count = 0
        
        for pattern, replacement in self.CLEANUP_PATTERNS:
            if re.search(pattern, text):
                text = re.sub(pattern, replacement, text)
                cleanup_count += 1
        
        self._stats['cleanup_operations'] += cleanup_count
        
        return text.strip()
    
    def _validate_processed_text(self, text: str) -> None:
        """Valida texto processado"""
        if not text or len(text.strip()) < 3:
            raise TextProcessingError(
                operation="validation",
                text_length=len(text),
                error_type="text_too_short",
                message="Texto processado muito curto"
            )
        
        # Verificar se tem pelo menos algumas palavras
        words = text.split()
        if len(words) < 2:
            raise TextProcessingError(
                operation="validation",
                text_length=len(text),
                error_type="insufficient_words",
                message="Texto deve ter pelo menos 2 palavras"
            )
    
    def _split_into_chunks(self, text: str, options: Dict[str, Any]) -> List[str]:
        """
        Divide texto em chunks respeitando pontuação e tamanho máximo
        """
        force_split = options.get('force_split', False)
        respect_punctuation = options.get('respect_punctuation', True)
        
        if len(text) <= self.max_chunk_length:
            return [text]
        
        chunks = []
        
        if respect_punctuation:
            # Dividir por sentenças
            sentences = self._split_by_sentences(text)
            current_chunk = ""
            
            for sentence in sentences:
                # Se sentença sozinha excede limite, forçar divisão
                if len(sentence) > self.max_chunk_length:
                    if current_chunk:
                        chunks.append(current_chunk.strip())
                        current_chunk = ""
                    
                    # Dividir sentença longa
                    forced_chunks = self._force_split_text(sentence)
                    chunks.extend(forced_chunks)
                
                # Se adicionar sentença não excede limite
                elif len(current_chunk + " " + sentence) <= self.max_chunk_length:
                    current_chunk += (" " if current_chunk else "") + sentence
                
                # Sentença faria chunk exceder limite
                else:
                    if current_chunk:
                        chunks.append(current_chunk.strip())
                    current_chunk = sentence
            
            # Adicionar último chunk
            if current_chunk:
                chunks.append(current_chunk.strip())
        
        else:
            # Divisão forçada sem respeitar pontuação
            chunks = self._force_split_text(text)
        
        # Filtrar chunks muito pequenos (exceto último)
        filtered_chunks = []
        for i, chunk in enumerate(chunks):
            if len(chunk.strip()) >= self.min_chunk_length or i == len(chunks) - 1:
                filtered_chunks.append(chunk.strip())
            elif filtered_chunks:
                # Adicionar chunk pequeno ao anterior
                filtered_chunks[-1] += " " + chunk.strip()
        
        return filtered_chunks
    
    def _split_by_sentences(self, text: str) -> List[str]:
        """Divide texto em sentenças"""
        # Padrão mais robusto para dividir sentenças em português
        sentence_pattern = r'(?<=[.!?])\s+(?=[A-ZÁÊÔÀÉÍÓÚÂÎÔÛÃÕÇ])'
        sentences = re.split(sentence_pattern, text)
        
        # Limpar sentenças vazias
        return [s.strip() for s in sentences if s.strip()]
    
    def _force_split_text(self, text: str) -> List[str]:
        """Força divisão de texto longo sem respeitar pontuação"""
        chunks = []
        words = text.split()
        current_chunk = ""
        
        for word in words:
            test_chunk = current_chunk + (" " if current_chunk else "") + word
            
            if len(test_chunk) <= self.max_chunk_length:
                current_chunk = test_chunk
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                current_chunk = word
        
        if current_chunk:
            chunks.append(current_chunk)
        
        return chunks
    
    def estimate_duration(self, text: str, speech_rate: float = 150.0) -> float:
        """
        Estima duração de fala em segundos
        
        Args:
            text: Texto a estimar
            speech_rate: Palavras por minuto (padrão: 150)
            
        Returns:
            Duração estimada em segundos
        """
        if not text:
            return 0.0
        
        word_count = len(text.split())
        duration_minutes = word_count / speech_rate
        duration_seconds = duration_minutes * 60
        
        # Adicionar tempo para pausas de pontuação
        punctuation_count = text.count('.') + text.count(',') + text.count(';')
        pause_time = punctuation_count * 0.3  # 0.3s por pausa
        
        return duration_seconds + pause_time
    
    def validate_text_for_tts(self, text: str) -> Dict[str, Any]:
        """
        Valida se texto é adequado para TTS
        
        Returns:
            Relatório de validação
        """
        report = {
            'valid': True,
            'issues': [],
            'warnings': [],
            'stats': {
                'length': len(text),
                'word_count': len(text.split()) if text else 0,
                'estimated_duration': self.estimate_duration(text)
            }
        }
        
        if not text or not text.strip():
            report['valid'] = False
            report['issues'].append("Texto vazio")
            return report
        
        # Verificar comprimento
        if len(text) > 2000:
            report['warnings'].append("Texto muito longo, considere dividir")
        
        if len(text) < 10:
            report['warnings'].append("Texto muito curto")
        
        # Verificar caracteres problemáticos
        problematic_chars = re.findall(r'[^\w\s\.,;:!?\-\(\)\'\"àáâãéêíóôõúçÀÁÂÃÉÊÍÓÔÕÚÇ]', text)
        if problematic_chars:
            unique_chars = set(problematic_chars)
            report['warnings'].append(f"Caracteres especiais encontrados: {unique_chars}")
        
        # Verificar números sem expansão
        numbers = re.findall(r'\d+', text)
        if numbers:
            report['warnings'].append(f"Números encontrados que podem precisar de expansão: {len(numbers)}")
        
        return report
    
    def get_statistics(self) -> Dict[str, Any]:
        """Retorna estatísticas de processamento"""
        return {
            'name': self.name,
            'configuration': {
                'max_chunk_length': self.max_chunk_length,
                'min_chunk_length': self.min_chunk_length
            },
            'statistics': self._stats.copy(),
            'abbreviations_supported': len(self.ABBREVIATIONS),
            'cleanup_patterns': len(self.CLEANUP_PATTERNS)
        }
    
    def clean_text(self, text: str) -> str:
        """
        Limpa e normaliza texto para síntese
        
        Args:
            text: Texto bruto
            
        Returns:
            Texto limpo e normalizado
        """
        if not text:
            return ""
        
        try:
            # Usar métodos internos existentes
            normalized = self._normalize_text(text)
            expanded = self._expand_abbreviations(normalized)
            cleaned = self._cleanup_text(expanded)
            
            logger.debug(f"✅ Texto limpo: {len(text)} → {len(cleaned)} chars")
            return cleaned
            
        except Exception as e:
            logger.error(f"❌ Erro limpando texto: {e}")
            raise TextProcessingError(
                operation="clean_text",
                text_length=len(text),
                error_type="cleaning_failed",
                message=str(e)
            )
    
    def split_into_chunks(self, text: str, max_chunk_size: int = 180) -> List[str]:
        """
        Divide texto em chunks menores para síntese
        
        Args:
            text: Texto a ser dividido
            max_chunk_size: Tamanho máximo do chunk
            
        Returns:
            Lista de chunks de texto
        """
        if not text:
            return []
        
        try:
            # Temporariamente ajustar max_chunk_length se necessário
            original_max = self.max_chunk_length
            self.max_chunk_length = max_chunk_size
            
            try:
                # Usar método interno existente
                options = {'respect_punctuation': True, 'force_split': False}
                chunks = self._split_into_chunks(text, options)
                
                logger.debug(f"✅ Texto dividido: {len(text)} chars → {len(chunks)} chunks")
                return chunks
                
            finally:
                # Restaurar configuração original
                self.max_chunk_length = original_max
                
        except Exception as e:
            logger.error(f"❌ Erro dividindo texto: {e}")
            raise TextProcessingError(
                operation="split_into_chunks",
                text_length=len(text),
                error_type="chunking_failed",
                message=str(e)
            )
    
    def validate_text_for_synthesis(self, text: str) -> Dict[str, Any]:
        """
        Valida se o texto está adequado para síntese
        
        Args:
            text: Texto a ser validado
            
        Returns:
            Resultado da validação com métricas
        """
        try:
            # Usar método interno existente
            return self.validate_text_for_tts(text)
            
        except Exception as e:
            logger.error(f"❌ Erro validando texto: {e}")
            return {
                'valid': False,
                'issues': [f'Erro na validação: {str(e)}'],
                'warnings': [],
                'stats': {'length': len(text) if text else 0, 'word_count': 0, 'estimated_duration': 0}
            }
    
    def estimate_synthesis_time(self, text: str, speed_factor: float = 1.0) -> float:
        """
        Estima tempo de síntese baseado no texto
        
        Args:
            text: Texto a ser sintetizado
            speed_factor: Fator de velocidade
            
        Returns:
            Tempo estimado em segundos
        """
        if not text:
            return 0.0
        
        try:
            # Usar método interno existente com ajuste de velocidade
            base_duration = self.estimate_duration(text, speech_rate=150.0)
            
            # Aplicar fator de velocidade
            adjusted_duration = base_duration / max(0.1, speed_factor)
            
            logger.debug(f"✅ Tempo estimado: {adjusted_duration:.2f}s (fator: {speed_factor})")
            return adjusted_duration
            
        except Exception as e:
            logger.error(f"❌ Erro estimando tempo: {e}")
            # Retorna estimativa básica em caso de erro
            return len(text.split()) * 0.4  # ~0.4s por palavra
    
    def apply_pronunciation_fixes(self, text: str, language: str = "pt-BR") -> str:
        """
        Aplica correções de pronúncia específicas do idioma
        
        Args:
            text: Texto original
            language: Idioma do texto
            
        Returns:
            Texto com correções aplicadas
        """
        if not text:
            return ""
        
        try:
            fixed_text = text
            
            # Correções específicas para português brasileiro
            if language.lower() in ['pt-br', 'pt', 'portuguese']:
                # Correções de pronúncia comum
                pronunciation_fixes = {
                    'CEO': 'ci-i-ou',
                    'CFO': 'ci-ef-ou',
                    'CTO': 'ci-ti-ou',
                    'AI': 'inteligência artificial',
                    'ML': 'machine learning',
                    'IoT': 'internet das coisas',
                    'API': 'a-pi-ai',
                    'URL': 'u-ér-él',
                    'HTTP': 'agá-ti-ti-pê',
                    'HTTPS': 'agá-ti-ti-pê-ésse',
                    'Wi-Fi': 'uai-fai',
                    'WhatsApp': 'uats-ápp',
                    'iPhone': 'ai-fone',
                    'iPad': 'ai-pád',
                    'e-mail': 'i-meil',
                    'online': 'on-lain',
                    'offline': 'óf-lain',
                    'download': 'daun-lôud',
                    'upload': 'áp-lôud',
                    'backup': 'béc-ápp',
                    'startup': 'start-ápp',
                    'software': 'sóft-uer'
                }
                
                for term, pronunciation in pronunciation_fixes.items():
                    # Substituição case-insensitive mas preservando case do contexto
                    pattern = re.compile(re.escape(term), re.IGNORECASE)
                    fixed_text = pattern.sub(pronunciation, fixed_text)
            
            # Correções numéricas simples
            # Substituir anos (ex: 2024 → dois mil e vinte e quatro)
            year_pattern = r'\b(19|20)\d{2}\b'
            years = re.findall(year_pattern, fixed_text)
            for match in set(re.findall(year_pattern, fixed_text)):
                year = int(match)
                if 1900 <= year <= 2099:
                    year_text = self._number_to_words(year)
                    fixed_text = re.sub(rf'\b{year}\b', year_text, fixed_text)
            
            logger.debug(f"✅ Correções de pronúncia aplicadas para {language}")
            return fixed_text
            
        except Exception as e:
            logger.error(f"❌ Erro aplicando correções: {e}")
            # Retorna texto original em caso de erro
            return text
    
    def _number_to_words(self, number: int) -> str:
        """Converte número para palavras (implementação básica)"""
        if number == 2024:
            return "dois mil e vinte e quatro"
        elif number == 2023:
            return "dois mil e vinte e três"
        elif number == 2022:
            return "dois mil e vinte e dois"
        elif number == 2021:
            return "dois mil e vinte e um"
        elif number == 2020:
            return "dois mil e vinte"
        else:
            # Para outros números, retorna string simples
            return str(number)

    def is_available(self) -> bool:
        """Verifica se processador está disponível"""
        return True  # Sempre disponível (processamento básico) 