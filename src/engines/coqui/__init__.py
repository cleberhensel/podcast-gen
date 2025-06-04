"""
🎤 CoquiTTS Engine - Arquitetura Clean
Engine TTS profissional com clonagem de voz usando xTTS v2

Este módulo implementa Clean Architecture + Hexagonal para máxima:
- Testabilidade
- Manutenibilidade  
- Configurabilidade
- Performance
"""

__version__ = "2.0.0"
__author__ = "CoquiTTS Clean Architecture Team"

# 🔄 COMPATIBILIDADE BACKWARD - Importação da implementação legacy
# Isso permite que código existente continue funcionando sem mudanças
try:
    from .legacy_adapter import CoquiTTSEngineV2 as CoquiTTSEngine
    LEGACY_AVAILABLE = True
except ImportError:
    # Fallback para implementação original se adapter não disponível
    try:
        from ..coqui_tts import CoquiTTSEngine
        LEGACY_AVAILABLE = False
    except ImportError:
        CoquiTTSEngine = None
        LEGACY_AVAILABLE = False

# 🚀 NOVA API V2 - Para código que quer usar funcionalidades avançadas
try:
    from .v2.application.synthesis_service import SynthesisService
    from .v2.application.voice_service import VoiceService  
    from .v2.application.quality_service import QualityService
    from .v2.config.presets import QualityPresets
    from .v2.config.settings import CoquiTTSSettings
    V2_AVAILABLE = True
except ImportError:
    V2_AVAILABLE = False
    SynthesisService = None
    VoiceService = None
    QualityService = None
    QualityPresets = None
    CoquiTTSSettings = None

# 🏭 FACTORY OTIMIZADA - Interface simplificada para diferentes casos de uso
def get_optimized_engine(quality_preset: str = "balanced", **kwargs):
    """
    Factory otimizada para diferentes casos de uso
    
    Args:
        quality_preset: "speed", "balanced", "quality", "podcast"
        **kwargs: Configurações adicionais
        
    Returns:
        Engine CoquiTTS otimizado para o caso de uso
    """
    if not CoquiTTSEngine:
        raise RuntimeError("CoquiTTS não disponível - verifique instalação")
    
    engine = CoquiTTSEngine()
    
    # Aplicar preset se nova API disponível
    if V2_AVAILABLE and hasattr(engine, 'configure_quality_preset'):
        engine.configure_quality_preset(quality_preset)
    
    # Aplicar configurações adicionais
    if kwargs:
        engine.configure(kwargs)
    
    return engine

# 📊 INFORMAÇÕES DO MÓDULO
def get_module_info():
    """Retorna informações sobre disponibilidade de funcionalidades"""
    return {
        'version': __version__,
        'legacy_available': LEGACY_AVAILABLE,
        'v2_available': V2_AVAILABLE,
        'engine_available': CoquiTTSEngine is not None,
        'features': {
            'voice_cloning': True,
            'quality_presets': V2_AVAILABLE,
            'advanced_config': V2_AVAILABLE,
            'real_time': False  # Para futuras versões
        }
    }

# 🎯 EXPORTS PRINCIPAIS
__all__ = [
    'CoquiTTSEngine',           # Compatibilidade backward
    'get_optimized_engine',     # Factory simplificada
    'get_module_info',          # Informações do módulo
    
    # V2 API (se disponível)
    'SynthesisService',
    'VoiceService', 
    'QualityService',
    'QualityPresets',
    'CoquiTTSSettings',
] 