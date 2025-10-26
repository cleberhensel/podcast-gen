"""
🔌 TTS ADAPTERS - Adaptadores de Text-to-Speech
Implementações específicas de engines TTS seguindo Clean Architecture

Adaptadores disponíveis:
- CoquiTTSAdapter: Adaptador avançado para CoquiTTS com voice cloning
- PiperTTSAdapter: Adaptador avançado para PiperTTS com multi-voice
"""

from .coqui_adapter import CoquiTTSAdapter
from .piper_adapter import PiperTTSAdapter

__all__ = [
    "CoquiTTSAdapter",
    "PiperTTSAdapter"
] 