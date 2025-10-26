"""
🔌 COQUI TTS ADAPTER - Adaptador para CoquiTTS
Implementa interface ITTSAdapter com todas as funcionalidades avançadas do CoquiTTS
"""

import logging
import os
import tempfile
import threading
import time
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
import torch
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
class CoquiModelInfo:
    """Informações sobre modelo CoquiTTS"""
    name: str
    language: str
    dataset: str
    model_type: str  # vits, tacotron2, etc.
    supports_multispeaker: bool
    supports_voice_cloning: bool
    quality_rating: float  # 1.0 - 5.0
    speed_rating: float   # 1.0 - 5.0


class CoquiTTSAdapter(ITTSAdapter):
    """
    Adaptador CoquiTTS com funcionalidades avançadas
    
    Recursos implementados:
    - Multi-speaker synthesis
    - Voice cloning via speaker embedding
    - Dynamic model loading
    - GPU/CPU optimization
    - Advanced synthesis parameters
    - Quality assessment
    - Performance monitoring
    """
    
    # Cache de modelos para evitar recarregamentos
    _model_cache: Dict[str, Any] = {}
    _cache_lock = threading.Lock()
    
    # Modelos recomendados por idioma
    RECOMMENDED_MODELS = {
        "pt-BR": [
            CoquiModelInfo("tts_models/pt/cv/vits", "pt-BR", "CommonVoice", "vits", 
                          True, True, 4.2, 4.5),
            CoquiModelInfo("tts_models/pt/cv/tacotron2-DDC", "pt-BR", "CommonVoice", "tacotron2",
                          False, False, 3.8, 3.2)
        ],
        "en": [
            CoquiModelInfo("tts_models/en/ljspeech/vits", "en", "LJSpeech", "vits",
                          False, True, 4.5, 4.8),
            CoquiModelInfo("tts_models/en/vctk/vits", "en", "VCTK", "vits",
                          True, True, 4.7, 4.6)
        ]
    }
    
    def __init__(self, enable_gpu: bool = True, model_cache_size: int = 2):
        self.name = "CoquiTTS Advanced"
        self._initialized = False
        self._enable_gpu = enable_gpu and torch.cuda.is_available()
        self._model_cache_size = model_cache_size
        self._current_model = None
        self._current_model_name = None
        self._device = "cuda" if self._enable_gpu else "cpu"
        
        # Configurações avançadas
        self.sample_rate = 22050
        self._synthesis_timeout = 30.0  # segundos
        self._max_text_length = 500
        self._voice_embeddings_cache = {}
        
        # Estatísticas
        self.stats = {
            'total_syntheses': 0,
            'successful_syntheses': 0,
            'total_synthesis_time': 0.0,
            'cache_hits': 0,
            'model_loads': 0
        }
        
        logger.info(f"🔌 {self.name} criado (GPU: {self._enable_gpu}, Device: {self._device})")

    def initialize(self, config: Dict[str, Any]) -> bool:
        """
        Inicialização avançada do CoquiTTS
        
        Config options:
        - model_name: Nome do modelo a carregar
        - enable_gpu: Usar GPU se disponível
        - synthesis_timeout: Timeout para síntese
        - preload_models: Lista de modelos para pré-carregar
        """
        if self._initialized:
            logger.info(f"✅ {self.name} já inicializado.")
            return True
        
        logger.info(f"🔌 Inicializando {self.name}...")
        
        try:
            # Verificar dependências
            self._check_dependencies()
            
            # Configurar parâmetros
            self._configure_from_config(config)
            
            # Aplicar patches e otimizações
            self._apply_optimizations()
            
            # Pré-carregar modelo padrão se especificado
            default_model = config.get('default_model', 'tts_models/pt/cv/vits')
            if default_model:
                self._load_model(default_model)
            
            # Pré-carregar modelos adicionais se especificado
            preload_models = config.get('preload_models', [])
            for model_name in preload_models[:self._model_cache_size-1]:
                try:
                    self._load_model(model_name)
                except Exception as e:
                    logger.warning(f"Falha ao pré-carregar modelo {model_name}: {e}")
            
            self._initialized = True
            logger.info(f"✅ {self.name} inicializado com sucesso")
            logger.info(f"   Device: {self._device}")
            logger.info(f"   Modelos carregados: {len(self._model_cache)}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Falha na inicialização do {self.name}: {e}")
            raise TTSInitializationError(
                adapter_name=self.name,
                initialization_step="full_initialization",
                reason=str(e),
                required_dependencies=["TTS", "torch", "numpy"]
            )

    def _check_dependencies(self) -> None:
        """Verifica dependências necessárias"""
        try:
            from TTS.api import TTS
            import torch
            import numpy as np
        except ImportError as e:
            raise TTSInitializationError(
                adapter_name=self.name,
                initialization_step="dependency_check",
                reason=f"Dependências faltando: {e}",
                required_dependencies=["TTS", "torch", "numpy"]
            )

    def _configure_from_config(self, config: Dict[str, Any]) -> None:
        """Configura adaptador a partir de configuração"""
        self._synthesis_timeout = config.get('synthesis_timeout', 30.0)
        self._max_text_length = config.get('max_text_length', 500)
        self._use_speaker_cloning = config.get('use_speaker_cloning', True)
        
        # Configurações de GPU
        if 'enable_gpu' in config:
            self._enable_gpu = config['enable_gpu'] and torch.cuda.is_available()
            self._device = "cuda" if self._enable_gpu else "cpu"

    def _apply_optimizations(self) -> None:
        """Aplica otimizações e patches"""
        # Configurar torch para otimizações
        if self._enable_gpu:
            torch.backends.cudnn.benchmark = True
            torch.backends.cudnn.deterministic = False
        
        # Configurar número de threads
        torch.set_num_threads(min(4, torch.get_num_threads()))

    def _load_model(self, model_name: str) -> Any:
        """Carrega modelo CoquiTTS com cache"""
        with self._cache_lock:
            # Verificar cache
            if model_name in self._model_cache:
                self.stats['cache_hits'] += 1
                return self._model_cache[model_name]
            
            # Gerenciar tamanho do cache
            if len(self._model_cache) >= self._model_cache_size:
                # Remover modelo mais antigo (FIFO)
                oldest_model = next(iter(self._model_cache))
                del self._model_cache[oldest_model]
                logger.debug(f"Removido modelo {oldest_model} do cache")
            
            try:
                from TTS.api import TTS
                
                logger.info(f"📥 Carregando modelo CoquiTTS: {model_name}")
                model = TTS(model_name=model_name).to(self._device)
                
                self._model_cache[model_name] = model
                self.stats['model_loads'] += 1
                
                logger.info(f"✅ Modelo {model_name} carregado")
                return model
                
            except Exception as e:
                raise TTSInitializationError(
                    adapter_name=self.name,
                    initialization_step="model_loading",
                    reason=f"Erro carregando modelo {model_name}: {e}"
                )

    def synthesize_chunk(self, text: str, voice_profile: VoiceProfile, params: SynthesisParams) -> np.ndarray:
        """
        Sintetiza chunk com funcionalidades avançadas
        """
        if not self._initialized:
            raise ModelNotInitializedError(self.name, model_type="CoquiTTS")
        
        start_time = time.time()
        self.stats['total_syntheses'] += 1
        
        try:
            # Validações
            self._validate_synthesis_input(text, voice_profile, params)
            
            # Selecionar melhor modelo para o perfil de voz
            model_name = self._select_best_model(voice_profile, params)
            model = self._load_model(model_name)
            
            # Preparar parâmetros de síntese
            synthesis_kwargs = self._prepare_synthesis_params(text, voice_profile, params)
            
            # Executar síntese com timeout
            audio_data = self._execute_synthesis_with_timeout(
                model, synthesis_kwargs, self._synthesis_timeout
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
        """Valida parâmetros de entrada para síntese"""
        if not text.strip():
            raise TTSAdapterError(
                adapter_name=self.name,
                operation="synthesis",
                error_type="validation",
                message="Texto não pode estar vazio"
            )
        
        if len(text) > self._max_text_length:
            raise TTSAdapterError(
                adapter_name=self.name,
                operation="synthesis", 
                error_type="validation",
                message=f"Texto muito longo: {len(text)} chars (máximo {self._max_text_length})"
            )
        
        # Validar voz APENAS se speaker cloning estiver habilitado
        use_speaker_cloning = getattr(self, '_use_speaker_cloning', True)  # Default: True para compatibilidade
        
        if use_speaker_cloning and not voice_profile.validate_file():
            raise VoiceNotAvailableError(
                voice_id=voice_profile.id,
                adapter_name=self.name,
                validation_errors=voice_profile.validation_errors
            )
        elif not use_speaker_cloning:
            logger.info(f"🔊 Usando voz padrão para {voice_profile.id} (speaker cloning desabilitado)")

    def _select_best_model(self, voice_profile: VoiceProfile, params: SynthesisParams) -> str:
        """Seleciona melhor modelo baseado no perfil de voz e parâmetros"""
        language = voice_profile.language
        
        # Buscar modelos recomendados para o idioma
        if language in self.RECOMMENDED_MODELS:
            models = self.RECOMMENDED_MODELS[language]
            
            # Priorizar modelos que suportam voice cloning se necessário
            if voice_profile.speaker_wav_path and voice_profile.speaker_wav_path.exists():
                cloning_models = [m for m in models if m.supports_voice_cloning]
                if cloning_models:
                    return cloning_models[0].name
            
            # Caso contrário, usar melhor modelo geral
            return models[0].name
        
        # Fallback para modelo padrão
        return "tts_models/pt/cv/vits"

    def _prepare_synthesis_params(self, text: str, voice_profile: VoiceProfile, params: SynthesisParams) -> Dict[str, Any]:
        """Prepara parâmetros para síntese CoquiTTS"""
        kwargs = {'text': text}
        
        # Parâmetros de velocidade e pitch
        if hasattr(params, 'speed') and params.speed != 1.0:
            kwargs['speed'] = params.speed
        
        # Voice cloning via speaker embedding - APENAS se habilitado
        use_speaker_cloning = getattr(self, '_use_speaker_cloning', True)
        if use_speaker_cloning and voice_profile.speaker_wav_path and voice_profile.speaker_wav_path.exists():
            kwargs['speaker_wav'] = str(voice_profile.speaker_wav_path)
            logger.debug(f"🎭 Usando speaker cloning: {voice_profile.speaker_wav_path}")
        elif not use_speaker_cloning:
            logger.debug(f"🔊 Usando voz padrão do modelo (sem speaker cloning)")
        
        # Parâmetros avançados do modelo
        if hasattr(params, 'temperature') and params.temperature:
            kwargs['temperature'] = params.temperature
        
        return kwargs

    def _execute_synthesis_with_timeout(self, model: Any, kwargs: Dict[str, Any], timeout: float) -> np.ndarray:
        """Executa síntese com timeout"""
        import signal
        
        def timeout_handler(signum, frame):
            raise SynthesisTimeoutError(timeout, len(kwargs.get('text', '')), self.name)
        
        # Configurar timeout (apenas no Unix)
        if hasattr(signal, 'SIGALRM'):
            signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(int(timeout))
        
        try:
            audio_data = model.tts(**kwargs)
            
            # Cancelar timeout
            if hasattr(signal, 'SIGALRM'):
                signal.alarm(0)
            
            return np.array(audio_data, dtype=np.float32)
            
        except Exception as e:
            if hasattr(signal, 'SIGALRM'):
                signal.alarm(0)
            raise e

    def _post_process_audio(self, audio_data: np.ndarray, params: SynthesisParams) -> np.ndarray:
        """Pós-processamento do áudio"""
        # Normalização básica
        if len(audio_data) > 0:
            max_val = np.max(np.abs(audio_data))
            if max_val > 0:
                audio_data = audio_data / max_val * 0.95
        
        return audio_data

    def is_available(self) -> bool:
        """Verifica disponibilidade do adaptador"""
        return self._initialized and len(self._model_cache) > 0

    def get_supported_languages(self) -> List[str]:
        """Lista idiomas suportados"""
        return list(self.RECOMMENDED_MODELS.keys()) + ["en", "es", "fr", "de"]

    def validate_voice_compatibility(self, voice_profile: VoiceProfile) -> bool:
        """Valida compatibilidade da voz"""
        return voice_profile.language in self.get_supported_languages()

    def get_engine_info(self) -> Dict[str, Any]:
        """Informações detalhadas do engine"""
        return {
            'name': self.name,
            'version': "CoquiTTS Advanced",
            'device': self._device,
            'gpu_available': torch.cuda.is_available(),
            'gpu_enabled': self._enable_gpu,
            'models_cached': len(self._model_cache),
            'cache_size': self._model_cache_size,
            'sample_rate': self.sample_rate,
            'synthesis_timeout': self._synthesis_timeout,
            'stats': self.stats,
            'supported_languages': self.get_supported_languages()
        }

    def test_synthesis(self, test_text: str = "Olá mundo, este é um teste do CoquiTTS.") -> bool:
        """Teste avançado de síntese"""
        if not self.is_available():
            return False
        
        try:
            # Criar perfil de teste
            test_vp = VoiceProfile(
                id="test_coqui_advanced",
                name="Test CoquiTTS Advanced",
                speaker_wav_path=Path("dummy.wav"),
                language="pt-BR",
                gender=VoiceGender.NEUTRAL
            )
            
            test_params = SynthesisParams(
                temperature=0.7,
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
        """Limpeza avançada de recursos"""
        logger.info(f"🧹 Limpando {self.name}...")
        
        with self._cache_lock:
            # Limpar cache de modelos
            for model_name in list(self._model_cache.keys()):
                try:
                    model = self._model_cache[model_name]
                    if hasattr(model, 'cpu'):
                        model.cpu()
                    del self._model_cache[model_name]
                except Exception as e:
                    logger.warning(f"Erro limpando modelo {model_name}: {e}")
            
            self._model_cache.clear()
        
        # Limpar cache CUDA se disponível
        if self._enable_gpu and torch.cuda.is_available():
            torch.cuda.empty_cache()
        
        # Resetar estado
        self._current_model = None
        self._current_model_name = None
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
            'cache_hit_rate': (
                self.stats['cache_hits'] / self.stats['model_loads'] * 100
                if self.stats['model_loads'] > 0 else 0
            ),
            'models_loaded': self.stats['model_loads'],
            'cache_hits': self.stats['cache_hits']
        } 