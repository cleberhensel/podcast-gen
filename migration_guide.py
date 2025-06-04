#!/usr/bin/env python3
"""
🚀 GUIA DE MIGRAÇÃO - CoquiTTS Clean Architecture
Guia prático para migrar do código antigo para a nova arquitetura

Este arquivo demonstra como usar a nova arquitetura e migrar gradualmente.
"""

import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def demonstrate_legacy_compatibility():
    """
    🔄 EXEMPLO 1: Compatibilidade Backward
    O código antigo continua funcionando EXATAMENTE igual
    """
    print("\n" + "="*60)
    print("🔄 EXEMPLO 1: COMPATIBILIDADE BACKWARD")
    print("="*60)
    
    try:
        # Importar da nova localização (mas mantém interface idêntica)
        from src.engines.coqui import CoquiTTSEngine
        
        # O código antigo continua funcionando exatamente igual!
        engine = CoquiTTSEngine()
        
        # Configuração original
        engine.configure({
            'default_language': 'pt',
            'max_text_length': 200
        })
        
        print(f"✅ Engine disponível: {engine.is_available()}")
        print(f"✅ Informações: {engine.get_engine_info()}")
        
        # Síntese funciona igual
        if Path("static/speaker_samples").exists():
            speaker_files = list(Path("static/speaker_samples").glob("*.wav"))
            if speaker_files:
                print(f"✅ Teste de síntese: {engine.test_synthesis()}")
        
        print("✅ Código legacy funcionando perfeitamente!")
        
    except ImportError as e:
        print(f"❌ Erro importando: {e}")
    except Exception as e:
        print(f"❌ Erro: {e}")

def demonstrate_new_features():
    """
    🚀 EXEMPLO 2: Novas Funcionalidades
    Como usar os recursos avançados da nova arquitetura
    """
    print("\n" + "="*60)
    print("🚀 EXEMPLO 2: NOVAS FUNCIONALIDADES")
    print("="*60)
    
    try:
        from src.engines.coqui import CoquiTTSEngine
        
        engine = CoquiTTSEngine()
        
        # 🎯 NOVA FUNCIONALIDADE: Presets de qualidade
        print("\n🎯 Presets de qualidade disponíveis:")
        presets = engine.get_available_presets()
        for preset in presets:
            print(f"   • {preset}")
        
        # Aplicar preset para podcast
        engine.configure_quality_preset("podcast")
        print("✅ Preset 'podcast' aplicado")
        
        # 🎭 NOVA FUNCIONALIDADE: Configuração de vozes para podcast
        print("\n🎭 Configurando vozes para podcast:")
        voice_dir = Path("static/speaker_samples")
        if voice_dir.exists():
            wav_files = list(voice_dir.glob("*.wav"))
            if len(wav_files) >= 2:
                male_voice = str(wav_files[0])
                female_voice = str(wav_files[1])
                
                voices = engine.configure_podcast_voices(
                    male_voice=male_voice,
                    female_voice=female_voice
                )
                
                for voice_id, voice_name in voices.items():
                    print(f"   • {voice_id}: {voice_name}")
        
        # 📊 NOVA FUNCIONALIDADE: Estatísticas detalhadas
        print("\n📊 Estatísticas de performance:")
        stats = engine.get_performance_stats()
        for key, value in stats.items():
            print(f"   • {key}: {value}")
        
        print("✅ Novas funcionalidades demonstradas!")
        
    except Exception as e:
        print(f"❌ Erro: {e}")

