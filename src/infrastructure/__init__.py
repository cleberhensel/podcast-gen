"""
🔧 INFRASTRUCTURE LAYER - Camada de Infraestrutura
Contém as implementações concretas das interfaces do domínio

Responsabilidades:
- Implementar adaptadores para sistemas externos
- Prover implementações concretas dos ports
- Gerenciar recursos externos (arquivos, rede, etc.)
- Adaptar APIs externas para interfaces do domínio
"""

__version__ = "2.0.0"

# Importar módulos da infraestrutura
from . import tts_adapters
from . import audio_processors
from . import text_processors
from . import cache
from . import monitoring
from . import events

# Opcionalmente, exportar classes específicas se forem comumente usadas diretamente
# from .tts_adapters.coqui_adapter import CoquiTTSAdapter
# from .audio_processors.simple_audio_processor import SimpleAudioProcessor
# etc. 