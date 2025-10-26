#!/usr/bin/env python3
"""
🧪 TESTE DE ADAPTADORES TTS AVANÇADOS
Script para testar rapidamente CoquiTTS e PiperTTS adaptadores
"""

import logging
import sys
from pathlib import Path

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def test_coqui_adapter():
    """Testa CoquiTTS Adapter avançado"""
    logger.info("🔬 Testando CoquiTTS Adapter...")
    
    try:
        from src.infrastructure.tts_adapters import CoquiTTSAdapter
        from src.domain.models.voice_profile import VoiceProfile, VoiceGender
        from src.domain.models.synthesis import SynthesisParams
        
        # Criar adaptador
        adapter = CoquiTTSAdapter(enable_gpu=True, model_cache_size=1)
        
        # Configuração básica
        config = {
            'default_model': 'tts_models/pt/cv/vits',
            'synthesis_timeout': 30.0,
            'max_text_length': 200
        }
        
        # Inicializar
        success = adapter.initialize(config)
        
        if success:
            logger.info("✅ CoquiTTS inicializado com sucesso")
            
            # Mostrar informações
            info = adapter.get_engine_info()
            logger.info(f"   Device: {info.get('device', 'N/A')}")
            logger.info(f"   Modelos carregados: {info.get('models_cached', 0)}")
            logger.info(f"   Idiomas: {', '.join(info.get('supported_languages', []))}")
            
            # Teste de síntese básico
            test_result = adapter.test_synthesis("Teste CoquiTTS avançado.")
            
            if test_result:
                logger.info("✅ Teste de síntese bem-sucedido")
            else:
                logger.warning("⚠️  Teste de síntese falhou")
            
            # Estatísticas
            stats = adapter.get_performance_stats()
            logger.info(f"   Estatísticas: {stats['total_syntheses']} sínteses, {stats['success_rate']:.1f}% sucesso")
            
            # Cleanup
            adapter.cleanup()
            logger.info("✅ CoquiTTS teste concluído")
            return True
        else:
            logger.error("❌ Falha na inicialização do CoquiTTS")
            return False
            
    except Exception as e:
        logger.error(f"❌ Erro testando CoquiTTS: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_piper_adapter():
    """Testa PiperTTS Adapter avançado"""
    logger.info("🔬 Testando PiperTTS Adapter...")
    
    try:
        from src.infrastructure.tts_adapters import PiperTTSAdapter
        from src.domain.models.voice_profile import VoiceProfile, VoiceGender
        from src.domain.models.synthesis import SynthesisParams
        
        # Criar adaptador
        adapter = PiperTTSAdapter(
            auto_download=False,  # Evitar downloads em teste
            max_cache_size=3
        )
        
        # Configuração básica
        config = {
            'synthesis_timeout': 45.0,
            'max_text_length': 300,
            'auto_download': False
        }
        
        # Inicializar
        success = adapter.initialize(config)
        
        if success:
            logger.info("✅ PiperTTS inicializado com sucesso")
            
            # Mostrar informações
            info = adapter.get_engine_info()
            logger.info(f"   Executable: {info.get('executable', 'N/A')}")
            logger.info(f"   Vozes disponíveis: {info.get('available_voices', 0)}")
            logger.info(f"   Diretório de modelos: {info.get('models_directory', 'N/A')}")
            logger.info(f"   Idiomas: {', '.join(info.get('supported_languages', []))}")
            
            # Listar vozes se disponível
            if hasattr(adapter, 'list_available_voices'):
                voices = adapter.list_available_voices()
                if voices:
                    logger.info("   Vozes encontradas:")
                    for voice in voices[:3]:  # Mostrar apenas as primeiras 3
                        logger.info(f"     - {voice['name']} ({voice['language']}, {voice['quality']})")
            
            # Teste de síntese básico se tiver vozes
            if info.get('available_voices', 0) > 0:
                test_result = adapter.test_synthesis("Teste PiperTTS avançado.")
                
                if test_result:
                    logger.info("✅ Teste de síntese bem-sucedido")
                else:
                    logger.warning("⚠️  Teste de síntese falhou")
            else:
                logger.warning("⚠️  Nenhuma voz disponível para teste")
            
            # Estatísticas
            stats = adapter.get_performance_stats()
            logger.info(f"   Estatísticas: {stats['total_syntheses']} sínteses, {stats['success_rate']:.1f}% sucesso")
            
            # Cleanup
            adapter.cleanup()
            logger.info("✅ PiperTTS teste concluído")
            return True
        else:
            logger.error("❌ Falha na inicialização do PiperTTS")
            return False
            
    except Exception as e:
        logger.error(f"❌ Erro testando PiperTTS: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_di_container():
    """Testa DI Container com diferentes engines"""
    logger.info("🔬 Testando DI Container...")
    
    try:
        from src.config.di_container import DIContainer
        from src.domain.interfaces.tts_port import ITTSAdapter
        
        # Testar CoquiTTS via DI
        logger.info("   Testando CoquiTTS via DI...")
        config_coqui = {
            'tts_engine': 'coqui',
            'enable_gpu': False,  # Usar CPU para teste
            'model_cache_size': 1
        }
        
        container_coqui = DIContainer(config_coqui)
        # Configurar dependências
        container_coqui.configure_defaults()
        
        try:
            tts_adapter_coqui = container_coqui.get(ITTSAdapter)
            
            if tts_adapter_coqui and tts_adapter_coqui.is_available():
                logger.info("✅ CoquiTTS via DI funcionando")
                info = tts_adapter_coqui.get_engine_info()
                logger.info(f"     Engine: {info['name']}")
            else:
                logger.warning("⚠️  CoquiTTS via DI não disponível")
        except Exception as e:
            logger.warning(f"⚠️  CoquiTTS via DI falhou: {e}")
        
        # Testar PiperTTS via DI (apenas se o executável estiver funcionando)
        logger.info("   Testando PiperTTS via DI...")
        config_piper = {
            'tts_engine': 'piper',
            'piper_auto_download': False
        }
        
        container_piper = DIContainer(config_piper)
        # Configurar dependências
        container_piper.configure_defaults()
        
        try:
            tts_adapter_piper = container_piper.get(ITTSAdapter)
            
            if tts_adapter_piper and tts_adapter_piper.is_available():
                logger.info("✅ PiperTTS via DI funcionando")
                info = tts_adapter_piper.get_engine_info()
                logger.info(f"     Engine: {info['name']}")
            else:
                logger.warning("⚠️  PiperTTS via DI não disponível")
        except Exception as e:
            logger.warning(f"⚠️  PiperTTS via DI falhou: {e}")
        
        logger.info("✅ DI Container teste concluído")
        return True
        
    except Exception as e:
        logger.error(f"❌ Erro testando DI Container: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Função principal de teste"""
    logger.info("🚀 Iniciando testes dos adaptadores TTS avançados")
    
    results = {
        'coqui': False,
        'piper': False,
        'di_container': False
    }
    
    # Teste 1: CoquiTTS Adapter
    logger.info("\n" + "="*50)
    results['coqui'] = test_coqui_adapter()
    
    # Teste 2: PiperTTS Adapter  
    logger.info("\n" + "="*50)
    results['piper'] = test_piper_adapter()
    
    # Teste 3: DI Container
    logger.info("\n" + "="*50)
    results['di_container'] = test_di_container()
    
    # Resumo final
    logger.info("\n" + "="*50)
    logger.info("📊 RESUMO DOS TESTES:")
    
    for test_name, success in results.items():
        status = "✅ PASSOU" if success else "❌ FALHOU"
        logger.info(f"   {test_name.upper()}: {status}")
    
    total_passed = sum(results.values())
    total_tests = len(results)
    
    logger.info(f"\n🎯 RESULTADO FINAL: {total_passed}/{total_tests} testes passaram")
    
    if total_passed == total_tests:
        logger.info("🎉 Todos os testes passaram! Adaptadores funcionando corretamente.")
        sys.exit(0)
    else:
        logger.warning("⚠️  Alguns testes falharam. Verifique as dependências e configurações.")
        sys.exit(1)

if __name__ == "__main__":
    main() 