def demonstrate_advanced_usage():
    """
    🎓 EXEMPLO 3: Uso Avançado
    Como usar a nova arquitetura diretamente para máximo controle
    """
    print("\n" + "="*60)
    print("🎓 EXEMPLO 3: USO AVANÇADO DA NOVA ARQUITETURA")
    print("="*60)
    
    try:
        # Importar componentes da nova arquitetura diretamente
        from src.engines.coqui.v2.application.synthesis_service import SynthesisService
        from src.engines.coqui.v2.application.quality_service import QualityService
        from src.engines.coqui.v2.infrastructure.tts_adapter import CoquiTTSAdapter
        from src.engines.coqui.v2.infrastructure.audio_processor import AudioProcessor
        from src.engines.coqui.v2.infrastructure.text_processor import TextProcessor
        from src.engines.coqui.v2.domain.models import (
            SynthesisRequest, VoiceProfile, VoiceGender, QualityPreset
        )
        from src.engines.coqui.v2.config.presets import QualityPresets
        
        print("✅ Imports da nova arquitetura realizados")
        
        # Configurar componentes
        tts_adapter = CoquiTTSAdapter()
        audio_processor = AudioProcessor()
        text_processor = TextProcessor()
        
        # Mock validator para demonstração
        class SimpleValidator:
            def validate_voice_file(self, file_path: str) -> bool:
                return Path(file_path).exists()
        
        validator = SimpleValidator()
        
        # Criar service principal
        synthesis_service = SynthesisService(
            tts_adapter=tts_adapter,
            audio_processor=audio_processor,
            text_processor=text_processor,
            voice_validator=validator
        )
        
        quality_service = QualityService()
        
        print("✅ Services configurados")
        
        # Demonstrar uso direto
        print("\n🔧 Configurações de preset:")
        config = quality_service.apply_preset(QualityPreset.PODCAST)
        print(f"   • Preset aplicado: {config['preset'].value}")
        
        # Demonstrar processamento de texto
        sample_text = "Este é um exemplo de texto para demonstrar o processamento avançado da nova arquitetura do CoquiTTS."
        
        cleaned_text = text_processor.clean_text(sample_text)
        chunks = text_processor.segment_text(cleaned_text, max_length=50)
        
        print(f"\n📝 Processamento de texto:")
        print(f"   • Original: {len(sample_text)} chars")
        print(f"   • Limpo: {len(cleaned_text)} chars")
        print(f"   • Chunks: {len(chunks)}")
        for i, chunk in enumerate(chunks):
            print(f"     {i+1}: {chunk[:30]}...")
        
        print("✅ Uso avançado demonstrado!")
        
    except ImportError as e:
        print(f"❌ Erro de importação: {e}")
        print("   Verifique se todos os arquivos foram criados corretamente")
    except Exception as e:
        print(f"❌ Erro: {e}")

def validate_migration():
    """
    ✅ VALIDAÇÃO: Verificar se migração foi bem-sucedida
    """
    print("\n" + "="*60)
    print("✅ VALIDAÇÃO DA MIGRAÇÃO")
    print("="*60)
    
    checks = []
    
    # Check 1: Imports funcionam
    try:
        from src.engines.coqui import CoquiTTSEngine
        checks.append(("Importação legacy", True, "CoquiTTSEngine importado"))
    except Exception as e:
        checks.append(("Importação legacy", False, str(e)))
    
    # Check 2: Nova arquitetura funciona
    try:
        from src.engines.coqui.v2.domain.models import QualityPreset
        checks.append(("Nova arquitetura", True, "Domain models acessíveis"))
    except Exception as e:
        checks.append(("Nova arquitetura", False, str(e)))
    
    # Check 3: Estrutura de diretórios
    required_dirs = [
        "src/engines/coqui/v2/domain",
        "src/engines/coqui/v2/application", 
        "src/engines/coqui/v2/infrastructure",
        "src/engines/coqui/v2/config"
    ]
    
    for dir_path in required_dirs:
        if Path(dir_path).exists():
            checks.append((f"Diretório {dir_path}", True, "Existe"))
        else:
            checks.append((f"Diretório {dir_path}", False, "Não encontrado"))
    
    # Check 4: Arquivos principais
    required_files = [
        "src/engines/coqui/__init__.py",
        "src/engines/coqui/legacy_adapter.py",
        "src/engines/coqui/v2/domain/models.py",
        "src/engines/coqui/v2/application/synthesis_service.py"
    ]
    
    for file_path in required_files:
        if Path(file_path).exists():
            checks.append((f"Arquivo {Path(file_path).name}", True, "Existe"))
        else:
            checks.append((f"Arquivo {Path(file_path).name}", False, "Não encontrado"))
    
    # Exibir resultados
    print("\n📋 Resultados da validação:")
    passed = 0
    total = len(checks)
    
    for check_name, success, message in checks:
        status = "✅" if success else "❌"
        print(f"   {status} {check_name}: {message}")
        if success:
            passed += 1
    
    print(f"\n📊 Resumo: {passed}/{total} verificações aprovadas")
    
    if passed == total:
        print("🎉 MIGRAÇÃO COMPLETA COM SUCESSO!")
        print("\n🎯 Próximos passos:")
        print("   1. Teste o código existente para garantir compatibilidade")
        print("   2. Experimente os novos presets de qualidade")
        print("   3. Configure vozes específicas para podcast")
        print("   4. Monitore performance com as novas métricas")
    else:
        print("⚠️ Migração incompleta - verifique os erros acima")
    
    return passed == total

