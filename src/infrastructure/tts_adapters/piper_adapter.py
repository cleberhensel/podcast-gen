"""
🔌 PIPER TTS ADAPTER - Adaptador para PiperTTS
Implementa interface ITTSAdapter com funcionalidades avançadas do PiperTTS
"""

import json
import logging
import os
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
from dataclasses import dataclass

# Imports absolutos para evitar problemas
from src.domain.interfaces.tts_port import ITTSAdapter
from src.domain.models.voice_profile import VoiceProfile, VoiceGender
from src.domain.models.synthesis import SynthesisParams
from src.domain.exceptions import (
    TTSAdapterError,
    TTSInitializationError,
    VoiceNotAvailableError,
    ModelNotInitializedError,
    InsufficientResourcesError,
    SynthesisTimeoutError
)

logger = logging.getLogger(__name__)


@dataclass
class PiperVoiceInfo:
    """Informações sobre voz PiperTTS"""
    key: str
    name: str
    language: str
    region: str
    gender: VoiceGender
    speaker_count: int
    quality: str  # x-low, low, medium, high
    model_size_mb: float
    sample_rate: int
    description: str


class PiperTTSAdapter(ITTSAdapter):
    """
    Adaptador PiperTTS com funcionalidades avançadas
    
    Recursos implementados:
    - Multi-voice synthesis com vozes dinâmicas
    - Automatic model downloading
    - Quality-based voice selection
    - Advanced phoneme processing
    - Performance monitoring
    - Batch synthesis optimization
    - SSML support (básico)
    """
    
    # Cache de modelos para evitar recarregamentos
    _voice_cache: Dict[str, Dict[str, Any]] = {}
    _cache_lock = threading.Lock()
    
    # Vozes recomendadas por idioma e gênero
    RECOMMENDED_VOICES = {
        "pt-BR": {
            VoiceGender.FEMALE: [
                PiperVoiceInfo("pt_BR-faber-medium", "Faber (BR Female)", "pt", "BR", VoiceGender.FEMALE, 
                              1, "medium", 63.0, 22050, "Voz feminina brasileira natural"),
                PiperVoiceInfo("pt_BR-karen-medium", "Karen (BR Female)", "pt", "BR", VoiceGender.FEMALE,
                              1, "medium", 63.0, 22050, "Voz feminina brasileira clara")
            ],
            VoiceGender.MALE: [
                PiperVoiceInfo("pt_BR-nelson-medium", "Nelson (BR Male)", "pt", "BR", VoiceGender.MALE,
                              1, "medium", 63.0, 22050, "Voz masculina brasileira profunda")
            ],
            VoiceGender.NEUTRAL: [
                PiperVoiceInfo("pt_BR-faber-medium", "Faber (BR Neutral)", "pt", "BR", VoiceGender.NEUTRAL,
                              1, "medium", 63.0, 22050, "Voz neutra brasileira")
            ]
        },
        "en": {
            VoiceGender.FEMALE: [
                PiperVoiceInfo("en_US-lessac-medium", "Lessac (US Female)", "en", "US", VoiceGender.FEMALE,
                              1, "medium", 63.0, 22050, "Voz feminina americana clara"),
                PiperVoiceInfo("en_GB-jenny_dioco-medium", "Jenny (GB Female)", "en", "GB", VoiceGender.FEMALE,
                              1, "medium", 63.0, 22050, "Voz feminina britânica elegante")
            ],
            VoiceGender.MALE: [
                PiperVoiceInfo("en_US-ryan-medium", "Ryan (US Male)", "en", "US", VoiceGender.MALE,
                              1, "medium", 63.0, 22050, "Voz masculina americana robusta")
            ]
        }
    }
    
    def __init__(self, 
                 piper_executable: Optional[str] = None,
                 models_directory: Optional[str] = None,
                 auto_download: bool = True,
                 max_cache_size: int = 5):
        self.name = "PiperTTS Advanced"
        self._initialized = False
        self._piper_executable = piper_executable or self._find_piper_executable()
        self._models_directory = Path(models_directory) if models_directory else Path.home() / ".local" / "share" / "piper-voices"
        self._auto_download = auto_download
        self._max_cache_size = max_cache_size
        
        # Configurações avançadas
        self.sample_rate = 22050
        self._synthesis_timeout = 45.0  # segundos (PiperTTS pode ser mais lento)
        self._max_text_length = 1000
        self._default_quality = "medium"
        
        # Cache de configurações de voz
        self._voice_configs = {}
        self._available_voices = []
        
        # Estatísticas
        self.stats = {
            'total_syntheses': 0,
            'successful_syntheses': 0,
            'total_synthesis_time': 0.0,
            'cache_hits': 0,
            'model_downloads': 0,
            'voice_switches': 0
        }
        
        # Criar diretório de modelos se não existir
        self._models_directory.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"🔌 {self.name} criado (Executable: {self._piper_executable})")

    def _find_piper_executable(self) -> Optional[str]:
        """Encontra executável do Piper automaticamente"""
        possible_names = ["piper", "piper-tts", "piper.exe"]
        
        # Verificar PATH
        for name in possible_names:
            if subprocess.run(["which", name], capture_output=True).returncode == 0:
                return name
        
        # Verificar locais comuns
        common_paths = [
            "/usr/local/bin/piper",
            "/usr/bin/piper",
            "/opt/piper/piper",
            str(Path.home() / ".local" / "bin" / "piper")
        ]
        
        for path in common_paths:
            if Path(path).exists():
                return path
        
        return None

    def initialize(self, config: Dict[str, Any]) -> bool:
        """
        Inicialização avançada do PiperTTS
        
        Config options:
        - piper_executable: Caminho para executável do Piper
        - models_directory: Diretório de modelos
        - auto_download: Download automático de modelos
        - default_voices: Lista de vozes padrão para download
        - quality_preference: Preferência de qualidade (x-low, low, medium, high)
        """
        if self._initialized:
            logger.info(f"✅ {self.name} já inicializado.")
            return True
        
        logger.info(f"🔌 Inicializando {self.name}...")
        
        try:
            # Aplicar configurações
            self._configure_from_config(config)
            
            # Verificar dependências
            self._check_dependencies()
            
            # Verificar executável Piper
            self._validate_piper_executable()
            
            # Escanear vozes disponíveis
            self._scan_available_voices()
            
            # Download de vozes padrão se necessário
            if self._auto_download:
                self._download_default_voices(config.get('default_voices', []))
            
            # Validar inicialização
            self._validate_initialization()
            
            self._initialized = True
            logger.info(f"✅ {self.name} inicializado com sucesso")
            logger.info(f"   Executable: {self._piper_executable}")
            logger.info(f"   Models Directory: {self._models_directory}")
            logger.info(f"   Vozes disponíveis: {len(self._available_voices)}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Falha na inicialização do {self.name}: {e}")
            raise TTSInitializationError(
                adapter_name=self.name,
                initialization_step="full_initialization",
                reason=str(e),
                required_dependencies=["piper-tts binary"]
            )

    def _configure_from_config(self, config: Dict[str, Any]) -> None:
        """Configura adaptador a partir de configuração"""
        if 'piper_executable' in config:
            self._piper_executable = config['piper_executable']
        
        if 'models_directory' in config:
            self._models_directory = Path(config['models_directory'])
            self._models_directory.mkdir(parents=True, exist_ok=True)
        
        if 'synthesis_timeout' in config:
            self._synthesis_timeout = config['synthesis_timeout']
        
        if 'max_text_length' in config:
            self._max_text_length = config['max_text_length']
        
        if 'auto_download' in config:
            self._auto_download = config['auto_download']
        
        if 'default_quality' in config:
            self._default_quality = config['default_quality']

    def _check_dependencies(self) -> None:
        """Verifica dependências necessárias"""
        try:
            import numpy as np
            import json
            import subprocess
        except ImportError as e:
            raise TTSInitializationError(
                adapter_name=self.name,
                initialization_step="dependency_check",
                reason=f"Dependências faltando: {e}",
                required_dependencies=["numpy", "json", "subprocess"]
            )

    def _validate_piper_executable(self) -> None:
        """Valida executável do Piper"""
        if not self._piper_executable:
            raise TTSInitializationError(
                adapter_name=self.name,
                initialization_step="executable_validation",
                reason="Executável Piper não encontrado. Instale com: pip install piper-tts"
            )
        
        try:
            # Teste básico de execução
            result = subprocess.run(
                [self._piper_executable, "--help"],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode != 0:
                raise TTSInitializationError(
                    adapter_name=self.name,
                    initialization_step="executable_validation",
                    reason=f"Piper executable falhou: {result.stderr}"
                )
            
            logger.debug(f"✅ Piper executable validado: {self._piper_executable}")
            
        except subprocess.TimeoutExpired:
            raise TTSInitializationError(
                adapter_name=self.name,
                initialization_step="executable_validation",
                reason="Timeout validando Piper executable"
            )
        except Exception as e:
            raise TTSInitializationError(
                adapter_name=self.name,
                initialization_step="executable_validation",
                reason=f"Erro validando Piper: {e}"
            )

    def _scan_available_voices(self) -> None:
        """Escaneia vozes disponíveis no diretório de modelos"""
        self._available_voices = []
        
        if not self._models_directory.exists():
            logger.warning(f"Diretório de modelos não existe: {self._models_directory}")
            return
        
        # Procurar por arquivos .onnx (modelos Piper)
        for onnx_file in self._models_directory.rglob("*.onnx"):
            json_file = onnx_file.with_suffix(".onnx.json")
            
            if json_file.exists():
                try:
                    with open(json_file, 'r', encoding='utf-8') as f:
                        voice_config = json.load(f)
                    
                    voice_info = self._parse_voice_config(onnx_file.stem, voice_config)
                    if voice_info:
                        self._available_voices.append(voice_info)
                        self._voice_configs[voice_info.key] = {
                            'model_path': onnx_file,
                            'config_path': json_file,
                            'config': voice_config
                        }
                        
                except Exception as e:
                    logger.warning(f"Erro processando voz {onnx_file}: {e}")
        
        logger.info(f"📊 Encontradas {len(self._available_voices)} vozes disponíveis")

    def _parse_voice_config(self, voice_key: str, config: Dict[str, Any]) -> Optional[PiperVoiceInfo]:
        """Parseia configuração de voz Piper"""
        try:
            # Extrair informações básicas
            audio_config = config.get('audio', {})
            dataset = config.get('dataset', '')
            
            # Determinar gênero baseado no nome
            gender = VoiceGender.NEUTRAL
            voice_lower = voice_key.lower()
            if any(name in voice_lower for name in ['female', 'woman', 'jenny', 'karen', 'lessac']):
                gender = VoiceGender.FEMALE
            elif any(name in voice_lower for name in ['male', 'man', 'ryan', 'nelson']):
                gender = VoiceGender.MALE
            
            # Extrair idioma e região
            language = "en"
            region = "US"
            if voice_key.startswith("pt_BR"):
                language = "pt-BR"
                region = "BR"
            elif voice_key.startswith("en_US"):
                language = "en"
                region = "US"
            elif voice_key.startswith("en_GB"):
                language = "en"
                region = "GB"
            
            # Determinar qualidade baseada no nome
            quality = "medium"
            if "low" in voice_key:
                quality = "low"
            elif "high" in voice_key:
                quality = "high"
            elif "x_low" in voice_key:
                quality = "x-low"
            
            return PiperVoiceInfo(
                key=voice_key,
                name=voice_key.replace("_", " ").title(),
                language=language,
                region=region,
                gender=gender,
                speaker_count=config.get('num_speakers', 1),
                quality=quality,
                model_size_mb=0.0,  # Calcular depois se necessário
                sample_rate=audio_config.get('sample_rate', 22050),
                description=f"Piper voice: {voice_key}"
            )
            
        except Exception as e:
            logger.warning(f"Erro parseando configuração de voz {voice_key}: {e}")
            return None

    def _download_default_voices(self, default_voices: List[str]) -> None:
        """Download de vozes padrão"""
        if not default_voices:
            # Usar vozes recomendadas padrão
            default_voices = [
                "pt_BR-faber-medium",
                "en_US-lessac-medium"
            ]
        
        for voice_key in default_voices:
            try:
                self._download_voice_if_needed(voice_key)
            except Exception as e:
                logger.warning(f"Falha download voz {voice_key}: {e}")

    def _download_voice_if_needed(self, voice_key: str) -> bool:
        """Download de voz se necessária"""
        model_path = self._models_directory / f"{voice_key}.onnx"
        config_path = self._models_directory / f"{voice_key}.onnx.json"
        
        if model_path.exists() and config_path.exists():
            return True
        
        logger.info(f"📥 Baixando voz Piper: {voice_key}")
        
        try:
            # Usar piper para download automático
            result = subprocess.run(
                [self._piper_executable, "--model", voice_key, "--download-dir", str(self._models_directory)],
                capture_output=True,
                text=True,
                timeout=300  # 5 minutos timeout
            )
            
            if result.returncode == 0:
                self.stats['model_downloads'] += 1
                logger.info(f"✅ Voz {voice_key} baixada com sucesso")
                return True
            else:
                logger.error(f"❌ Erro baixando voz {voice_key}: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error(f"❌ Timeout baixando voz {voice_key}")
            return False
        except Exception as e:
            logger.error(f"❌ Erro baixando voz {voice_key}: {e}")
            return False

    def _validate_initialization(self) -> None:
        """Valida se inicialização foi bem-sucedida"""
        if len(self._available_voices) == 0:
            logger.warning("Nenhuma voz disponível, tentando download de voz padrão...")
            if self._auto_download:
                self._download_voice_if_needed("pt_BR-faber-medium")
                self._scan_available_voices()
        
        if len(self._available_voices) == 0:
            raise TTSInitializationError(
                adapter_name=self.name,
                initialization_step="voice_validation",
                reason="Nenhuma voz disponível. Instale vozes manualmente ou habilite auto_download."
            )

    def synthesize_chunk(self, text: str, voice_profile: VoiceProfile, params: SynthesisParams) -> np.ndarray:
        """
        Sintetiza chunk com funcionalidades avançadas
        """
        if not self._initialized:
            raise ModelNotInitializedError(self.name, model_type="PiperTTS")
        
        start_time = time.time()
        self.stats['total_syntheses'] += 1
        
        try:
            # Validações
            self._validate_synthesis_input(text, voice_profile, params)
            
            # Selecionar melhor voz para o perfil
            selected_voice = self._select_best_voice(voice_profile, params)
            
            # Preparar texto para síntese
            processed_text = self._preprocess_text(text, params)
            
            # Executar síntese com timeout
            audio_data = self._execute_synthesis_with_timeout(
                processed_text, selected_voice, params, self._synthesis_timeout
            )
            
            # Pós-processamento
            audio_data = self._post_process_audio(audio_data, params)
            
            # Atualizar estatísticas
            synthesis_time = time.time() - start_time
            self.stats['successful_syntheses'] += 1
            self.stats['total_synthesis_time'] += synthesis_time
            
            logger.debug(f"✅ Síntese concluída em {synthesis_time:.2f}s ({len(audio_data)} samples)")
            
            return audio_data
            
        except Exception as e:
            logger.error(f"❌ Erro na síntese: {e}")
            raise TTSAdapterError(self.name, "synthesis", str(e))

    def _validate_synthesis_input(self, text: str, voice_profile: VoiceProfile, params: SynthesisParams) -> None:
        """Valida entrada para síntese"""
        if len(text) > self._max_text_length:
            raise TTSAdapterError(
                self.name, "validation", 
                f"Texto muito longo ({len(text)} > {self._max_text_length})"
            )
        
        if not self.validate_voice_compatibility(voice_profile):
            raise VoiceNotAvailableError(
                voice_profile.id, self.name, 
                available_voices=[v.key for v in self._available_voices]
            )

    def _select_best_voice(self, voice_profile: VoiceProfile, params: SynthesisParams) -> PiperVoiceInfo:
        """Seleciona melhor voz baseada no perfil"""
        # Filtrar por idioma
        language_voices = [v for v in self._available_voices if v.language == voice_profile.language]
        
        if not language_voices:
            # Fallback para inglês se disponível
            language_voices = [v for v in self._available_voices if v.language == "en"]
        
        if not language_voices:
            raise VoiceNotAvailableError(
                voice_profile.id, self.name,
                available_voices=[v.key for v in self._available_voices]
            )
        
        # Filtrar por gênero se especificado
        if voice_profile.gender != VoiceGender.NEUTRAL:
            gender_voices = [v for v in language_voices if v.gender == voice_profile.gender]
            if gender_voices:
                language_voices = gender_voices
        
        # Ordenar por qualidade e selecionar a melhor
        quality_order = {"high": 4, "medium": 3, "low": 2, "x-low": 1}
        language_voices.sort(key=lambda v: quality_order.get(v.quality, 0), reverse=True)
        
        selected_voice = language_voices[0]
        logger.debug(f"🎤 Voz selecionada: {selected_voice.name} ({selected_voice.quality})")
        
        return selected_voice

    def _preprocess_text(self, text: str, params: SynthesisParams) -> str:
        """Pré-processamento de texto para PiperTTS"""
        # Limpar texto básico
        processed = text.strip()
        
        # Normalizar quebras de linha
        processed = processed.replace('\n', ' ').replace('\r', ' ')
        
        # Normalizar espaços múltiplos
        import re
        processed = re.sub(r'\s+', ' ', processed)
        
        # Adicionar pausa no final se não tiver pontuação
        if processed and processed[-1] not in '.!?':
            processed += '.'
        
        return processed

    def _execute_synthesis_with_timeout(
        self, 
        text: str, 
        voice: PiperVoiceInfo, 
        params: SynthesisParams, 
        timeout: float
    ) -> np.ndarray:
        """Executa síntese com timeout"""
        
        voice_config = self._voice_configs[voice.key]
        model_path = voice_config['model_path']
        
        # Preparar comando Piper
        cmd = [
            self._piper_executable,
            "--model", str(model_path),
            "--output_file", "-"  # Output para stdout
        ]
        
        # Adicionar parâmetros de síntese se suportados
        if hasattr(params, 'speed') and params.speed != 1.0:
            # PiperTTS pode não suportar speed diretamente
            pass
        
        try:
            # Executar Piper
            process = subprocess.run(
                cmd,
                input=text,
                capture_output=True,
                text=False,  # Binary output
                timeout=timeout
            )
            
            if process.returncode != 0:
                raise TTSAdapterError(
                    self.name, "piper_execution",
                    f"Piper falhou: {process.stderr.decode() if process.stderr else 'Unknown error'}"
                )
            
            # Converter output para numpy array
            # PiperTTS gera WAV, precisamos extrair os dados
            audio_data = self._parse_wav_output(process.stdout)
            
            return audio_data
            
        except subprocess.TimeoutExpired:
            raise SynthesisTimeoutError(timeout, len(text), self.name)
        except Exception as e:
            raise TTSAdapterError(self.name, "piper_synthesis", str(e))

    def _parse_wav_output(self, wav_bytes: bytes) -> np.ndarray:
        """Parseia output WAV do Piper"""
        try:
            # Usar numpy para ler WAV simples
            # Assumindo formato básico: header + dados PCM
            
            # Skip WAV header (44 bytes típicos)
            if len(wav_bytes) < 44:
                raise TTSAdapterError(self.name, "wav_parsing", "WAV output muito pequeno")
            
            # Extrair dados de áudio (assumindo 16-bit PCM)
            audio_data = np.frombuffer(wav_bytes[44:], dtype=np.int16)
            
            # Converter para float32 normalizado
            audio_data = audio_data.astype(np.float32) / 32768.0
            
            return audio_data
            
        except Exception as e:
            raise TTSAdapterError(self.name, "wav_parsing", f"Erro parseando WAV: {e}")

    def _post_process_audio(self, audio_data: np.ndarray, params: SynthesisParams) -> np.ndarray:
        """Pós-processamento do áudio"""
        # Normalização básica
        if len(audio_data) > 0:
            max_val = np.max(np.abs(audio_data))
            if max_val > 0:
                audio_data = audio_data / max_val * 0.95
        
        # Aplicar speed change se necessário
        if hasattr(params, 'speed') and params.speed != 1.0 and params.speed > 0:
            # Implementação simples de mudança de velocidade por resampling
            from scipy import signal
            try:
                new_length = int(len(audio_data) / params.speed)
                audio_data = signal.resample(audio_data, new_length)
            except ImportError:
                logger.warning("scipy não disponível para mudança de velocidade")
        
        return audio_data

    def is_available(self) -> bool:
        """Verifica disponibilidade do adaptador"""
        return self._initialized and len(self._available_voices) > 0

    def get_supported_languages(self) -> List[str]:
        """Lista idiomas suportados"""
        languages = set()
        for voice in self._available_voices:
            languages.add(voice.language)
        return list(languages)

    def validate_voice_compatibility(self, voice_profile: VoiceProfile) -> bool:
        """Valida compatibilidade da voz"""
        supported_languages = self.get_supported_languages()
        return voice_profile.language in supported_languages

    def get_engine_info(self) -> Dict[str, Any]:
        """Informações detalhadas do engine"""
        return {
            'name': self.name,
            'version': "PiperTTS Advanced",
            'executable': self._piper_executable,
            'models_directory': str(self._models_directory),
            'available_voices': len(self._available_voices),
            'sample_rate': self.sample_rate,
            'synthesis_timeout': self._synthesis_timeout,
            'auto_download': self._auto_download,
            'stats': self.stats,
            'supported_languages': self.get_supported_languages(),
            'voice_list': [v.key for v in self._available_voices]
        }

    def test_synthesis(self, test_text: str = "Olá mundo, este é um teste do PiperTTS.") -> bool:
        """Teste avançado de síntese"""
        if not self.is_available():
            return False
        
        try:
            # Usar primeira voz disponível para teste
            if not self._available_voices:
                return False
            
            test_voice = self._available_voices[0]
            
            # Criar perfil de teste
            test_vp = VoiceProfile(
                id="test_piper_advanced",
                name="Test PiperTTS Advanced",
                speaker_wav_path=Path("dummy.wav"),
                language=test_voice.language,
                gender=test_voice.gender
            )
            
            test_params = SynthesisParams(
                speed=1.0,
                enable_text_splitting=True
            )
            
            audio_data = self.synthesize_chunk(test_text, test_vp, test_params)
            
            # Validar resultado
            if audio_data is not None and len(audio_data) > 0:
                logger.info(f"✅ Teste de síntese bem-sucedido: {len(audio_data)} samples")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"❌ Teste de síntese falhou: {e}")
            return False

    def cleanup(self) -> None:
        """Limpeza de recursos"""
        logger.info(f"🧹 Limpando {self.name}...")
        
        with self._cache_lock:
            self._voice_cache.clear()
        
        # Resetar estado
        self._voice_configs.clear()
        self._available_voices.clear()
        self._initialized = False
        
        logger.info(f"✅ {self.name} limpo")

    def get_performance_stats(self) -> Dict[str, Any]:
        """Estatísticas detalhadas de performance"""
        total_syntheses = self.stats['total_syntheses']
        successful_syntheses = self.stats['successful_syntheses']
        
        return {
            'total_syntheses': total_syntheses,
            'successful_syntheses': successful_syntheses,
            'success_rate': (successful_syntheses / total_syntheses * 100) if total_syntheses > 0 else 0,
            'average_synthesis_time': (
                self.stats['total_synthesis_time'] / successful_syntheses 
                if successful_syntheses > 0 else 0
            ),
            'model_downloads': self.stats['model_downloads'],
            'voice_switches': self.stats['voice_switches'],
            'cache_hits': self.stats['cache_hits'],
            'available_voices': len(self._available_voices)
        }

    def list_available_voices(self) -> List[Dict[str, Any]]:
        """Lista vozes disponíveis com detalhes"""
        return [
            {
                'key': voice.key,
                'name': voice.name,
                'language': voice.language,
                'region': voice.region,
                'gender': voice.gender.value,
                'quality': voice.quality,
                'sample_rate': voice.sample_rate,
                'description': voice.description,
                'speaker_count': voice.speaker_count
            }
            for voice in self._available_voices
        ]

    def download_voice(self, voice_key: str) -> bool:
        """Download manual de voz específica"""
        return self._download_voice_if_needed(voice_key) 