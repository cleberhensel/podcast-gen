#!/usr/bin/env python3
"""
🔄 MIGRATION COMPARISON SCRIPT
Script para comparar arquitetura legacy vs Clean Architecture

Este script ajuda a:
- Comparar performance entre as duas arquiteturas
- Validar qualidade dos resultados
- Demonstrar melhorias na nova arquitetura
- Facilitar migração gradual
"""

import asyncio
import logging
import time
import json
from pathlib import Path
from typing import Dict, Any, List, Tuple
from dataclasses import dataclass
import statistics

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Imports para legacy
from podcast_generator import PodcastGenerator
from generate_podcast import generate_podcast_with_config

# Imports para Clean Architecture
from src.config.di_container import DIContainer
from src.domain.models.podcast import Podcast, PodcastMetadata
from src.domain.models.character import Character, VoiceCharacteristics
from src.domain.models.dialogue import Dialogue
from src.domain.models.audio import AudioConfig, QualityPreset, AudioFormat
from src.application.services.podcast_generation_service import PodcastGenerationService


@dataclass
class ComparisonResult:
    """Resultado da comparação entre arquiteturas"""
    legacy_time: float
    clean_time: float
    legacy_success: bool
    clean_success: bool
    legacy_file_size: int
    clean_file_size: int
    legacy_errors: List[str]
    clean_errors: List[str]
    quality_score_legacy: float
    quality_score_clean: float
    
    def get_performance_improvement(self) -> float:
        """Calcula melhoria de performance (%)"""
        if self.legacy_time == 0:
            return 0.0
        return ((self.legacy_time - self.clean_time) / self.legacy_time) * 100
    
    def get_quality_improvement(self) -> float:
        """Calcula melhoria de qualidade (%)"""
        if self.quality_score_legacy == 0:
            return 0.0
        return ((self.quality_score_clean - self.quality_score_legacy) / self.quality_score_legacy) * 100


