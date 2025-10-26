#!/usr/bin/env python3
"""
🎙️ PODCAST CLEAN ARCHITECTURE DEMO
Demonstração da nova arquitetura Clean Architecture para geração de podcasts

Este script demonstra:
- Dependency Injection Container configurado
- Domain Models ricos
- Application Services orquestrando casos de uso
- Infrastructure Adapters desacoplados
- Monitoring e Event Publishing
- Comparação com arquitetura legacy
"""

import asyncio
import logging
import time
from pathlib import Path
from typing import Dict, Any, List

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Imports da nova arquitetura
from src.config.di_container import DIContainer
from src.domain.models.podcast import Podcast, PodcastMetadata
from src.domain.models.character import Character, VoiceCharacteristics
from src.domain.models.dialogue import Dialogue
from src.domain.models.audio import AudioConfig, QualityPreset, AudioFormat
from src.application.services.podcast_generation_service import PodcastGenerationService
from src.domain.exceptions import PodcastError, SynthesisError

# Import do adaptador legacy para comparação
from src.infrastructure.adapters.legacy_podcast_generator_adapter import LegacyPodcastGeneratorAdapter


class CleanArchitectureDemo:
    """Demonstração da Clean Architecture"""
    
    def __init__(self):
        self.output_dir = Path("output/clean_architecture_demo")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Inicializar DI Container
        self.container = DIContainer()
        
        # Configurar dependências
        self._setup_dependencies()
        
        logger.info("🎙️ Clean Architecture Demo inicializado")
    
    def _setup_dependencies(self):
        """Configura todas as dependências no container"""
        try:
            # Configurar cache, monitoring, events
            self.container.configure_cache(
                cache_dir="cache/demo",
                max_cache_size_mb=500,
                default_ttl=3600  # 1 hora
            )
            
            self.container.configure_monitoring(enabled=True)
            self.container.configure_events(
                enabled=True,
                enable_colors=True,
                min_severity="info"
            )
            
            # Configurar TTS
            self.container.configure_tts(
                engine="coqui",
                model_name="tts_models/pt/cv/vits",
                device="auto"
            )
            
            logger.info("✅ Dependências configuradas com sucesso")
            
        except Exception as e:
            logger.error(f"❌ Erro configurando dependências: {e}")
            raise
    
    def create_sample_podcast(self) -> Podcast:
        """Cria podcast de exemplo para demonstração"""
        
        # Criar personagens com características de voz
        host = Character(
            id="host",
            name="Ana Silva",
            description="Apresentadora principal especializada em tecnologia",
            voice_characteristics=VoiceCharacteristics(
                pitch=0.0,
                speed=1.0,
                energy=0.8,
                emotion="confident"
            )
        )
        
        guest = Character(
            id="guest",
            name="Dr. Carlos Santos",
            description="Especialista em inteligência artificial",
            voice_characteristics=VoiceCharacteristics(
                pitch=-0.2,
                speed=0.9,
                energy=0.6,
                emotion="thoughtful"
            )
        )
        
        # Criar diálogos
        dialogues = [
            Dialogue(
                character_id="host",
                text="Olá pessoal! Bem-vindos ao TechTalk, o podcast que explora as últimas tendências em tecnologia. Eu sou Ana Silva e hoje temos um convidado muito especial.",
                sequence=1
            ),
            Dialogue(
                character_id="guest",
                text="Olá Ana, muito obrigado pelo convite. É um prazer estar aqui para falar sobre inteligência artificial.",
                sequence=2
            ),
            Dialogue(
                character_id="host",
                text="Dr. Carlos, você poderia explicar para nossos ouvintes como a inteligência artificial está transformando nossa sociedade?",
                sequence=3
            ),
            Dialogue(
                character_id="guest",
                text="Certamente! A IA está revolucionando desde a medicina, com diagnósticos mais precisos, até a educação personalizada. É uma transformação sem precedentes.",
                sequence=4
            ),
            Dialogue(
                character_id="host",
                text="Fascinante! E quais são os principais desafios éticos que devemos considerar?",
                sequence=5
            ),
            Dialogue(
                character_id="guest",
                text="Excelente pergunta. Privacidade, transparência algorítmica e equidade são questões fundamentais que precisamos abordar responsavelmente.",
                sequence=6
            ),
            Dialogue(
                character_id="host",
                text="Muito obrigada Dr. Carlos por compartilhar seus conhecimentos. Pessoal, não percam nosso próximo episódio!",
                sequence=7
            )
        ]
        
        # Configuração de áudio de alta qualidade
        audio_config = AudioConfig(
            sample_rate=22050,
            format=AudioFormat.WAV,
            quality=QualityPreset.HIGH,
            enable_normalization=True,
            target_lufs=-16.0,
            max_peak=-1.0,
            chunk_pause=0.8
        )
        
        # Metadados do podcast
        metadata = PodcastMetadata(
            title="TechTalk - Inteligência Artificial",
            description="Episódio sobre IA com Dr. Carlos Santos",
            author="Ana Silva",
            duration_estimate=45.0,
            language="pt-BR",
            tags=["tecnologia", "ia", "futuro"],
            creation_date=time.time()
        )
        
        # Criar podcast
        podcast = Podcast(
            id="demo_podcast_001",
            metadata=metadata,
            characters=[host, guest],
            dialogues=dialogues,
            audio_config=audio_config
        )
        
        return podcast
    
    def progress_callback(self, stage: str, percentage: float, message: str):
        """Callback para acompanhar progresso"""
        bar_length = 30
        filled_length = int(bar_length * percentage // 100)
        bar = '█' * filled_length + '-' * (bar_length - filled_length)
        
        print(f"\r🎙️ [{bar}] {percentage:6.1f}% | {stage.upper()}: {message}", end='', flush=True)
        
        if percentage >= 100:
            print()  # Nova linha no final
    
    async def run_clean_architecture_demo(self):
        """Executa demonstração da Clean Architecture"""
        
        print("\n" + "="*70)
        print("🏗️  DEMONSTRAÇÃO CLEAN ARCHITECTURE")
        print("="*70)
        
        try:
            # 1. Criar podcast de exemplo
            print("\n📝 Criando podcast de exemplo...")
            podcast = self.create_sample_podcast()
            print(f"✅ Podcast criado: '{podcast.metadata.title}'")
            print(f"   📊 {len(podcast.dialogues)} diálogos, {len(podcast.characters)} personagens")
            
            # 2. Obter serviço de geração via DI
            print("\n🔧 Obtendo serviços via Dependency Injection...")
            podcast_service = self.container.get_podcast_generation_service()
            print("✅ PodcastGenerationService obtido")
            
            # 3. Exibir informações dos serviços
            print("\n📋 Informações dos serviços configurados:")
            
            # TTS Service
            tts_adapter = self.container.get_tts_adapter()
            tts_info = tts_adapter.get_adapter_info()
            print(f"   🗣️  TTS: {tts_info['name']} (device: {tts_info['device']})")
            
            # Cache
            cache_manager = self.container.get_cache_manager()
            cache_stats = cache_manager.get_statistics()
            print(f"   💾 Cache: {cache_stats['name']} ({cache_stats['configuration']['max_size_mb']}MB)")
            
            # Monitoring
            performance_monitor = self.container.get_performance_monitor()
            monitor_stats = performance_monitor.get_statistics()
            print(f"   📊 Monitor: {monitor_stats['name']} (ativo: {monitor_stats['enabled']})")
            
            # 4. Gerar podcast
            print("\n🎬 Iniciando geração do podcast...")
            start_time = time.time()
            
            result = podcast_service.generate_podcast(
                podcast=podcast,
                progress_callback=self.progress_callback
            )
            
            generation_time = time.time() - start_time
            
            # 5. Analisar resultados
            print(f"\n📊 Resultados da geração:")
            if result.success:
                print(f"✅ Sucesso! Arquivo: {result.output_path}")
                print(f"   ⏱️  Tempo de geração: {generation_time:.2f}s")
                print(f"   🎵 Duração do áudio: {result.total_duration:.2f}s")
                print(f"   📁 Tamanho: {result.output_path.stat().st_size / 1024 / 1024:.1f}MB")
            else:
                print(f"❌ Falha na geração:")
                for error in result.errors:
                    print(f"   • {error}")
            
            # 6. Estatísticas detalhadas
            print("\n📈 Estatísticas de performance:")
            
            # Performance Monitor
            perf_report = performance_monitor.get_performance_report()
            print(f"   🚀 Operações totais: {perf_report['global_stats']['total_operations']}")
            print(f"   ⚡ Taxa de erro: {perf_report['global_stats']['error_rate_percent']:.1f}%")
            
            if perf_report['top_operations_by_time']:
                slowest = perf_report['top_operations_by_time'][0]
                print(f"   🐌 Operação mais lenta: {slowest['name']} ({slowest['average_time']:.3f}s)")
            
            # Cache
            cache_stats = cache_manager.get_statistics()
            if cache_stats['statistics']['hits'] + cache_stats['statistics']['misses'] > 0:
                hit_rate = cache_stats['statistics']['hit_rate_percent']
                print(f"   💾 Cache hit rate: {hit_rate:.1f}%")
            
            # Event Publisher
            event_publisher = self.container.get_event_publisher()
            event_stats = event_publisher.get_statistics()
            print(f"   📢 Eventos publicados: {event_stats['statistics']['total_events']}")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Erro na demonstração: {e}")
            raise
    
    async def run_legacy_comparison(self):
        """Executa comparação com arquitetura legacy"""
        
        print("\n" + "="*70)
        print("🔄 COMPARAÇÃO COM ARQUITETURA LEGACY")
        print("="*70)
        
        try:
            # Criar mesmo podcast para comparação justa
            podcast = self.create_sample_podcast()
            
            print("\n📝 Testando arquitetura legacy...")
            
            # Usar adapter legacy
            legacy_adapter = LegacyPodcastGeneratorAdapter()
            
            start_time = time.time()
            legacy_result = legacy_adapter.generate_podcast_legacy_compatible(
                title=podcast.metadata.title,
                characters=[
                    {
                        'name': char.name,
                        'voice_sample': None,  # Usar voz padrão
                        'characteristics': char.voice_characteristics.__dict__
                    }
                    for char in podcast.characters
                ],
                dialogues=[
                    {
                        'character': dialogue.character_id,
                        'text': dialogue.text,
                        'sequence': dialogue.sequence
                    }
                    for dialogue in podcast.dialogues
                ],
                output_path=self.output_dir / "legacy_output.wav"
            )
            legacy_time = time.time() - start_time
            
            print(f"\n📊 Comparação de resultados:")
            print(f"   🆕 Clean Architecture: {'✅' if hasattr(self, '_clean_result') and self._clean_result.success else '❌'}")
            print(f"   🕰️  Legacy: {'✅' if legacy_result['success'] else '❌'}")
            
            if hasattr(self, '_clean_result') and self._clean_result.success and legacy_result['success']:
                print(f"\n⏱️  Comparação de performance:")
                clean_time = getattr(self, '_clean_generation_time', 0)
                print(f"   🆕 Clean Architecture: {clean_time:.2f}s")
                print(f"   🕰️  Legacy: {legacy_time:.2f}s")
                print(f"   📈 Diferença: {abs(clean_time - legacy_time):.2f}s")
                
                # Comparar qualidade se ambos arquivos existem
                clean_path = self._clean_result.output_path
                legacy_path = legacy_result.get('output_path')
                
                if clean_path and clean_path.exists() and legacy_path and legacy_path.exists():
                    clean_size = clean_path.stat().st_size
                    legacy_size = legacy_path.stat().st_size
                    
                    print(f"\n📁 Comparação de arquivo:")
                    print(f"   🆕 Clean Architecture: {clean_size / 1024 / 1024:.1f}MB")
                    print(f"   🕰️  Legacy: {legacy_size / 1024 / 1024:.1f}MB")
            
        except Exception as e:
            logger.error(f"❌ Erro na comparação legacy: {e}")
    
    async def run_architecture_showcase(self):
        """Mostra benefícios da Clean Architecture"""
        
        print("\n" + "="*70)
        print("🏆 BENEFÍCIOS DA CLEAN ARCHITECTURE")
        print("="*70)
        
        benefits = [
            {
                "title": "🧪 Testabilidade",
                "description": "Todos os componentes são testáveis independentemente",
                "example": "SynthesisService pode ser testado com mocks"
            },
            {
                "title": "🔄 Flexibilidade",
                "description": "Engines TTS podem ser trocadas sem afetar business logic",
                "example": "CoquiTTS → ElevenLabs → Azure TTS"
            },
            {
                "title": "📦 Modularidade",
                "description": "Cada camada tem responsabilidade bem definida",
                "example": "Domain → Application → Infrastructure"
            },
            {
                "title": "🔧 Manutenibilidade",
                "description": "Mudanças são isoladas e de baixo impacto",
                "example": "Adicionar novo cache não afeta síntese"
            },
            {
                "title": "📊 Observabilidade",
                "description": "Monitoring e events integrados nativamente",
                "example": "Performance, cache hit rate, error tracking"
            },
            {
                "title": "⚡ Performance",
                "description": "Cache inteligente e processamento otimizado",
                "example": "TTL configurável, eviction strategies"
            }
        ]
        
        for benefit in benefits:
            print(f"\n{benefit['title']}")
            print(f"   💡 {benefit['description']}")
            print(f"   📝 Exemplo: {benefit['example']}")
        
        print(f"\n🎯 Resultado: Código mais limpo, testável e manutenível!")


async def main():
    """Função principal"""
    
    print("🎙️ PODCAST CLEAN ARCHITECTURE - DEMONSTRAÇÃO COMPLETA")
    print("="*70)
    
    try:
        # Inicializar demo
        demo = CleanArchitectureDemo()
        
        # 1. Executar demonstração da Clean Architecture
        clean_result = await demo.run_clean_architecture_demo()
        demo._clean_result = clean_result
        demo._clean_generation_time = getattr(clean_result, 'generation_time', 0)
        
        # 2. Executar comparação com legacy
        await demo.run_legacy_comparison()
        
        # 3. Mostrar benefícios da arquitetura
        await demo.run_architecture_showcase()
        
        print("\n" + "="*70)
        print("✅ DEMONSTRAÇÃO CONCLUÍDA COM SUCESSO!")
        print("="*70)
        
        print(f"\n📁 Arquivos gerados em: {demo.output_dir}")
        print(f"📖 Verifique os logs para detalhes técnicos")
        print(f"🎵 Reproduza os áudios gerados para comparar qualidade")
        
    except KeyboardInterrupt:
        print("\n\n⚠️ Demonstração interrompida pelo usuário")
    except Exception as e:
        logger.error(f"❌ Erro fatal: {e}")
        raise


if __name__ == "__main__":
    # Executar demonstração
    asyncio.run(main()) 