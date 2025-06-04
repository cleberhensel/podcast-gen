#!/usr/bin/env python3
"""
CoquiTTS Podcast Generator - Módulo Simplificado
Arquitetura limpa e otimizada para geração de podcasts de alta qualidade
"""

import os
import json
import wave
import tempfile
import logging
from enum import Enum
from typing import Dict, List, Optional, Union, Any
from dataclasses import dataclass, field
from pathlib import Path
import re

# Imports TTS
try:
    from TTS.api import TTS
    import torch
    import numpy as np
    from pydub import AudioSegment
    from pydub.effects import normalize
except ImportError as e:
    print(f"Erro ao importar dependências: {e}")
    print("Execute: pip install TTS torch pydub")
    raise


class QualityProfile(Enum):
    """Perfis de qualidade predefinidos para diferentes casos de uso"""
    SPEED = "speed"           # Velocidade máxima, qualidade básica
    BALANCED = "balanced"     # Equilíbrio entre velocidade e qualidade
    QUALITY = "quality"       # Máxima qualidade, mais lento
    PODCAST = "podcast"       # Otimizado especificamente para podcasts
    PODCAST_HIGH_QUALITY = "podcast_high_quality"  # Máxima qualidade para podcast profissional


@dataclass
class AudioGenerationConfig:
    """Configurações para geração de áudio"""
    sample_rate: int = 22050
    temperature: float = 0.7
    length_penalty: float = 1.0
    repetition_penalty: float = 1.1
    top_k: int = 50
    top_p: float = 0.8
    speed: float = 1.0
    emotion: str = "neutral"
    
    # Configurações de processamento
    enable_denoise: bool = True
    enable_normalize: bool = True
    target_lufs: float = -23.0  # Padrão para podcast
    fade_duration: float = 0.1  # Fade in/out em segundos


@dataclass
class SpeakerConfig:
    """Configuração de um speaker/locutor"""
    name: str
    voice_path: str
    config: AudioGenerationConfig = field(default_factory=AudioGenerationConfig)
    
    def __post_init__(self):
        if not os.path.exists(self.voice_path):
            raise FileNotFoundError(f"Arquivo de voz não encontrado: {self.voice_path}")


@dataclass
class TranscriptSegment:
    """Segmento individual do roteiro"""
    speaker: str
    text: str
    pause_after: float = 0.5  # Pausa após o segmento em segundos
    config_override: Optional[AudioGenerationConfig] = None