class MigrationComparison:
    """Classe para comparar arquiteturas legacy vs Clean Architecture"""
    
    def __init__(self):
        self.output_dir = Path("output/migration_comparison")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Configurar Clean Architecture
        self.container = DIContainer()
        self._setup_clean_architecture()
        
        logger.info("🔄 Migration Comparison inicializado")
    
    def _setup_clean_architecture(self):
        """Configura Clean Architecture para comparação"""
        try:
            # Configurar dependências
            self.container.configure_cache(
                cache_dir="cache/comparison",
                max_cache_size_mb=100,
                default_ttl=1800  # 30 minutos
            )
            
            self.container.configure_monitoring(enabled=True)
            self.container.configure_events(enabled=True)
            
            self.container.configure_tts(
                engine="coqui",
                model_name="tts_models/pt/cv/vits",
                device="auto"
            )
            
            # Configurar dependências padrão
            self.container.configure_defaults()
            
            logger.info("✅ Clean Architecture configurada")
            
        except Exception as e:
            logger.error(f"❌ Erro configurando Clean Architecture: {e}")
            raise
    
    def create_test_scenarios(self) -> List[Dict[str, Any]]:
        """Cria cenários de teste para comparação"""
        scenarios = [
            {
                "name": "Podcast Simples",
                "description": "Podcast curto com 2 personagens e 4 diálogos",
                "characters": [
                    {"name": "Ana", "voice": "speaker_1"},
                    {"name": "João", "voice": "speaker_2"}
                ],
                "dialogues": [
                    {"character": "Ana", "text": "Olá pessoal, bem-vindos ao nosso podcast!"},
                    {"character": "João", "text": "Oi Ana! É um prazer estar aqui hoje."},
                    {"character": "Ana", "text": "Vamos falar sobre tecnologia e inovação."},
                    {"character": "João", "text": "Excelente tema! Vamos começar nossa conversa."}
                ]
            },
            {
                "name": "Podcast Médio",
                "description": "Podcast médio com 3 personagens e 8 diálogos",
                "characters": [
                    {"name": "Apresentador", "voice": "speaker_1"},
                    {"name": "Especialista", "voice": "speaker_2"},
                    {"name": "Convidado", "voice": "speaker_3"}
                ],
                "dialogues": [
                    {"character": "Apresentador", "text": "Bem-vindos ao TechTalk! Hoje temos dois especialistas conosco."},
                    {"character": "Especialista", "text": "Obrigado pelo convite. Vamos falar sobre inteligência artificial."},
                    {"character": "Convidado", "text": "É um prazer participar desta discussão importante."},
                    {"character": "Apresentador", "text": "Como a IA está transformando nossa sociedade atual?"},
                    {"character": "Especialista", "text": "A transformação é profunda, afetando desde a medicina até a educação."},
                    {"character": "Convidado", "text": "Concordo. Vejo aplicações revolucionárias em minha área de trabalho."},
                    {"character": "Apresentador", "text": "Quais são os principais desafios éticos que enfrentamos?"},
                    {"character": "Especialista", "text": "Privacidade, transparência e equidade são questões fundamentais."}
                ]
            },
            {
                "name": "Podcast Complexo",
                "description": "Podcast longo com múltiplos personagens e textos complexos",
                "characters": [
                    {"name": "Host", "voice": "speaker_1"},
                    {"name": "Expert1", "voice": "speaker_2"},
                    {"name": "Expert2", "voice": "speaker_3"},
                    {"name": "Moderador", "voice": "speaker_4"}
                ],
                "dialogues": [
                    {"character": "Host", "text": "Bem-vindos ao Deep Dive Tech, o podcast que explora as fronteiras da tecnologia moderna com análises aprofundadas e discussões técnicas."},
                    {"character": "Expert1", "text": "Hoje vamos discutir machine learning, redes neurais profundas e o impacto da computação quântica nos algoritmos de otimização."},
                    {"character": "Expert2", "text": "A convergência entre quantum computing e artificial intelligence representa um paradigma completamente novo para processamento de informações."},
                    {"character": "Moderador", "text": "Vamos estruturar nossa discussão em três segmentos: fundamentos teóricos, aplicações práticas e implicações futuras para a sociedade."},
                    {"character": "Expert1", "text": "Os algoritmos de gradient descent em redes neurais profundas enfrentam limitações computacionais que poderiam ser superadas com processamento quântico."},
                    {"character": "Expert2", "text": "Exatamente! A superposição quântica permite explorar múltiplos caminhos de otimização simultaneamente, acelerando exponencialmente o treinamento."},
                    {"character": "Host", "text": "Como essas tecnologias podem transformar setores como healthcare, finance e autonomous systems nos próximos anos?"},
                    {"character": "Moderador", "text": "É crucial considerar também os aspectos éticos, regulatórios e socioeconômicos dessa transformação tecnológica acelerada."}
                ]
            }
        ]
        
        return scenarios
    
    async def run_legacy_test(self, scenario: Dict[str, Any]) -> Dict[str, Any]:
        """Executa teste com arquitetura legacy"""
        logger.info(f"🕰️ Testando scenario '{scenario['name']}' com arquitetura legacy...")
        
        start_time = time.time()
        
        try:
            # Configurar parâmetros legacy
            config = {
                'title': f"Test_{scenario['name']}",
                'output_file': self.output_dir / f"legacy_{scenario['name'].lower().replace(' ', '_')}.wav",
                'characters': scenario['characters'],
                'dialogues': scenario['dialogues'],
                'sample_rate': 22050,
                'quality': 'medium'
            }
            
            # Executar geração legacy
            result = generate_podcast_with_config(config)
            
            generation_time = time.time() - start_time
            
            # Analisar resultado
            success = result.get('success', False)
            errors = result.get('errors', [])
            
            file_size = 0
            quality_score = 0.0
            
            if success and config['output_file'].exists():
                file_size = config['output_file'].stat().st_size
                quality_score = self._estimate_audio_quality(config['output_file'])
            
            return {
                'success': success,
                'time': generation_time,
                'file_size': file_size,
                'errors': errors,
                'quality_score': quality_score,
                'output_path': config['output_file']
            }
            
        except Exception as e:
            generation_time = time.time() - start_time
            logger.error(f"❌ Erro no teste legacy: {e}")
            
            return {
                'success': False,
                'time': generation_time,
                'file_size': 0,
                'errors': [str(e)],
                'quality_score': 0.0,
                'output_path': None
            }
    
    async def run_clean_architecture_test(self, scenario: Dict[str, Any]) -> Dict[str, Any]:
        """Executa teste com Clean Architecture"""
        logger.info(f"🏗️ Testando scenario '{scenario['name']}' com Clean Architecture...")
        
        start_time = time.time()
        
        try:
            # Criar podcast usando domain models
            podcast = self._create_podcast_from_scenario(scenario)
            
            # Obter serviço via DI
            podcast_service = self.container.get_podcast_generation_service()
            
            # Executar geração
            result = podcast_service.generate_podcast(podcast)
            
            generation_time = time.time() - start_time
            
            # Analisar resultado
            success = result.success
            errors = result.errors
            
            file_size = 0
            quality_score = 0.0
            
            if success and result.output_path and result.output_path.exists():
                file_size = result.output_path.stat().st_size
                quality_score = self._estimate_audio_quality(result.output_path)
            
            return {
                'success': success,
                'time': generation_time,
                'file_size': file_size,
                'errors': errors,
                'quality_score': quality_score,
                'output_path': result.output_path
            }
            
        except Exception as e:
            generation_time = time.time() - start_time
            logger.error(f"❌ Erro no teste Clean Architecture: {e}")
            
            return {
                'success': False,
                'time': generation_time,
                'file_size': 0,
                'errors': [str(e)],
                'quality_score': 0.0,
                'output_path': None
            }
    
    def _create_podcast_from_scenario(self, scenario: Dict[str, Any]) -> Podcast:
        """Cria podcast usando domain models a partir de cenário"""
        
        # Criar personagens
        characters = []
        for i, char_data in enumerate(scenario['characters']):
            character = Character(
                id=f"char_{i+1}",
                name=char_data['name'],
                description=f"Personagem {char_data['name']}",
                voice_characteristics=VoiceCharacteristics(
                    pitch=0.0,
                    speed=1.0,
                    energy=0.7,
                    emotion="neutral"
                )
            )
            characters.append(character)
        
        # Criar diálogos
        dialogues = []
        for i, dialogue_data in enumerate(scenario['dialogues']):
            # Encontrar character_id pelo nome
            char_id = None
            for j, char in enumerate(scenario['characters']):
                if char['name'] == dialogue_data['character']:
                    char_id = f"char_{j+1}"
                    break
            
            if char_id:
                dialogue = Dialogue(
                    character_id=char_id,
                    text=dialogue_data['text'],
                    sequence=i+1
                )
                dialogues.append(dialogue)
        
        # Configuração de áudio
        audio_config = AudioConfig(
            sample_rate=22050,
            format=AudioFormat.WAV,
            quality=QualityPreset.MEDIUM,
            enable_normalization=True,
            target_lufs=-16.0,
            max_peak=-1.0,
            chunk_pause=0.5
        )
        
        # Metadados
        metadata = PodcastMetadata(
            title=f"Test_{scenario['name']}",
            description=scenario['description'],
            author="Migration Test",
            duration_estimate=30.0,
            language="pt-BR",
            tags=["test", "comparison"],
            creation_date=time.time()
        )
        
        # Criar podcast
        podcast = Podcast(
            id=f"test_{scenario['name'].lower().replace(' ', '_')}",
            metadata=metadata,
            characters=characters,
            dialogues=dialogues,
            audio_config=audio_config
        )
        
        return podcast
    
    def _estimate_audio_quality(self, file_path: Path) -> float:
        """Estima qualidade do áudio (0.0 - 1.0)"""
        try:
            if not file_path.exists():
                return 0.0
            
            # Análise básica baseada em tamanho e duração
            file_size = file_path.stat().st_size
            
            # Estimar qualidade baseada em métricas simples
            # (Em implementação real, usaria análise de áudio)
            if file_size > 1000000:  # > 1MB
                return 0.8
            elif file_size > 500000:  # > 500KB
                return 0.6
            elif file_size > 100000:  # > 100KB
                return 0.4
            else:
                return 0.2
            
        except Exception:
            return 0.0
    
    async def run_comparison_suite(self) -> List[ComparisonResult]:
        """Executa suite completa de comparação"""
        
        print("\n" + "="*80)
        print("🔄 SUITE DE COMPARAÇÃO: LEGACY vs CLEAN ARCHITECTURE")
        print("="*80)
        
        scenarios = self.create_test_scenarios()
        results = []
        
        for i, scenario in enumerate(scenarios, 1):
            print(f"\n📊 Cenário {i}/{len(scenarios)}: {scenario['name']}")
            print(f"   📝 {scenario['description']}")
            print(f"   👥 {len(scenario['characters'])} personagens")
            print(f"   💬 {len(scenario['dialogues'])} diálogos")
            
            # Executar testes em paralelo
            legacy_task = asyncio.create_task(self.run_legacy_test(scenario))
            clean_task = asyncio.create_task(self.run_clean_architecture_test(scenario))
            
            legacy_result, clean_result = await asyncio.gather(legacy_task, clean_task)
            
            # Criar resultado de comparação
            comparison = ComparisonResult(
                legacy_time=legacy_result['time'],
                clean_time=clean_result['time'],
                legacy_success=legacy_result['success'],
                clean_success=clean_result['success'],
                legacy_file_size=legacy_result['file_size'],
                clean_file_size=clean_result['file_size'],
                legacy_errors=legacy_result['errors'],
                clean_errors=clean_result['errors'],
                quality_score_legacy=legacy_result['quality_score'],
                quality_score_clean=clean_result['quality_score']
            )
            
            results.append(comparison)
            
            # Mostrar resultado individual
            self._print_scenario_results(scenario['name'], comparison)
        
        return results
    
    def _print_scenario_results(self, scenario_name: str, result: ComparisonResult):
        """Imprime resultados de um cenário"""
        print(f"\n   📊 Resultados - {scenario_name}:")
        
        # Status
        legacy_status = "✅" if result.legacy_success else "❌"
        clean_status = "✅" if result.clean_success else "❌"
        print(f"      Legacy: {legacy_status} | Clean Architecture: {clean_status}")
        
        # Performance
        if result.legacy_success and result.clean_success:
            perf_improvement = result.get_performance_improvement()
            print(f"      ⏱️  Tempo: Legacy {result.legacy_time:.2f}s | Clean {result.clean_time:.2f}s")
            print(f"      🚀 Melhoria: {perf_improvement:+.1f}%")
            
            # Tamanho de arquivo
            legacy_mb = result.legacy_file_size / 1024 / 1024
            clean_mb = result.clean_file_size / 1024 / 1024
            print(f"      📁 Tamanho: Legacy {legacy_mb:.1f}MB | Clean {clean_mb:.1f}MB")
            
            # Qualidade
            quality_improvement = result.get_quality_improvement()
            print(f"      🎵 Qualidade: Legacy {result.quality_score_legacy:.2f} | Clean {result.quality_score_clean:.2f}")
            print(f"      ⭐ Melhoria qualidade: {quality_improvement:+.1f}%")
        
        # Erros
        if result.legacy_errors:
            print(f"      ❌ Erros Legacy: {len(result.legacy_errors)}")
        if result.clean_errors:
            print(f"      ❌ Erros Clean: {len(result.clean_errors)}")
    
    def generate_comparison_report(self, results: List[ComparisonResult]) -> Dict[str, Any]:
        """Gera relatório detalhado de comparação"""
        
        successful_results = [r for r in results if r.legacy_success and r.clean_success]
        
        if not successful_results:
            return {"error": "Nenhum teste bem-sucedido para comparação"}
        
        # Estatísticas de performance
        performance_improvements = [r.get_performance_improvement() for r in successful_results]
        quality_improvements = [r.get_quality_improvement() for r in successful_results]
        
        legacy_times = [r.legacy_time for r in successful_results]
        clean_times = [r.clean_time for r in successful_results]
        
        report = {
            "summary": {
                "total_tests": len(results),
                "successful_tests": len(successful_results),
                "legacy_success_rate": sum(1 for r in results if r.legacy_success) / len(results) * 100,
                "clean_success_rate": sum(1 for r in results if r.clean_success) / len(results) * 100
            },
            "performance": {
                "average_legacy_time": statistics.mean(legacy_times),
                "average_clean_time": statistics.mean(clean_times),
                "average_improvement": statistics.mean(performance_improvements),
                "median_improvement": statistics.median(performance_improvements),
                "best_improvement": max(performance_improvements),
                "worst_improvement": min(performance_improvements)
            },
            "quality": {
                "average_quality_improvement": statistics.mean(quality_improvements),
                "median_quality_improvement": statistics.median(quality_improvements),
                "best_quality_improvement": max(quality_improvements),
                "worst_quality_improvement": min(quality_improvements)
            },
            "errors": {
                "total_legacy_errors": sum(len(r.legacy_errors) for r in results),
                "total_clean_errors": sum(len(r.clean_errors) for r in results),
                "error_reduction": 0  # Calcular redução de erros
            }
        }
        
        # Calcular redução de erros
        if report["errors"]["total_legacy_errors"] > 0:
            error_reduction = (
                (report["errors"]["total_legacy_errors"] - report["errors"]["total_clean_errors"]) /
                report["errors"]["total_legacy_errors"] * 100
            )
            report["errors"]["error_reduction"] = error_reduction
        
        return report
    
    def print_final_report(self, report: Dict[str, Any]):
        """Imprime relatório final formatado"""
        
        print("\n" + "="*80)
        print("📊 RELATÓRIO FINAL DE COMPARAÇÃO")
        print("="*80)
        
        if "error" in report:
            print(f"❌ {report['error']}")
            return
        
        summary = report["summary"]
        performance = report["performance"]
        quality = report["quality"]
        errors = report["errors"]
        
        print(f"\n📈 RESUMO GERAL:")
        print(f"   ✅ Testes realizados: {summary['total_tests']}")
        print(f"   🎯 Testes bem-sucedidos: {summary['successful_tests']}")
        print(f"   📊 Taxa sucesso Legacy: {summary['legacy_success_rate']:.1f}%")
        print(f"   📊 Taxa sucesso Clean: {summary['clean_success_rate']:.1f}%")
        
        print(f"\n⚡ PERFORMANCE:")
        print(f"   🕰️  Tempo médio Legacy: {performance['average_legacy_time']:.2f}s")
        print(f"   🏗️  Tempo médio Clean: {performance['average_clean_time']:.2f}s")
        print(f"   🚀 Melhoria média: {performance['average_improvement']:+.1f}%")
        print(f"   📊 Melhoria mediana: {performance['median_improvement']:+.1f}%")
        print(f"   🏆 Melhor melhoria: {performance['best_improvement']:+.1f}%")
        
        print(f"\n🎵 QUALIDADE:")
        print(f"   📊 Melhoria média: {quality['average_quality_improvement']:+.1f}%")
        print(f"   📈 Melhoria mediana: {quality['median_quality_improvement']:+.1f}%")
        print(f"   🏆 Melhor melhoria: {quality['best_quality_improvement']:+.1f}%")
        
        print(f"\n❌ ERROS:")
        print(f"   🕰️  Erros Legacy: {errors['total_legacy_errors']}")
        print(f"   🏗️  Erros Clean: {errors['total_clean_errors']}")
        print(f"   📉 Redução de erros: {errors['error_reduction']:+.1f}%")
        
        print(f"\n🎯 CONCLUSÃO:")
        if performance['average_improvement'] > 0:
            print(f"   ✅ Clean Architecture é {performance['average_improvement']:.1f}% mais rápida")
        else:
            print(f"   ⚠️  Legacy foi {abs(performance['average_improvement']):.1f}% mais rápida")
            
        if quality['average_quality_improvement'] > 0:
            print(f"   ✅ Clean Architecture tem {quality['average_quality_improvement']:.1f}% melhor qualidade")
        
        if errors['error_reduction'] > 0:
            print(f"   ✅ Clean Architecture reduziu erros em {errors['error_reduction']:.1f}%")
        
        print(f"\n💾 Arquivos de teste salvos em: {self.output_dir}")


async def main():
    """Função principal do script de comparação"""
    
    print("🔄 MIGRATION COMPARISON - LEGACY vs CLEAN ARCHITECTURE")
    print("="*80)
    
    try:
        # Inicializar comparação
        comparison = MigrationComparison()
        
        # Executar suite de comparação
        results = await comparison.run_comparison_suite()
        
        # Gerar relatório
        report = comparison.generate_comparison_report(results)
        
        # Salvar relatório em JSON
        report_file = comparison.output_dir / "comparison_report.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        # Imprimir relatório final
        comparison.print_final_report(report)
        
        print(f"\n📄 Relatório detalhado salvo em: {report_file}")
        
    except KeyboardInterrupt:
        print("\n\n⚠️ Comparação interrompida pelo usuário")
    except Exception as e:
        logger.error(f"❌ Erro fatal na comparação: {e}")
        raise


if __name__ == "__main__":
    # Executar comparação
    asyncio.run(main()) 