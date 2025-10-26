"""
🔌 MACOS TTS ADAPTER - Adaptador para o comando 'say' do macOS
Implementa interface ITTSAdapter usando a síntese de voz nativa do macOS.
"""

import logging
import subprocess
import tempfile
from pathlib import Path
from typing import List, Dict, Any, Optional
import numpy as np
import soundfile as sf # Para ler o arquivo de áudio gerado pelo 'say'
import shutil # Para verificar se 'say' está disponível

from ....domain.interfaces.tts_port import ITTSAdapter
from ....domain.models.voice_profile import VoiceProfile, VoiceGender
from ....domain.models.synthesis import SynthesisParams
from ....domain.exceptions import (
    TTSAdapterError,
    TTSInitializationError,
    VoiceNotAvailableError,
    ModelNotInitializedError
)

logger = logging.getLogger(__name__)


class MacOSTTSAdapter(ITTSAdapter):
    """
    Adaptador para o comando 'say' do macOS.
    Utiliza a funcionalidade de Text-to-Speech nativa do sistema.
    Nota: A clonagem de voz via `speaker_wav_path` não é suportada; 
          a voz usada será a selecionada nas configurações do sistema macOS ou especificada via `voice_name`.
    """
    
    def __init__(self):
        self.name = "macOS TTS (say command)"
        self._initialized = False
        self._say_command_path: Optional[str] = None
        self.sample_rate = 22050  # 'say' geralmente usa 22050 Hz para arquivos .aiff
                                  # Poderia ser ajustado se soubermos como forçar outra taxa ou reamostrar.
        
        # Mapeamento de idiomas para vozes macOS (exemplos, podem variar)
        # Estes são nomes de vozes que podem ser passados para o comando `say -v VoiceName`
        self.language_to_voice_map: Dict[str, str] = {
            "en": "Alex",        # Voz padrão em inglês americano
            "en-US": "Alex",
            "en-GB": "Daniel",    # Inglês Britânico
            "pt": "Joana",      # Português de Portugal (exemplo, verificar disponibilidade)
            "pt-BR": "Luciana",   # Português do Brasil (se disponível, ou usar um genérico como Felipe)
            "es": "Monica",     # Espanhol (Espanha)
            "es-MX": "Paulina",   # Espanhol (México)
            "fr": "Thomas",     # Francês
            "de": "Anna"        # Alemão
        }
        self.default_voice = "Alex" # Voz padrão se nenhuma específica for encontrada
        logger.info(f"🔌 {self.name} adaptador criado.")

    def initialize(self, config: Dict[str, Any]) -> bool:
        if self._initialized:
            logger.info(f"✅ {self.name} já inicializado.")
            return True
        
        logger.info(f"🔌 Inicializando {self.name}...")
        self._say_command_path = shutil.which("say")
        if not self._say_command_path:
            raise TTSInitializationError(
                adapter_name=self.name,
                initialization_step="find_say_command",
                reason="Comando 'say' não encontrado no PATH. Este adaptador é apenas para macOS."
            )
        
        # Atualizar mapeamento de vozes se fornecido na config
        if "language_to_voice_map" in config:
            self.language_to_voice_map.update(config["language_to_voice_map"])
        if "default_voice" in config:
            self.default_voice = config["default_voice"]
        if "sample_rate" in config: # Permitir override da sample_rate se necessário
            self.sample_rate = int(config["sample_rate"])
            
        self._initialized = True
        logger.info(f"✅ {self.name} inicializado com sucesso (comando 'say' em: {self._say_command_path}).")
        return True

    def synthesize_chunk(self, text: str, voice_profile: VoiceProfile, params: SynthesisParams) -> np.ndarray:
        if not self._initialized or not self._say_command_path:
            raise ModelNotInitializedError(self.name, model_type="say command")

        # Selecionar voz com base no idioma do voice_profile
        # O parâmetro `params.style` ou `params.emotion` não tem efeito direto no `say`.
        # O `voice_profile.speaker_wav_path` não é usado para clonagem aqui.
        voice_name = self.language_to_voice_map.get(voice_profile.language, self.default_voice)
        lang_code_for_say = voice_profile.language.split('-')[0] # ex: 'pt-BR' -> 'pt' se `say` não suportar região

        # `say` pode ter problemas com certos caracteres, uma limpeza básica é recomendada.
        # No entanto, a camada de TextProcessor já deve ter feito isso.
        cleaned_text = text.replace('"', '\\"').replace("'", "\\'") # Escapar aspas para shell

        with tempfile.NamedTemporaryFile(suffix=".aiff", delete=False) as tmp_audio_file:
            tmp_audio_path = Path(tmp_audio_file.name)
        
        try:
            # Construir comando: say -v VoiceName -o outputfile --data-format=LEF32@22050 text
            # O formato LEF32@rate não é universalmente suportado por `say` para -o.
            # É mais seguro gerar AIFF (padrão) e depois converter.
            # A velocidade pode ser ajustada com `say -r rate_in_wpm`.
            # params.speed (0.5-2.0) precisa ser mapeado para WPM (ex: 150 * speed).
            rate_wpm = int(160 * params.speed) # 160 WPM é uma velocidade média de fala

            command = [
                self._say_command_path,
                "-v", voice_name,
                "-r", str(rate_wpm),
                "-o", str(tmp_audio_path),
                "--file-format=AIFF", # Garantir formato AIFF
                cleaned_text
            ]
            
            logger.debug(f"Executando comando 'say': {' '.join(command)}")
            process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            stdout, stderr = process.communicate()

            if process.returncode != 0:
                logger.error(f"Erro ao executar 'say': {stderr.decode(errors='ignore')}")
                raise TTSAdapterError(self.name, "execute_say_command", stderr.decode(errors='ignore'))

            if not tmp_audio_path.exists() or tmp_audio_path.stat().st_size == 0:
                logger.error("Comando 'say' não gerou arquivo de áudio ou o arquivo está vazio.")
                raise TTSAdapterError(self.name, "audio_file_generation", "Arquivo de áudio não gerado ou vazio.")

            # Ler o arquivo AIFF e converter para numpy array float32
            # A taxa de amostragem do `say` pode variar. `soundfile` a detectará.
            audio_data, original_sr = sf.read(tmp_audio_path, dtype='float32')
            
            logger.debug(f"Áudio gerado pelo 'say': SR={original_sr}, Duração={len(audio_data)/original_sr:.2f}s")

            # Se a taxa de amostragem for diferente da esperada pelo sistema (self.sample_rate),
            # seria necessário reamostrar aqui. Por simplicidade, esta versão não reamostra,
            # mas assume que o `IAudioProcessor` pode lidar com isso ou que a taxa é aceitável.
            # Idealmente, o IAudioProcessor teria um método para normalizar a sample rate.
            # Para agora, vamos apenas logar um aviso se for diferente.
            if original_sr != self.sample_rate:
                logger.warning(f"Taxa de amostragem do áudio gerado ({original_sr}Hz) difere da taxa configurada ({self.sample_rate}Hz). Reamostragem pode ser necessária.")
                # Aqui, poderíamos usar uma lib como `librosa` ou `resampy` se a reamostragem fosse crítica aqui.
                # Ex: audio_data = librosa.resample(audio_data, orig_sr=original_sr, target_sr=self.sample_rate)
                # Por ora, vamos retornar o áudio como está.

            return audio_data # Retorna como mono por padrão
            
        finally:
            if tmp_audio_path.exists():
                try:
                    tmp_audio_path.unlink()
                except OSError as e_unlink:
                    logger.warning(f"Não foi possível remover o arquivo temporário {tmp_audio_path}: {e_unlink}")

    def is_available(self) -> bool:
        return self._initialized and self._say_command_path is not None

    def get_supported_languages(self) -> List[str]:
        # Esta é uma lista exemplificativa. O comando `say -v ?` lista as vozes instaladas.
        return list(self.language_to_voice_map.keys())

    def validate_voice_compatibility(self, voice_profile: VoiceProfile) -> bool:
        # O 'say' não usa `speaker_wav` para clonagem. A compatibilidade é baseada no idioma.
        # E se uma voz específica (VoiceProfile.id ou name mapeado para uma voz do `say`) é solicitada.
        # Por ora, apenas o idioma.
        return voice_profile.language in self.language_to_voice_map

    def get_engine_info(self) -> Dict[str, Any]:
        return {
            'name': self.name,
            'version': "N/A (macOS system version)",
            'command_path': self._say_command_path,
            'default_voice': self.default_voice,
            'language_voice_map': self.language_to_voice_map,
            'expected_sample_rate': self.sample_rate
        }

    def test_synthesis(self, test_text: str = "Olá mundo") -> bool:
        if not self.is_available():
            return False
        try:
            # Usar um VoiceProfile de teste simples
            test_vp = VoiceProfile(
                id="test_macos_say", 
                name="Test MacOS Say", 
                speaker_wav_path=Path("dummy.wav"), # Não usado
                language="pt-BR", # Ou um idioma que você tenha configurado/instalado
                gender=VoiceGender.NEUTRAL
            )
            test_params = SynthesisParams(speed=1.0)
            audio_data = self.synthesize_chunk(test_text, test_vp, test_params)
            return audio_data is not None and len(audio_data) > 0
        except Exception as e:
            logger.error(f"Teste de síntese do {self.name} falhou: {e}", exc_info=True)
            return False

    def cleanup(self) -> None:
        # Normalmente não há o que limpar para o comando 'say', 
        # a menos que arquivos temporários persistam por erro.
        logger.debug(f"🔌 {self.name} cleanup chamado.")
        self._initialized = False # Marcar como não inicializado para forçar re-init se necessário
