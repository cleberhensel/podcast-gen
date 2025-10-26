"""
🧠 DOMAIN MODELS - Modelos de Negócio do CoquiTTS
Entidades e Value Objects que representam conceitos do domínio TTS

Segue princípios de Domain-Driven Design:
- Value Objects são imutáveis e validam suas regras
- Entities têm identidade e podem mudar de estado
- Business Rules são encapsuladas nos próprios modelos
"""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
from enum import Enum
from pathlib import Path
import re


class QualityPreset(Enum):
    """Presets de qualidade predefinidos com configurações otimizadas"""
    SPEED = "speed"           # Velocidade máxima, qualidade aceitável
    BALANCED = "balanced"     # Balanceado entre velocidade e qualidade
    QUALITY = "quality"       # Qualidade máxima, velocidade menor
    PODCAST = "podcast"       # Otimizado especificamente para podcast


class VoiceGender(Enum):
    """Gênero da voz para classificação e seleção"""
    MALE = "male"
    FEMALE = "female"
    NEUTRAL = "neutral"


@dataclass(frozen=True)
class SynthesisParams:
    """
    Value Object: Parâmetros de síntese TTS
    Encapsula todas as configurações de síntese com validações de negócio
    """
    
    # 🎚️ PARÂMETROS DE QUALIDADE
    temperature: float = 0.85              # Criatividade/variação (0.1-1.5)
    length_penalty: float = 1.0            # Controle de duração de pausas
    repetition_penalty: float = 5.0        # Previne repetições (1.0-20.0)
    top_k: int = 50                        # Sampling diversity
    top_p: float = 0.85                    # Nucleus sampling
    
    # ⚡ PARÂMETROS DE VELOCIDADE  
    speed: float = 1.0                     # Velocidade de fala (0.5-2.0)
    decoder_iterations: int = 20           # Qualidade vs velocidade
    
    # 🎭 PARÂMETROS EXPRESSIVOS
    emotion: str = "neutral"               # Controle emocional
    style: str = "default"                 # Estilo de voz específico
    
    # 🔧 PARÂMETROS TÉCNICOS
    do_sample: bool = True                 # Habilita sampling
    num_beams: int = 1                     # Beam search (1=sampling, >1=beam)
    enable_text_splitting: bool = True     # Otimização para textos longos
    
    def __post_init__(self):
        """Validações de domínio - Business Rules"""
        if not 0.1 <= self.temperature <= 1.5:
            raise ValueError(f"Temperature deve estar entre 0.1 e 1.5, recebido: {self.temperature}")
        
        if not 0.5 <= self.speed <= 2.0:
            raise ValueError(f"Speed deve estar entre 0.5 e 2.0, recebido: {self.speed}")
        
        if not 1.0 <= self.repetition_penalty <= 20.0:
            raise ValueError(f"Repetition penalty deve estar entre 1.0 e 20.0, recebido: {self.repetition_penalty}")
        
        if not 0.1 <= self.top_p <= 1.0:
            raise ValueError(f"Top_p deve estar entre 0.1 e 1.0, recebido: {self.top_p}")
        
        if not 1 <= self.top_k <= 1000:
            raise ValueError(f"Top_k deve estar entre 1 e 1000, recebido: {self.top_k}")
        
        if not 5 <= self.decoder_iterations <= 50:
            raise ValueError(f"Decoder iterations deve estar entre 5 e 50, recebido: {self.decoder_iterations}")
    
    def to_coqui_params(self) -> Dict[str, Any]:
        """Converte para parâmetros do CoquiTTS API"""
        return {
            'temperature': self.temperature,
            'length_penalty': self.length_penalty,
            'repetition_penalty': self.repetition_penalty,
            'top_k': self.top_k,
            'top_p': self.top_p,
            'do_sample': self.do_sample,
            'num_beams': self.num_beams,
            'enable_text_splitting': self.enable_text_splitting,
        }