class CoquiPodcastGenerator:
    """
    Gerador de Podcasts usando CoquiTTS
    Arquitetura simplificada mas robusta para integração fácil
    """
    
    def __init__(self, model_name: str = "tts_models/multilingual/multi-dataset/xtts_v2"):
        self.model_name = model_name
        self.tts_engine = None
        self.logger = self._setup_logging()
        self.speakers_config: Dict[str, SpeakerConfig] = {}
        self.quality_profiles = self._setup_quality_profiles()
        
    def _setup_logging(self) -> logging.Logger:
        """Configura logging do sistema"""
        logger = logging.getLogger(__name__)
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger
    
    def _setup_quality_profiles(self) -> Dict[QualityProfile, AudioGenerationConfig]:
        """Define os perfis de qualidade predefinidos"""
        return {
            QualityProfile.SPEED: AudioGenerationConfig(
                sample_rate=16000,
                temperature=0.9,
                length_penalty=1.2,
                repetition_penalty=1.0,
                top_k=30,
                top_p=0.9,
                speed=1.3,
                enable_denoise=False,
                enable_normalize=True,
                target_lufs=-20.0
            ),
            QualityProfile.BALANCED: AudioGenerationConfig(
                sample_rate=22050,
                temperature=0.7,
                length_penalty=1.0,
                repetition_penalty=1.1,
                top_k=50,
                top_p=0.8,
                speed=1.1,
                enable_denoise=True,
                enable_normalize=True,
                target_lufs=-23.0
            ),
            QualityProfile.QUALITY: AudioGenerationConfig(
                sample_rate=24000,
                temperature=0.5,
                length_penalty=0.8,
                repetition_penalty=1.2,
                top_k=100,
                top_p=0.7,
                speed=0.9,
                enable_denoise=True,
                enable_normalize=True,
                target_lufs=-23.0,
                fade_duration=0.2
            ),
            QualityProfile.PODCAST: AudioGenerationConfig(
                sample_rate=22050,
                temperature=0.6,
                length_penalty=0.9,
                repetition_penalty=1.15,
                top_k=75,
                top_p=0.75,
                speed=1.0,
                emotion="neutral",
                enable_denoise=True,
                enable_normalize=True,
                target_lufs=-23.0,
                fade_duration=0.15
            ),
            QualityProfile.PODCAST_HIGH_QUALITY: AudioGenerationConfig(
                sample_rate=24000,
                temperature=0.5,
                length_penalty=0.8,
                repetition_penalty=1.2,
                top_k=100,
                top_p=0.7,
                speed=0.9,
                emotion="neutral",
                enable_denoise=True,
                enable_normalize=True,
                target_lufs=-23.0,
                fade_duration=0.2
            )
        }
    
    def initialize_engine(self) -> None:
        """Inicializa o engine CoquiTTS"""
        if self.tts_engine is not None:
            return
            
        try:
            self.logger.info(f"Inicializando CoquiTTS: {self.model_name}")
            
            # Fix para PyTorch 2.6+ - Adiciona classes do TTS como globais seguros
            try:
                import torch.serialization
                
                # Lista de classes do CoquiTTS que precisam ser globais seguros
                safe_classes = []
                
                # Tenta importar e adicionar as classes necessárias
                try:
                    from TTS.tts.configs.xtts_config import XttsConfig
                    safe_classes.append(XttsConfig)
                except ImportError:
                    pass
                
                try:
                    from TTS.tts.models.xtts import XttsAudioConfig
                    safe_classes.append(XttsAudioConfig)
                except ImportError:
                    pass
                
                try:
                    from TTS.tts.configs.shared_configs import BaseDatasetConfig
                    safe_classes.append(BaseDatasetConfig)
                except ImportError:
                    pass
                
                try:
                    from TTS.config import BaseConfig
                    safe_classes.append(BaseConfig)
                except ImportError:
                    pass
                
                # Adiciona classes como globais seguros para PyTorch 2.6+
                if hasattr(torch.serialization, 'add_safe_globals') and safe_classes:
                    torch.serialization.add_safe_globals(safe_classes)
                    self.logger.info(f"Classes do CoquiTTS adicionadas como globais seguros do PyTorch: {[cls.__name__ for cls in safe_classes]}")
                
            except (ImportError, AttributeError) as e:
                self.logger.debug(f"Não foi possível configurar globais seguros do PyTorch: {e}")
            
            # Configuração do device
            device = "cuda" if torch.cuda.is_available() else "cpu"
            self.logger.info(f"Usando device: {device}")
            
            # Inicialização do TTS
            self.tts_engine = TTS(self.model_name).to(device)
            self.logger.info("Engine CoquiTTS inicializado com sucesso")
            
        except Exception as e:
            self.logger.error(f"Erro ao inicializar CoquiTTS: {e}")
            
            # Se ainda falhar, tenta uma abordagem alternativa
            if "Weights only load failed" in str(e):
                self.logger.warning("Tentando abordagem alternativa para compatibilidade com PyTorch 2.6...")
                try:
                    # Monkey patch temporário para TTS usando weights_only=False
                    import torch
                    original_load = torch.load
                    
                    def patched_load(*args, **kwargs):
                        # Força weights_only=False apenas para carregamento do TTS
                        kwargs['weights_only'] = False
                        return original_load(*args, **kwargs)
                    
                    torch.load = patched_load
                    
                    # Tenta inicializar novamente
                    self.tts_engine = TTS(self.model_name).to(device)
                    
                    # Restaura função original
                    torch.load = original_load
                    
                    self.logger.info("Engine CoquiTTS inicializado com sucesso usando modo de compatibilidade")
                    return
                    
                except Exception as e2:
                    # Restaura função original em caso de erro
                    try:
                        torch.load = original_load
                    except:
                        pass
                    self.logger.error(f"Falha também na abordagem alternativa: {e2}")
            
            raise RuntimeError(f"Falha na inicialização do CoquiTTS: {e}")
    
    def configure_speaker(self, name: str, voice_path: str, 
                         config: Optional[AudioGenerationConfig] = None) -> None:
        """Configura um speaker para uso no podcast"""
        if config is None:
            config = self.quality_profiles[QualityProfile.PODCAST]
        
        speaker_config = SpeakerConfig(name=name, voice_path=voice_path, config=config)
        self.speakers_config[name] = speaker_config
        self.logger.info(f"Speaker configurado: {name} -> {voice_path}")
    
    def configure_speakers_from_mapping(self, speaker_mapping: Dict[str, str],
                                      quality_profile: QualityProfile = QualityProfile.PODCAST) -> None:
        """Configura múltiplos speakers a partir de um mapeamento"""
        base_config = self.quality_profiles[quality_profile]
        
        for name, voice_path in speaker_mapping.items():
            self.configure_speaker(name, voice_path, base_config)
        
        self.logger.info(f"Configurados {len(speaker_mapping)} speakers com perfil {quality_profile.value}")
    
    def _validate_transcript(self, transcript: List[TranscriptSegment]) -> None:
        """Valida o roteiro do podcast"""
        if not transcript:
            raise ValueError("Transcript está vazio")
        
        # Valida speakers
        transcript_speakers = {segment.speaker for segment in transcript}
        configured_speakers = set(self.speakers_config.keys())
        
        missing_speakers = transcript_speakers - configured_speakers
        if missing_speakers:
            raise ValueError(f"Speakers não configurados: {missing_speakers}")
        
        self.logger.info(f"Transcript validado: {len(transcript)} segmentos, "
                        f"{len(transcript_speakers)} speakers únicos")
    
    def _clean_text(self, text: str) -> str:
        """Limpa e prepara texto para síntese"""
        # Remove caracteres especiais problemáticos
        text = re.sub(r'[^\w\s\.,!?;:()\-\'\"]+', ' ', text)
        
        # Normaliza espaços
        text = re.sub(r'\s+', ' ', text).strip()
        
        # Adiciona pausas naturais
        text = re.sub(r'([.!?])\s*', r'\1 ', text)
        text = re.sub(r'([,;:])\s*', r'\1 ', text)
        
        return text
    
    def _generate_speech_segment(self, segment: TranscriptSegment) -> AudioSegment:
        """Gera áudio para um segmento individual"""
        speaker_config = self.speakers_config[segment.speaker]
        config = segment.config_override or speaker_config.config
        
        # Limpa o texto
        clean_text = self._clean_text(segment.text)
        
        if not clean_text.strip():
            self.logger.warning(f"Texto vazio após limpeza para speaker {segment.speaker}")
            return AudioSegment.silent(duration=500)  # 0.5 segundo de silêncio
        
        try:
            # Cria arquivo temporário para o áudio
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
                temp_path = temp_file.name
            
            # Gera o áudio
            self.logger.debug(f"Gerando áudio para '{clean_text[:50]}...' com speaker {segment.speaker}")
            
            self.tts_engine.tts_to_file(
                text=clean_text,
                speaker_wav=speaker_config.voice_path,
                file_path=temp_path,
                language="pt"  # Português por padrão
            )
            
            # Carrega e processa o áudio
            audio = AudioSegment.from_wav(temp_path)
            
            # Aplica processamentos
            if config.enable_normalize:
                audio = normalize(audio)
            
            # Ajusta velocidade se necessário
            if config.speed != 1.0:
                audio = audio.speedup(playback_speed=config.speed)
            
            # Aplica fade
            if config.fade_duration > 0:
                fade_ms = int(config.fade_duration * 1000)
                audio = audio.fade_in(fade_ms).fade_out(fade_ms)
            
            # Adiciona pausa após o segmento
            if segment.pause_after > 0:
                pause_ms = int(segment.pause_after * 1000)
                silence = AudioSegment.silent(duration=pause_ms)
                audio = audio + silence
            
            # Remove arquivo temporário
            os.unlink(temp_path)
            
            return audio
            
        except Exception as e:
            self.logger.error(f"Erro ao gerar segmento para speaker {segment.speaker}: {e}")
            # Remove arquivo temporário em caso de erro
            if 'temp_path' in locals() and os.path.exists(temp_path):
                os.unlink(temp_path)
            raise
    
    def generate_podcast(self, transcript: List[TranscriptSegment], 
                        output_path: str) -> str:
        """
        Gera o podcast completo
        
        Args:
            transcript: Lista de segmentos do roteiro
            output_path: Caminho de saída para o arquivo MP3
            
        Returns:
            Caminho do arquivo gerado
        """
        self.initialize_engine()
        self._validate_transcript(transcript)
        
        self.logger.info(f"Iniciando geração do podcast: {len(transcript)} segmentos")
        
        try:
            # Gera todos os segmentos
            audio_segments = []
            
            for i, segment in enumerate(transcript, 1):
                self.logger.info(f"Processando segmento {i}/{len(transcript)} - "
                               f"Speaker: {segment.speaker}")
                
                audio_segment = self._generate_speech_segment(segment)
                audio_segments.append(audio_segment)
            
            # Combina todos os segmentos
            self.logger.info("Combinando segmentos de áudio...")
            final_audio = sum(audio_segments)
            
            # Aplica normalização final
            final_audio = normalize(final_audio)
            
            # Garante que o diretório de saída existe
            output_dir = os.path.dirname(output_path)
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)
            
            # Exporta para MP3
            self.logger.info(f"Exportando para MP3: {output_path}")
            final_audio.export(
                output_path,
                format="mp3",
                bitrate="192k",
                parameters=["-q:a", "0"]  # Qualidade máxima do MP3
            )
            
            # Estatísticas
            duration = len(final_audio) / 1000.0  # Duração em segundos
            self.logger.info(f"Podcast gerado com sucesso!")
            self.logger.info(f"Duração: {duration:.1f}s")
            self.logger.info(f"Arquivo: {output_path}")
            
            return output_path
            
        except Exception as e:
            self.logger.error(f"Erro durante a geração do podcast: {e}")
            raise
    
    def customize_speed_for_profile(self, profile: QualityProfile, speed: float) -> AudioGenerationConfig:
        """
        Customiza velocidade para um perfil específico
        
        Args:
            profile: Perfil de qualidade base
            speed: Nova velocidade (0.5 = 50% da velocidade, 1.0 = normal, 1.5 = 150%)
        
        Returns:
            Configuração personalizada com nova velocidade
        """
        base_config = self.quality_profiles[profile]
        
        # Cria uma nova configuração com velocidade customizada
        custom_config = AudioGenerationConfig(
            sample_rate=base_config.sample_rate,
            temperature=base_config.temperature,
            length_penalty=base_config.length_penalty,
            repetition_penalty=base_config.repetition_penalty,
            top_k=base_config.top_k,
            top_p=base_config.top_p,
            speed=speed,  # Nova velocidade
            emotion=base_config.emotion,
            enable_denoise=base_config.enable_denoise,
            enable_normalize=base_config.enable_normalize,
            target_lufs=base_config.target_lufs,
            fade_duration=base_config.fade_duration
        )
        
        self.logger.info(f"Velocidade customizada: {speed}x para perfil {profile.value}")
        return custom_config
    
    def configure_speaker_with_custom_speed(self, name: str, voice_path: str, 
                                          profile: QualityProfile = QualityProfile.PODCAST,
                                          speed: float = 1.0) -> None:
        """
        Configura speaker com velocidade personalizada
        
        Args:
            name: Nome do speaker
            voice_path: Caminho do arquivo de voz
            profile: Perfil de qualidade base
            speed: Velocidade customizada
        """
        custom_config = self.customize_speed_for_profile(profile, speed)
        self.configure_speaker(name, voice_path, custom_config)


