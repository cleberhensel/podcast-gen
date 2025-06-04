"""
🔊 AUDIO PROCESSOR - Processamento de Áudio
Processa, concatena e converte áudio para a nova arquitetura
"""

import logging
import io
import wave
import numpy as np
from typing import List, Dict, Any

from ..domain.models import AudioConfig
from ..domain.interfaces import IAudioProcessor
from ..domain.exceptions import AudioProcessingError

logger = logging.getLogger(__name__)


class AudioProcessor:
    """Implementação do processador de áudio"""
    
    def __init__(self):
        self.default_sample_rate = 24000
        
    def process_audio(self, audio: np.ndarray, config: AudioConfig) -> np.ndarray:
        """Processa áudio com configurações específicas"""
        try:
            processed_audio = audio.copy()
            
            # Normalização
            if config.apply_enhancement:
                processed_audio = self._normalize_audio(processed_audio, config.target_lufs)
            
            return processed_audio
            
        except Exception as e:
            raise AudioProcessingError(f"Erro processando áudio: {e}") from e
    
    def concatenate_chunks(self, chunks: List[np.ndarray], pause_duration: float = 0.1) -> np.ndarray:
        """Concatena chunks com pausas"""
        if not chunks:
            raise AudioProcessingError("Lista de chunks vazia")
        
        if len(chunks) == 1:
            return chunks[0]
        
        # Calcular samples de pausa
        pause_samples = int(pause_duration * self.default_sample_rate)
        pause_audio = np.zeros(pause_samples, dtype=np.float32)
        
        # Concatenar com pausas
        result = chunks[0]
        for chunk in chunks[1:]:
            result = np.concatenate([result, pause_audio, chunk])
        
        return result
    
    def convert_to_bytes(self, audio: np.ndarray, sample_rate: int, bit_depth: int = 16) -> bytes:
        """Converte array numpy para bytes WAV"""
        try:
            # Normalizar para evitar clipping
            if np.max(np.abs(audio)) > 1.0:
                audio = audio / np.max(np.abs(audio)) * 0.95
            
            # Converter para int16
            if bit_depth == 16:
                audio_int = (audio * 32767).astype(np.int16)
            else:
                audio_int = audio
            
            # Criar WAV em memória
            buffer = io.BytesIO()
            with wave.open(buffer, 'wb') as wav_file:
                wav_file.setnchannels(1)  # Mono
                wav_file.setsampwidth(bit_depth // 8)
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(audio_int.tobytes())
            
            return buffer.getvalue()
            
        except Exception as e:
            raise AudioProcessingError(f"Erro convertendo para bytes: {e}") from e
    
    def analyze_quality(self, audio: np.ndarray, sample_rate: int) -> Dict[str, float]:
        """Analisa qualidade do áudio"""
        try:
            # Métricas básicas
            rms = np.sqrt(np.mean(audio ** 2))
            peak = np.max(np.abs(audio))
            
            # Estimativa de SNR simples
            signal_power = np.mean(audio ** 2)
            noise_power = np.var(audio - np.mean(audio))
            snr = 10 * np.log10(signal_power / max(noise_power, 1e-10))
            
            return {
                'rms': float(rms),
                'peak': float(peak), 
                'snr_estimate': float(snr),
                'duration': len(audio) / sample_rate
            }
            
        except Exception as e:
            logger.warning(f"Erro analisando qualidade: {e}")
            return {}
    
    def apply_enhancement(self, audio: np.ndarray, sample_rate: int) -> np.ndarray:
        """Aplica melhorias básicas ao áudio"""
        enhanced = audio.copy()
        
        # Normalização básica
        enhanced = self._normalize_audio(enhanced)
        
        return enhanced
    
    def _normalize_audio(self, audio: np.ndarray, target_lufs: float = -23.0) -> np.ndarray:
        """Normaliza áudio (versão simplificada)"""
        # Para uma implementação completa, seria necessário usar pyloudnorm
        # Por ora, normalização simples por peak
        peak = np.max(np.abs(audio))
        if peak > 0:
            return audio / peak * 0.95
        return audio 