@dataclass(frozen=True)
class AudioConfig:
    """
    Value Object: Configurações de processamento de áudio
    Define como o áudio final será processado e otimizado
    """
    
    # 🔊 CONFIGURAÇÕES BÁSICAS
    sample_rate: int = 24000               # Taxa de amostragem (Hz)
    target_lufs: float = -23.0             # Loudness target (broadcast standard)
    
    # ⏱️ CONFIGURAÇÕES DE TIMING
    chunk_pause: float = 0.1               # Pausa entre chunks (segundos)
    sentence_pause: float = 0.15           # Pausa entre sentenças
    paragraph_pause: float = 0.3           # Pausa entre parágrafos
    
    # 🎛️ PROCESSAMENTO DE ÁUDIO
    apply_enhancement: bool = True         # Aplicar melhorias de qualidade
    apply_compression: bool = False        # Compressão dinâmica
    noise_reduction: bool = False          # Redução de ruído
    apply_eq: bool = False                 # Equalização
    
    # 🎚️ PARÂMETROS DE QUALIDADE
    normalization_method: str = "lufs"     # "lufs", "peak", "rms"
    bit_depth: int = 16                    # Profundidade de bits (16/24/32)
    
    def __post_init__(self):
        """Validações de domínio"""
        valid_sample_rates = [8000, 16000, 22050, 24000, 44100, 48000]
        if self.sample_rate not in valid_sample_rates:
            raise ValueError(f"Sample rate deve ser um de {valid_sample_rates}, recebido: {self.sample_rate}")
        
        if not -40.0 <= self.target_lufs <= -6.0:
            raise ValueError(f"Target LUFS deve estar entre -40 e -6, recebido: {self.target_lufs}")
        
        if not 0.0 <= self.chunk_pause <= 2.0:
            raise ValueError(f"Chunk pause deve estar entre 0.0 e 2.0s, recebido: {self.chunk_pause}")
        
        if self.bit_depth not in [16, 24, 32]:
            raise ValueError(f"Bit depth deve ser 16, 24 ou 32, recebido: {self.bit_depth}")
        
        if self.normalization_method not in ["lufs", "peak", "rms"]:
            raise ValueError(f"Normalization method deve ser 'lufs', 'peak' ou 'rms', recebido: {self.normalization_method}")


@dataclass
class VoiceProfile:
    """
    Entity: Perfil de voz com validação de arquivo
    Representa uma voz específica que pode ser usada para síntese
    """
    
    # 🆔 IDENTIFICAÇÃO
    id: str                                # Identificador único
    name: str                              # Nome amigável
    speaker_wav_path: Path                 # Caminho para arquivo WAV de referência
    
    # 🎭 CARACTERÍSTICAS
    language: str                          # Código de idioma (pt, en, es, etc.)
    gender: VoiceGender                    # Gênero da voz
    description: str = ""                  # Descrição textual
    
    # 📊 METADADOS
    validated: bool = False                # Se o arquivo foi validado
    validation_errors: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # 🎚️ CONFIGURAÇÕES ESPECÍFICAS
    preferred_speed: float = 1.0           # Velocidade preferida para esta voz
    preferred_temperature: float = 0.85    # Temperature preferida
    
    def __post_init__(self):
        """Validações básicas de domínio"""
        if not self.id:
            raise ValueError("ID da voz é obrigatório")
        
        if not self.name:
            raise ValueError("Nome da voz é obrigatório")
        
        # Validar formato do ID (alfanumérico + underscore)
        if not re.match(r'^[a-zA-Z0-9_]+$', self.id):
            raise ValueError(f"ID da voz deve conter apenas letras, números e underscore: {self.id}")
        
        # Validar idioma (formato ISO)
        if not re.match(r'^[a-z]{2}(-[A-Z]{2})?$', self.language):
            raise ValueError(f"Language deve estar no formato ISO (ex: 'pt', 'en-US'): {self.language}")
        
        # Converter string para Path se necessário
        if isinstance(self.speaker_wav_path, str):
            object.__setattr__(self, 'speaker_wav_path', Path(self.speaker_wav_path))
    
    def validate_file(self) -> bool:
        """
        Valida o arquivo de áudio de referência
        Atualiza o status de validação e lista de erros
        """
        self.validation_errors.clear()
        
        # Verificar existência
        if not self.speaker_wav_path.exists():
            self.validation_errors.append(f"Arquivo não encontrado: {self.speaker_wav_path}")
            self.validated = False
            return False
        
        # Verificar extensão
        if self.speaker_wav_path.suffix.lower() not in ['.wav', '.mp3', '.flac']:
            self.validation_errors.append(f"Formato não suportado: {self.speaker_wav_path.suffix}")
        
        # Verificar tamanho mínimo (pelo menos 1 segundo de áudio)
        file_size = self.speaker_wav_path.stat().st_size
        if file_size < 48000:  # ~1s @ 24kHz 16-bit mono
            self.validation_errors.append(f"Arquivo muito pequeno: {file_size} bytes (mínimo ~48KB)")
        
        # Verificar tamanho máximo (máximo 50 segundos para performance)
        if file_size > 10_000_000:  # ~50s @ 24kHz 16-bit stereo
            self.validation_errors.append(f"Arquivo muito grande: {file_size} bytes (máximo ~10MB)")
        
        self.validated = len(self.validation_errors) == 0
        return self.validated
    
    def get_signature(self) -> str:
        """Retorna assinatura única da voz para cache/comparação"""
        return f"{self.gender.value}_{self.language}_{self.id}"


