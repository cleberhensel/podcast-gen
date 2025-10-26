"""
🔊 SIMPLE AUDIO PROCESSOR - Processador de Áudio Simples
Implementa IAudioProcessor com funcionalidades básicas de manipulação de áudio
"""

import logging
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import wave
import io

from src.domain.interfaces.audio_processor_port import IAudioProcessor
from src.domain.models.audio import AudioConfig, AudioFormat, QualityPreset
from src.domain.exceptions import AudioProcessingError

logger = logging.getLogger(__name__)


class SimpleAudioProcessor(IAudioProcessor):
    """
    Processador de Áudio Simples
    
    Funcionalidades básicas:
    - Concatenação de segmentos de áudio
    - Normalização de volume
    - Conversão de formato (WAV)
    - Ajuste de sample rate
    - Adição de pausas entre segmentos
    - Validação de qualidade de áudio
    - Estatísticas de processamento
    """
    
    def __init__(self):
        self.name = "SimpleAudioProcessor"
        self._stats = {
            'segments_processed': 0,
            'files_created': 0,
            'total_processing_time': 0.0,
            'total_audio_duration': 0.0,
            'normalization_operations': 0,
            'format_conversions': 0
        }
        
        logger.info(f"🔊 {self.name} inicializado")
    
    def concatenate_audio_segments(
        self, 
        segments: List[np.ndarray], 
        config: AudioConfig,
        segment_pause_ms: int = 300
    ) -> np.ndarray:
        """
        Concatena segmentos de áudio com pausas
        
        Args:
            segments: Lista de arrays de áudio
            config: Configuração de áudio
            segment_pause_ms: Pausa entre segmentos em ms
            
        Returns:
            Array de áudio concatenado
        """
        if not segments:
            raise AudioProcessingError(
                operation="concatenate_segments",
                audio_length=0,
                error_type="empty_segments",
                message="Lista de segmentos vazia"
            )
        
        try:
            import time
            start_time = time.time()
            
            # Filtrar segmentos válidos
            valid_segments = []
            for i, segment in enumerate(segments):
                if segment is not None and len(segment) > 0:
                    # Garantir que é numpy array
                    if not isinstance(segment, np.ndarray):
                        segment = np.array(segment, dtype=np.float32)
                    valid_segments.append(segment)
                else:
                    logger.warning(f"Segmento {i} inválido ou vazio, ignorando")
            
            if not valid_segments:
                raise AudioProcessingError(
                    operation="concatenate_segments",
                    audio_length=0,
                    error_type="no_valid_segments",
                    message="Nenhum segmento válido encontrado"
                )
            
            # Calcular pausa em samples
            pause_samples = int(config.sample_rate * segment_pause_ms / 1000)
            pause_array = np.zeros(pause_samples, dtype=np.float32)
            
            # Concatenar com pausas
            result_segments = []
            
            for i, segment in enumerate(valid_segments):
                # Normalizar segmento individualmente
                normalized_segment = self._normalize_audio(segment)
                result_segments.append(normalized_segment)
                
                # Adicionar pausa (exceto após último segmento)
                if i < len(valid_segments) - 1:
                    result_segments.append(pause_array)
            
            # Concatenar todos os segmentos
            final_audio = np.concatenate(result_segments)
            
            # Normalização final
            final_audio = self._normalize_audio(final_audio)
            
            # Aplicar fade in/out suave
            final_audio = self._apply_fade_effects(final_audio, config.sample_rate)
            
            # Atualizar estatísticas
            processing_time = time.time() - start_time
            self._stats['segments_processed'] += len(valid_segments)
            self._stats['total_processing_time'] += processing_time
            self._stats['total_audio_duration'] += len(final_audio) / config.sample_rate
            
            logger.info(f"✅ {len(valid_segments)} segmentos concatenados "
                       f"({len(final_audio)} samples, {processing_time:.2f}s)")
            
            return final_audio
            
        except Exception as e:
            logger.error(f"❌ Erro concatenando segmentos: {e}")
            raise AudioProcessingError(
                operation="concatenate_segments",
                audio_length=sum(len(s) for s in segments if s is not None),
                error_type="concatenation_failed",
                message=str(e)
            )
    
    def _save_audio_file_internal(
        self, 
        audio_data: np.ndarray, 
        output_path: Path, 
        config: AudioConfig
    ) -> bool:
        """
        Salva áudio em arquivo (método interno)
        
        Args:
            audio_data: Array de áudio
            output_path: Caminho do arquivo de saída
            config: Configuração de áudio
            
        Returns:
            True se salvou com sucesso
        """
        if audio_data is None or len(audio_data) == 0:
            raise AudioProcessingError(
                operation="save_audio_file",
                audio_length=0,
                error_type="empty_audio",
                message="Array de áudio vazio"
            )
        
        try:
            import time
            start_time = time.time()
            
            # Criar diretório se necessário
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Garantir que é numpy array float32
            if not isinstance(audio_data, np.ndarray):
                audio_data = np.array(audio_data, dtype=np.float32)
            else:
                audio_data = audio_data.astype(np.float32)
            
            # Normalizar para evitar clipping
            audio_data = self._normalize_audio(audio_data)
            
            # Converter para int16 para WAV
            audio_int16 = (audio_data * 32767).astype(np.int16)
            
            # Salvar como WAV
            if config.format == AudioFormat.WAV or output_path.suffix.lower() == '.wav':
                self._save_wav_file(audio_int16, output_path, config.sample_rate)
            elif config.format == AudioFormat.MP3 or output_path.suffix.lower() == '.mp3':
                self._save_mp3_file(audio_int16, output_path, config.sample_rate)
            else:
                # Default para WAV
                self._save_wav_file(audio_int16, output_path, config.sample_rate)
            
            # Verificar se arquivo foi criado
            if not output_path.exists():
                raise AudioProcessingError(
                    operation="save_audio_file",
                    audio_length=len(audio_data),
                    error_type="file_not_created",
                    message=f"Arquivo não foi criado: {output_path}"
                )
            
            # Atualizar estatísticas
            processing_time = time.time() - start_time
            file_size = output_path.stat().st_size
            duration = len(audio_data) / config.sample_rate
            
            self._stats['files_created'] += 1
            self._stats['total_processing_time'] += processing_time
            
            logger.info(f"✅ Áudio salvo: {output_path}")
            logger.info(f"   Duração: {duration:.2f}s, Tamanho: {file_size/1024/1024:.1f}MB")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro salvando áudio: {e}")
            raise AudioProcessingError(
                operation="save_audio_file",
                audio_length=len(audio_data) if audio_data is not None else 0,
                error_type="save_failed",
                message=str(e)
            )
    
    def save_audio_file(self, audio_data: bytes, output_path: Path, audio_config: AudioConfig) -> bool:
        """
        Salva dados de áudio em arquivo
        
        Args:
            audio_data: Dados do áudio em bytes
            output_path: Caminho do arquivo de saída
            audio_config: Configuração de áudio
            
        Returns:
            True se salvou com sucesso
        """
        if not audio_data:
            raise AudioProcessingError(
                operation="save_audio_file",
                audio_length=0,
                error_type="empty_audio",
                message="Dados de áudio vazios"
            )
        
        try:
            # Converter bytes para numpy array
            audio_array = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32767.0
            
            # Usar método interno para salvar
            return self._save_audio_file_internal(audio_array, output_path, audio_config)
            
        except Exception as e:
            logger.error(f"❌ Erro salvando arquivo de áudio: {e}")
            raise AudioProcessingError(
                operation="save_audio_file",
                audio_length=len(audio_data),
                error_type="save_failed",
                message=str(e)
            )
    
    def _normalize_audio(self, audio_data: np.ndarray, target_peak: float = 0.95) -> np.ndarray:
        """
        Normaliza áudio para evitar clipping
        
        Args:
            audio_data: Array de áudio
            target_peak: Pico alvo (0.0 - 1.0)
            
        Returns:
            Array normalizado
        """
        if len(audio_data) == 0:
            return audio_data
        
        # Encontrar pico atual
        peak = np.max(np.abs(audio_data))
        
        if peak > 0:
            # Calcular fator de normalização
            normalization_factor = target_peak / peak
            normalized = audio_data * normalization_factor
            
            self._stats['normalization_operations'] += 1
            
            return normalized
        
        return audio_data
    
    def _apply_fade_effects(self, audio_data: np.ndarray, sample_rate: int) -> np.ndarray:
        """
        Aplica fade in/out suave
        
        Args:
            audio_data: Array de áudio
            sample_rate: Taxa de amostragem
            
        Returns:
            Array com fade aplicado
        """
        if len(audio_data) < sample_rate * 0.1:  # Menor que 100ms
            return audio_data
        
        # Duração do fade: 50ms
        fade_samples = int(sample_rate * 0.05)
        
        # Criar janelas de fade
        fade_in = np.linspace(0, 1, fade_samples)
        fade_out = np.linspace(1, 0, fade_samples)
        
        # Aplicar fade in
        audio_data[:fade_samples] *= fade_in
        
        # Aplicar fade out
        audio_data[-fade_samples:] *= fade_out
        
        return audio_data
    
    def _save_wav_file(self, audio_int16: np.ndarray, output_path: Path, sample_rate: int) -> None:
        """Salva arquivo WAV"""
        with wave.open(str(output_path), 'wb') as wav_file:
            wav_file.setnchannels(1)  # Mono
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_int16.tobytes())
    
    def _save_mp3_file(self, audio_int16: np.ndarray, output_path: Path, sample_rate: int) -> None:
        """Salva arquivo MP3 (requer pydub)"""
        try:
            from pydub import AudioSegment
            from pydub.utils import which
            
            # Converter para AudioSegment
            audio_segment = AudioSegment(
                audio_int16.tobytes(),
                frame_rate=sample_rate,
                sample_width=2,
                channels=1
            )
            
            # Salvar como MP3
            audio_segment.export(str(output_path), format="mp3", bitrate="192k")
            
            self._stats['format_conversions'] += 1
            
        except ImportError:
            logger.warning("pydub não disponível, salvando como WAV")
            # Fallback para WAV
            wav_path = output_path.with_suffix('.wav')
            self._save_wav_file(audio_int16, wav_path, sample_rate)
            
        except Exception as e:
            logger.warning(f"Erro salvando MP3, usando WAV: {e}")
            # Fallback para WAV
            wav_path = output_path.with_suffix('.wav')
            self._save_wav_file(audio_int16, wav_path, sample_rate)
    
    def apply_audio_effects(
        self, 
        audio_data: np.ndarray, 
        effects: Dict[str, Any], 
        sample_rate: int
    ) -> np.ndarray:
        """
        Aplica efeitos básicos de áudio
        
        Args:
            audio_data: Array de áudio
            effects: Dicionário de efeitos
            sample_rate: Taxa de amostragem
            
        Returns:
            Array com efeitos aplicados
        """
        if not audio_data.size or not effects:
            return audio_data
        
        try:
            processed_audio = audio_data.copy()
            
            # Ajuste de volume
            if 'volume' in effects:
                volume_factor = effects['volume']
                if 0.1 <= volume_factor <= 2.0:
                    processed_audio *= volume_factor
                    logger.debug(f"Volume ajustado: {volume_factor:.2f}x")
            
            # Fade in/out customizado
            if 'fade_in_ms' in effects:
                fade_ms = effects['fade_in_ms']
                fade_samples = int(sample_rate * fade_ms / 1000)
                if fade_samples < len(processed_audio):
                    fade_curve = np.linspace(0, 1, fade_samples)
                    processed_audio[:fade_samples] *= fade_curve
            
            if 'fade_out_ms' in effects:
                fade_ms = effects['fade_out_ms']
                fade_samples = int(sample_rate * fade_ms / 1000)
                if fade_samples < len(processed_audio):
                    fade_curve = np.linspace(1, 0, fade_samples)
                    processed_audio[-fade_samples:] *= fade_curve
            
            # Normalização final
            if effects.get('normalize', True):
                processed_audio = self._normalize_audio(processed_audio)
            
            return processed_audio
            
        except Exception as e:
            logger.error(f"❌ Erro aplicando efeitos: {e}")
            return audio_data  # Retorna áudio original em caso de erro
    
    def _validate_audio_quality_internal(self, audio_data: np.ndarray, sample_rate: int) -> Dict[str, Any]:
        """
        Valida qualidade do áudio
        
        Args:
            audio_data: Array de áudio
            sample_rate: Taxa de amostragem
            
        Returns:
            Relatório de qualidade
        """
        report = {
            'valid': True,
            'quality_score': 1.0,
            'issues': [],
            'warnings': [],
            'stats': {}
        }
        
        try:
            if audio_data is None or len(audio_data) == 0:
                report['valid'] = False
                report['quality_score'] = 0.0
                report['issues'].append("Áudio vazio")
                return report
            
            # Estatísticas básicas
            duration = len(audio_data) / sample_rate
            rms = np.sqrt(np.mean(audio_data**2))
            peak = np.max(np.abs(audio_data))
            dynamic_range = peak / (rms + 1e-7)  # Evitar divisão por zero
            
            report['stats'] = {
                'duration_seconds': duration,
                'samples': len(audio_data),
                'rms_level': float(rms),
                'peak_level': float(peak),
                'dynamic_range': float(dynamic_range),
                'sample_rate': sample_rate
            }
            
            # Verificações de qualidade
            
            # 1. Duração mínima
            if duration < 0.1:
                report['warnings'].append("Áudio muito curto")
                report['quality_score'] -= 0.2
            
            # 2. Clipping
            if peak > 0.99:
                report['issues'].append("Possível clipping detectado")
                report['quality_score'] -= 0.3
            
            # 3. Nível muito baixo
            if rms < 0.01:
                report['warnings'].append("Nível de áudio muito baixo")
                report['quality_score'] -= 0.1
            
            # 4. Silêncio excessivo
            silence_threshold = 0.001
            silence_samples = np.sum(np.abs(audio_data) < silence_threshold)
            silence_ratio = silence_samples / len(audio_data)
            
            if silence_ratio > 0.5:
                report['warnings'].append(f"Muito silêncio detectado ({silence_ratio*100:.1f}%)")
                report['quality_score'] -= 0.1
            
            # 5. Faixa dinâmica
            if dynamic_range < 2:
                report['warnings'].append("Baixa faixa dinâmica")
                report['quality_score'] -= 0.1
            elif dynamic_range > 50:
                report['warnings'].append("Faixa dinâmica muito alta")
                report['quality_score'] -= 0.1
            
            # Garantir score mínimo
            report['quality_score'] = max(0.0, report['quality_score'])
            
            return report
            
        except Exception as e:
            logger.error(f"❌ Erro validando qualidade: {e}")
            report['valid'] = False
            report['issues'].append(f"Erro na validação: {e}")
            return report
    
    def get_audio_info(self, file_path: Path) -> Dict[str, Any]:
        """
        Obtém informações de arquivo de áudio
        
        Args:
            file_path: Caminho do arquivo
            
        Returns:
            Informações do arquivo
        """
        try:
            if not file_path.exists():
                return {'valid': False, 'error': 'Arquivo não encontrado'}
            
            info = {
                'valid': True,
                'file_path': str(file_path),
                'file_size': file_path.stat().st_size,
                'format': file_path.suffix.lower()
            }
            
            # Tentar ler como WAV
            if file_path.suffix.lower() == '.wav':
                try:
                    with wave.open(str(file_path), 'rb') as wav_file:
                        info.update({
                            'sample_rate': wav_file.getframerate(),
                            'channels': wav_file.getnchannels(),
                            'sample_width': wav_file.getsampwidth(),
                            'frames': wav_file.getnframes(),
                            'duration': wav_file.getnframes() / wav_file.getframerate()
                        })
                except Exception as e:
                    info['error'] = f"Erro lendo WAV: {e}"
                    info['valid'] = False
            
            return info
            
        except Exception as e:
            return {'valid': False, 'error': str(e)}
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Obtém estatísticas de processamento
        
        Returns:
            Dicionário com estatísticas
        """
        return {
            **self._stats,
            'processor_name': self.name,
            'processing_efficiency': (
                self._stats['segments_processed'] / max(1, self._stats['total_processing_time'])
            ),
            'average_file_size': "N/A"  # Seria necessário manter histórico
        }
    
    def combine_audio_segments(self, audio_segments: List[bytes], audio_config: AudioConfig) -> bytes:
        """
        Combina múltiplos segmentos de áudio em um único arquivo
        
        Args:
            audio_segments: Lista de dados de áudio em bytes
            audio_config: Configuração de áudio
            
        Returns:
            Dados de áudio combinados em bytes
        """
        if not audio_segments:
            raise AudioProcessingError(
                operation="combine_audio_segments",
                audio_length=0,
                error_type="empty_segments",
                message="Lista de segmentos vazia"
            )
        
        try:
            # Converter bytes para numpy arrays
            numpy_segments = []
            for i, segment_bytes in enumerate(audio_segments):
                if not segment_bytes:
                    logger.warning(f"Segmento {i} vazio, ignorando")
                    continue
                    
                # Converter bytes para numpy array
                # Assumindo formato int16 (2 bytes por sample)
                segment_array = np.frombuffer(segment_bytes, dtype=np.int16).astype(np.float32) / 32767.0
                numpy_segments.append(segment_array)
            
            if not numpy_segments:
                raise AudioProcessingError(
                    operation="combine_audio_segments",
                    audio_length=0,
                    error_type="no_valid_segments",
                    message="Nenhum segmento válido encontrado"
                )
            
            # Usar método existente para concatenar
            combined_audio = self.concatenate_audio_segments(numpy_segments, audio_config)
            
            # Converter de volta para bytes (int16)
            audio_int16 = (combined_audio * 32767).astype(np.int16)
            return audio_int16.tobytes()
            
        except Exception as e:
            logger.error(f"❌ Erro combinando segmentos: {e}")
            raise AudioProcessingError(
                operation="combine_audio_segments",
                audio_length=sum(len(s) for s in audio_segments),
                error_type="combination_failed",
                message=str(e)
            )
    
    def normalize_audio(self, audio_data: bytes, target_lufs: float = -16.0) -> bytes:
        """
        Normaliza o áudio para um nível específico
        
        Args:
            audio_data: Dados do áudio em bytes
            target_lufs: Nível LUFS alvo (aproximado como peak)
            
        Returns:
            Áudio normalizado em bytes
        """
        if not audio_data:
            raise AudioProcessingError(
                operation="normalize_audio",
                audio_length=0,
                error_type="empty_audio",
                message="Dados de áudio vazios"
            )
        
        try:
            # Converter bytes para numpy array
            audio_array = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32767.0
            
            # Converter LUFS para fator aproximado (simplificado)
            # LUFS -16 ≈ peak 0.5, LUFS -23 ≈ peak 0.25
            target_peak = min(0.95, 10 ** ((target_lufs + 20) / 20))
            
            # Normalizar usando método existente
            normalized_audio = self._normalize_audio(audio_array, target_peak)
            
            # Converter de volta para bytes
            audio_int16 = (normalized_audio * 32767).astype(np.int16)
            
            self._stats['normalization_operations'] += 1
            
            logger.debug(f"✅ Áudio normalizado para LUFS {target_lufs:.1f} (peak ≈ {target_peak:.2f})")
            
            return audio_int16.tobytes()
            
        except Exception as e:
            logger.error(f"❌ Erro normalizando áudio: {e}")
            raise AudioProcessingError(
                operation="normalize_audio",
                audio_length=len(audio_data),
                error_type="normalization_failed",
                message=str(e)
            )
    
    def convert_format(self, audio_data: bytes, source_config: AudioConfig, target_config: AudioConfig) -> bytes:
        """
        Converte áudio entre formatos
        
        Args:
            audio_data: Dados do áudio em bytes
            source_config: Configuração do áudio fonte
            target_config: Configuração do áudio destino
            
        Returns:
            Áudio convertido em bytes
        """
        if not audio_data:
            raise AudioProcessingError(
                operation="convert_format",
                audio_length=0,
                error_type="empty_audio",
                message="Dados de áudio vazios"
            )
        
        try:
            # Converter bytes para numpy array baseado na config source
            if source_config.sample_rate == target_config.sample_rate:
                # Mesma taxa de amostragem, apenas normalizar
                audio_array = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32767.0
                converted_array = audio_array
            else:
                # Conversão de sample rate simples (sem resampling real)
                # Para implementação completa, seria necessário scipy.signal.resample
                audio_array = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32767.0
                
                logger.warning(f"⚠️ Conversão de sample rate {source_config.sample_rate}Hz → "
                              f"{target_config.sample_rate}Hz não implementada, mantendo original")
                
                converted_array = audio_array
            
            # Aplicar normalização se necessário
            if source_config.quality != target_config.quality:
                # Ajustar qualidade através de normalização
                if target_config.quality.value == "high":
                    converted_array = self._normalize_audio(converted_array, 0.95)
                elif target_config.quality.value == "medium":
                    converted_array = self._normalize_audio(converted_array, 0.85)
                else:  # low
                    converted_array = self._normalize_audio(converted_array, 0.75)
            
            # Converter de volta para bytes
            audio_int16 = (converted_array * 32767).astype(np.int16)
            
            self._stats['format_conversions'] += 1
            
            logger.debug(f"✅ Formato convertido: {source_config.format} → {target_config.format}")
            
            return audio_int16.tobytes()
            
        except Exception as e:
            logger.error(f"❌ Erro convertendo formato: {e}")
            raise AudioProcessingError(
                operation="convert_format",
                audio_length=len(audio_data),
                error_type="conversion_failed",
                message=str(e)
            )
    
    def validate_audio_quality(self, audio_data: bytes) -> Dict[str, Any]:
        """
        Valida qualidade do áudio
        
        Args:
            audio_data: Dados do áudio em bytes
            
        Returns:
            Métricas de qualidade
        """
        if not audio_data:
            return {
                'valid': False,
                'quality_score': 0.0,
                'issues': ['Dados de áudio vazios'],
                'warnings': [],
                'stats': {}
            }
        
        try:
            # Converter bytes para numpy array
            audio_array = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32767.0
            
            # Usar método existente que trabalha com numpy arrays
            # Assumir sample rate padrão de 22050 se não especificado
            return self._validate_audio_quality_internal(audio_array, 22050)
            
        except Exception as e:
            logger.error(f"❌ Erro validando qualidade: {e}")
            return {
                'valid': False,
                'quality_score': 0.0,
                'issues': [f'Erro na validação: {str(e)}'],
                'warnings': [],
                'stats': {}
            }
    
    def is_available(self) -> bool:
        """Verifica se processador está disponível"""
        return True  # Sempre disponível (funcionalidades básicas) 