def parse_transcript_file(file_path: str) -> List[TranscriptSegment]:
    """
    Faz parsing de arquivo de roteiro
    Suporta formatos JSON e texto simples
    """
    file_path = Path(file_path)
    
    if not file_path.exists():
        raise FileNotFoundError(f"Arquivo de roteiro não encontrado: {file_path}")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read().strip()
    
    # Tenta JSON primeiro
    if content.startswith('[') or content.startswith('{'):
        try:
            data = json.loads(content)
            if isinstance(data, list):
                return [
                    TranscriptSegment(
                        speaker=item['speaker'],
                        text=item['text'],
                        pause_after=item.get('pause_after', 0.5)
                    )
                    for item in data
                ]
        except json.JSONDecodeError:
            pass
    
    # Formato texto simples: "SPEAKER: texto"
    segments = []
    for line in content.split('\n'):
        line = line.strip()
        if not line or line.startswith('#'):  # Ignora linhas vazias e comentários
            continue
        
        if ':' in line:
            speaker, text = line.split(':', 1)
            speaker = speaker.strip()
            text = text.strip()
            
            # Remove colchetes dos nomes dos speakers se presentes
            if speaker.startswith('[') and speaker.endswith(']'):
                speaker = speaker[1:-1]
            
            segments.append(TranscriptSegment(
                speaker=speaker,
                text=text
            ))
    
    if not segments:
        raise ValueError("Nenhum segmento válido encontrado no arquivo de roteiro")
    
    return segments


