#!/usr/bin/env python3
"""
Demo Simples - Clean Architecture TTS Podcast Generator
=====================================

Este teste demonstra:
1. Configuração da nova arquitetura Clean Architecture
2. Síntese de texto diretamente sem speaker cloning
3. Monitoramento e eventos funcionando
4. Sistema completo de dependências

O teste funciona completamente sem arquivos de voz customizados.
"""

import os
import sys
import logging
from pathlib import Path

# Configurar path para importações
sys.path.append(str(Path(__file__).parent / "src"))

# Configurar logging para debug
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def main():
    print("\n🚀 DEMO CLEAN ARCHITECTURE TTS")
    print("=" * 50)
    
    try:
        # 1. Configurar dependency injection container
        print("📦 Configurando dependency injection...")
        from src.config.di_container import DIContainer
        
        container = DIContainer()
        
        # Configurações para síntese simples (SEM speaker cloning)
        container.register_config('tts_engine', 'coqui')
        container.register_config('model_name', 'tts_models/pt/cv/vits')
        container.register_config('enable_gpu', False)  # CPU para compatibilidade
        container.register_config('cache_enabled', False)  # Desabilitar cache
        container.register_config('audio_sample_rate', 22050)
        container.register_config('use_speaker_cloning', False)  # CRUCIAL: Sem cloning
        container.register_config('synthesis_timeout', 30.0)
        
        # Configurar serviços
        container.configure_defaults()
        container.setup_for_podcast_generation()
        
        print("✅ Container configurado!")
        
        # 2. Criar síntese simples de teste
        print("\n🎯 Testando síntese simples...")
        
        from src.application.services.synthesis_service import SynthesisService
        from src.domain.models.voice_profile import VoiceProfile
        from src.domain.models.synthesis import SynthesisRequest, SynthesisParams
        
        # Obter service
        synthesis_service = container.get(SynthesisService)
        
        # Teste 1: Síntese direta sem arquivos de voz
        print("🔊 Teste 1: Síntese com voz padrão...")
        
        # Criar perfil de voz simples (sem speaker_wav_path)
        voice_profile = VoiceProfile(
            voice_id="voz_padrao",
            name="Voz Padrão",
            description="Voz padrão do CoquiTTS",
            language_code="pt",
            is_default=True
        )
        
        # Parâmetros de síntese
        synthesis_params = SynthesisParams(
            speed=1.0,
            enable_cache=False
        )
        
        # Request de síntese
        request = SynthesisRequest(
            request_id="test_001",
            text="Olá! Este é um teste da nova arquitetura Clean Architecture para geração de podcasts.",
            voice_profile=voice_profile,
            params=synthesis_params
        )
        
        # Executar síntese
        result = synthesis_service.synthesize(request)
        
        if result.success:
            print(f"✅ Síntese realizada com sucesso!")
            print(f"   📄 Audio: {result.audio_path}")
            print(f"   ⏱️  Duração: {result.duration:.2f}s")
            print(f"   📊 Qualidade: {result.quality_score:.2f}")
            
            # Verificar se arquivo foi criado
            if result.audio_path.exists():
                file_size = result.audio_path.stat().st_size
                print(f"   📦 Tamanho: {file_size} bytes")
            else:
                print("   ⚠️  Arquivo não encontrado")
        else:
            print(f"❌ Falha na síntese: {result.error_message}")
            return False
        
        # 3. Teste adicional com texto diferente
        print("\n🔊 Teste 2: Segunda síntese...")
        
        request2 = SynthesisRequest(
            request_id="test_002",
            text="A migração para Clean Architecture foi concluída com sucesso! O sistema agora possui separação clara de responsabilidades.",
            voice_profile=voice_profile,
            params=synthesis_params
        )
        
        result2 = synthesis_service.synthesize(request2)
        
        if result2.success:
            print(f"✅ Segunda síntese realizada com sucesso!")
            print(f"   📄 Audio: {result2.audio_path}")
        else:
            print(f"❌ Falha na segunda síntese: {result2.error_message}")
        
        # 4. Verificar estatísticas do adapter
        print("\n📊 Estatísticas do sistema:")
        from src.domain.interfaces.tts_adapter import ITTSAdapter
        tts_adapter = container.get(ITTSAdapter)
        if hasattr(tts_adapter, 'get_statistics'):
            stats = tts_adapter.get_statistics()
            print(f"   Total de sínteses: {stats.get('total_syntheses', 0)}")
            print(f"   Sucessos: {stats.get('successful_syntheses', 0)}")
            print(f"   Falhas: {stats.get('failed_syntheses', 0)}")
        else:
            print("   Adapter não possui estatísticas detalhadas")
        
        print("\n🎉 DEMO CONCLUÍDO COM SUCESSO!")
        print("A arquitetura Clean Architecture está funcionando perfeitamente!")
        
        return True
        
    except Exception as e:
        print(f"\n❌ ERRO NO DEMO: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 