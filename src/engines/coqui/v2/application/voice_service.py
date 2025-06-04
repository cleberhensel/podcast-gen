"""
🎭 VOICE SERVICE - Gerenciamento de Vozes
Gerencia perfis de voz, validação e configuração para podcast
"""

import logging
from typing import List, Dict, Any, Optional
from pathlib import Path

from ..domain.models import VoiceProfile, VoiceGender, SynthesisParams
from ..domain.interfaces import IVoiceValidator, IConfigurationRepository
from ..domain.exceptions import VoiceValidationError, VoiceFileNotFoundError

logger = logging.getLogger(__name__)


class VoiceService:
    """Service: Gerenciamento de vozes e perfis"""
    
    def __init__(
        self,
        voice_validator: IVoiceValidator,
        config_repository: Optional[IConfigurationRepository] = None
    ):
        self.voice_validator = voice_validator
        self.config_repository = config_repository
        self.voice_assignments = {}  # character_id -> voice_profile
        
    def configure_podcast_voices(
        self, 
        male_voice: Optional[str] = None,
        female_voice: Optional[str] = None,
        characters_in_script: Optional[set] = None
    ) -> Dict[str, VoiceProfile]:
        """Configura vozes para podcast específico"""
        
        assignments = {}
        
        if male_voice and 'HOST_MALE' in (characters_in_script or set()):
            profile = self.create_voice_profile(
                voice_id="HOST_MALE",
                name="Apresentador Masculino",
                file_path=male_voice,
                gender=VoiceGender.MALE
            )
            assignments['HOST_MALE'] = profile
        
        if female_voice and 'HOST_FEMALE' in (characters_in_script or set()):
            profile = self.create_voice_profile(
                voice_id="HOST_FEMALE", 
                name="Apresentadora Feminina",
                file_path=female_voice,
                gender=VoiceGender.FEMALE
            )
            assignments['HOST_FEMALE'] = profile
        
        self.voice_assignments.update(assignments)
        logger.info(f"🎭 Configuradas {len(assignments)} vozes para podcast")
        
        return assignments
    
    def create_voice_profile(
        self,
        voice_id: str,
        name: str, 
        file_path: str,
        gender: VoiceGender,
        language: str = "pt"
    ) -> VoiceProfile:
        """Cria e valida perfil de voz"""
        
        if not Path(file_path).exists():
            raise VoiceFileNotFoundError(file_path)
        
        profile = VoiceProfile(
            id=voice_id,
            name=name,
            speaker_wav_path=Path(file_path),
            language=language,
            gender=gender
        )
        
        # Validar arquivo
        if not profile.validate_file():
            raise VoiceValidationError(
                f"Arquivo de voz inválido: {profile.validation_errors}",
                voice_path=file_path,
                validation_errors=profile.validation_errors
            )
        
        logger.info(f"✅ Perfil de voz criado: {voice_id} ({gender.value})")
        return profile
    
    def get_voice_for_character(self, character_id: str) -> Optional[VoiceProfile]:
        """Retorna voz configurada para personagem"""
        return self.voice_assignments.get(character_id)
    
    def list_configured_voices(self) -> List[VoiceProfile]:
        """Lista todas as vozes configuradas"""
        return list(self.voice_assignments.values())
    
    def validate_voice_file(self, file_path: str) -> bool:
        """Valida arquivo de voz"""
        return self.voice_validator.validate_voice_file(file_path) 