def generate_podcast_simple(transcript_file: str, 
                          speaker_mapping: Dict[str, str],
                          output_path: str,
                          quality_profile: QualityProfile = QualityProfile.PODCAST) -> str:
    """
    Função simplificada para geração rápida de podcasts
    
    Args:
        transcript_file: Caminho para o arquivo de roteiro
        speaker_mapping: Mapeamento {nome_speaker: caminho_arquivo_voz}
        output_path: Caminho de saída para o MP3
        quality_profile: Perfil de qualidade a usar
        
    Returns:
        Caminho do arquivo gerado
    """
    # Cria o gerador
    generator = CoquiPodcastGenerator()
    
    # Configura speakers
    generator.configure_speakers_from_mapping(speaker_mapping, quality_profile)
    
    # Faz parsing do roteiro
    transcript = parse_transcript_file(transcript_file)
    
    # Gera o podcast
    return generator.generate_podcast(transcript, output_path)


def generate_podcast_high_quality(transcript_file: str, 
                                 speaker_mapping: Dict[str, str],
                                 output_path: str,
                                 speed: float = 0.85,
                                 custom_config: Optional[Dict[str, Any]] = None) -> str:
    """
    Função para geração de podcasts de máxima qualidade com velocidade customizável
    
    Args:
        transcript_file: Caminho para o arquivo de roteiro
        speaker_mapping: Mapeamento {nome_speaker: caminho_arquivo_voz}
        output_path: Caminho de saída para o MP3
        speed: Velocidade da fala (0.5 = muito lenta, 1.0 = normal, 1.5 = rápida)
        custom_config: Configurações adicionais personalizadas
        
    Returns:
        Caminho do arquivo gerado
    """
    # Cria o gerador
    generator = CoquiPodcastGenerator()
    
    # Configuração base de alta qualidade
    base_config = AudioGenerationConfig(
        sample_rate=24000,          # Máxima qualidade de áudio
        temperature=0.4,            # Baixa variabilidade para consistência
        length_penalty=0.7,         # Frases mais naturais
        repetition_penalty=1.3,     # Evita repetições
        top_k=150,                  # Maior diversidade de escolha
        top_p=0.65,                 # Seleção mais focada
        speed=speed,                # Velocidade personalizada
        emotion="neutral",
        enable_denoise=True,        # Redução de ruído
        enable_normalize=True,      # Normalização de volume
        target_lufs=-23.0,          # Padrão broadcast
        fade_duration=0.25          # Transições suaves
    )
    
    # Aplica configurações customizadas se fornecidas
    if custom_config:
        for key, value in custom_config.items():
            if hasattr(base_config, key):
                setattr(base_config, key, value)
    
    # Configura speakers com configuração personalizada
    for name, voice_path in speaker_mapping.items():
        generator.configure_speaker(name, voice_path, base_config)
    
    print(f"🎯 Configuração de Alta Qualidade:")
    print(f"   • Sample Rate: {base_config.sample_rate} Hz")
    print(f"   • Velocidade: {speed}x")
    print(f"   • Temperature: {base_config.temperature}")
    print(f"   • Target LUFS: {base_config.target_lufs}")
    print(f"   • Denoise: {base_config.enable_denoise}")
    
    # Faz parsing do roteiro
    transcript = parse_transcript_file(transcript_file)
    
    # Gera o podcast
    return generator.generate_podcast(transcript, output_path)


if __name__ == "__main__":
    # Exemplo de uso direto
    print("CoquiTTS Podcast Generator")
    print("Use o CLI generate-podcast.py para interface completa") 