@dataclass(frozen=True)
class SynthesisRequest:
    """
    Value Object: Requisição completa de síntese
    Encapsula tudo que é necessário para uma síntese TTS
    """
    
    text: str                              # Texto a ser sintetizado
    voice_profile: VoiceProfile            # Perfil de voz a usar
    synthesis_params: SynthesisParams      # Parâmetros de síntese
    audio_config: AudioConfig              # Configurações de áudio
    
    # 🏷️ METADADOS OPCIONAIS
    request_id: Optional[str] = None       # ID para tracking
    priority: int = 0                      # Prioridade (maior = mais importante)
    cache_enabled: bool = True             # Se deve usar cache
    
    def __post_init__(self):
        """Validações de negócio"""
        # Validar texto
        if not self.text.strip():
            raise ValueError("Texto não pode estar vazio")
        
        if len(self.text) > 10000:  # Limite sensato para uma requisição
            raise ValueError(f"Texto muito longo: {len(self.text)} chars (máximo 10.000)")
        
        # Validar voz
        if not self.voice_profile.validated:
            raise ValueError(f"Voice profile não validado: {self.voice_profile.validation_errors}")
        
        # Validar prioridade
        if not 0 <= self.priority <= 10:
            raise ValueError(f"Priority deve estar entre 0 e 10, recebido: {self.priority}")
    
    def get_cache_key(self) -> str:
        """Gera chave única para cache baseada no conteúdo"""
        import hashlib
        
        content = f"{self.text}_{self.voice_profile.get_signature()}_{hash(self.synthesis_params)}_{hash(self.audio_config)}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def estimate_duration(self) -> float:
        """Estima duração do áudio baseado no texto e velocidade"""
        # Média: ~150 palavras por minuto em português
        words = len(self.text.split())
        base_duration = (words / 150) * 60  # segundos
        
        # Ajustar pela velocidade configurada
        adjusted_duration = base_duration / self.synthesis_params.speed
        
        return adjusted_duration


@dataclass
class SynthesisResult:
    """
    Value Object: Resultado da síntese TTS
    Contém o áudio gerado e metadados da operação
    """
    
    # 🔊 DADOS DE ÁUDIO
    audio_data: bytes                      # Dados do áudio em formato WAV
    duration: float                        # Duração real em segundos
    sample_rate: int                       # Taxa de amostragem usada
    
    # 📊 METADADOS DA OPERAÇÃO
    synthesis_time: float = 0.0            # Tempo gasto na síntese (segundos)
    chunks_processed: int = 1              # Número de chunks processados
    successful_chunks: int = 1             # Chunks processados com sucesso
    
    # 🎯 INFORMAÇÕES DE QUALIDADE
    quality_score: Optional[float] = None  # Score de qualidade (0-1)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # 🔍 INFORMAÇÕES DE DEBUG
    processing_stats: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """Validações básicas"""
        if not self.audio_data:
            raise ValueError("Audio data não pode estar vazio")
        
        if self.duration <= 0:
            raise ValueError(f"Duration deve ser positiva, recebido: {self.duration}")
        
        if self.synthesis_time < 0:
            raise ValueError(f"Synthesis time não pode ser negativo, recebido: {self.synthesis_time}")
        
        if self.chunks_processed < 1:
            raise ValueError(f"Chunks processed deve ser pelo menos 1, recebido: {self.chunks_processed}")
        
        if self.successful_chunks > self.chunks_processed:
            raise ValueError("Successful chunks não pode ser maior que chunks processed")
    
    def get_success_rate(self) -> float:
        """Calcula taxa de sucesso dos chunks"""
        return self.successful_chunks / self.chunks_processed if self.chunks_processed > 0 else 0.0
    
    def get_speed_factor(self) -> float:
        """Calcula fator de velocidade (duração_áudio / tempo_síntese)"""
        return self.duration / self.synthesis_time if self.synthesis_time > 0 else 0.0
    
    def is_high_quality(self) -> bool:
        """Verifica se o resultado atende critérios de alta qualidade"""
        return (
            self.get_success_rate() >= 0.95 and  # 95% de chunks com sucesso
            (self.quality_score is None or self.quality_score >= 0.8) and  # Score alto se disponível
            self.get_speed_factor() > 0.1  # Não demorou muito tempo
        ) 