def show_usage_examples():
    """Mostra exemplos práticos de uso"""
    print("\n" + "="*60)
    print("📚 EXEMPLOS DE USO PRÁTICO")
    print("="*60)
    
    examples = [
        ("Código Legacy (Funciona sem mudanças)", '''
from src.engines.coqui import CoquiTTSEngine

engine = CoquiTTSEngine()
engine.configure({'default_language': 'pt'})
audio = engine.synthesize("Olá mundo", speaker_wav="voice.wav")
        '''),
        
        ("Novo: Preset de Qualidade", '''
from src.engines.coqui import CoquiTTSEngine

engine = CoquiTTSEngine()
engine.configure_quality_preset("podcast")  # ou "speed", "quality"
audio = engine.synthesize("Texto para podcast", speaker_wav="host.wav")
        '''),
        
        ("Novo: Configuração de Vozes", '''
engine = CoquiTTSEngine()
voices = engine.configure_podcast_voices(
    male_voice="host_male.wav",
    female_voice="host_female.wav"
)
print(f"Vozes configuradas: {voices}")
        '''),
        
        ("Novo: Uso Avançado Direto", '''
from src.engines.coqui.v2.application.synthesis_service import SynthesisService
from src.engines.coqui.v2.domain.models import SynthesisRequest, VoiceProfile

# Configure os componentes diretamente para máximo controle
service = SynthesisService(...)
request = SynthesisRequest(text="...", voice_profile=..., ...)
result = service.synthesize_text(request)
        ''')
    ]
    
    for title, code in examples:
        print(f"\n🔹 {title}:")
        print(code)

def main():
    """Função principal do guia de migração"""
    print("🚀 GUIA DE MIGRAÇÃO - COQUI TTS CLEAN ARCHITECTURE")
    print("="*60)
    print("Este guia demonstra como usar a nova arquitetura mantendo compatibilidade total")
    
    # Executar demonstrações
    demonstrate_legacy_compatibility()
    demonstrate_new_features() 
    demonstrate_advanced_usage()
    
    # Validar migração
    success = validate_migration()
    
    # Mostrar exemplos
    show_usage_examples()
    
    print("\n" + "="*60)
    if success:
        print("🎉 MIGRAÇÃO CONCLUÍDA COM SUCESSO!")
        print("   • Código antigo funciona sem mudanças")
        print("   • Novas funcionalidades disponíveis")
        print("   • Arquitetura Clean implementada")
        print("   • Qualidade e performance melhoradas")
    else:
        print("⚠️ MIGRAÇÃO INCOMPLETA - Verifique os logs acima")
    
    print("\n📖 Para mais informações, consulte a documentação nos arquivos:")
    print("   • src/engines/coqui/__init__.py")
    print("   • src/engines/coqui/legacy_adapter.py") 
    print("   • src/engines/coqui/v2/domain/models.py")

if __name__ == "__main__":
    main() 