#!/usr/bin/env python3
"""
🎙️ DEMO PODCAST CLI - Clean Architecture
Demonstração do gerador de podcast usando Clean Architecture com adaptadores TTS avançados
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

def main():
    """Demo principal com CoquiTTS e PiperTTS avançados"""
    try:
        # Configuração para DI Container
        config = {
            # Engine TTS (coqui ou piper)
            'tts_engine': 'coqui',  # Altere para 'piper' para testar PiperTTS
            
            # Configurações CoquiTTS Avançado
            'enable_gpu': True,
            'model_cache_size': 2,
            'default_model': 'tts_models/pt/cv/vits',
            'synthesis_timeout': 30.0,
            'max_text_length': 500,
            
            # Configurações PiperTTS Avançado
            'piper_executable': None,  # Auto-detectar
            'piper_models_directory': None,  # Usar padrão ~/.local/share/piper-voices
            'piper_auto_download': True,
            'piper_cache_size': 5,
            'default_voices': ['pt_BR-faber-medium', 'en_US-lessac-medium'],
            
            # Configurações de áudio
            'audio_sample_rate': 22050,
            'audio_format': 'wav',
            'quality_preset': 'HIGH',
            
            # Outros
            'output_directory': 'output'
        }
        
        logger.info("🚀 Inicializando Demo Podcast CLI com adaptadores TTS avançados")
        
        # Criar container DI e serviços
        from src.config.di_container import DIContainer
        
        container = DIContainer(config)
        podcast_service = container.create_podcast_generation_service()
        
        # Mostrar informações do engine TTS
        from src.domain.interfaces.tts_port import ITTSAdapter
        tts_adapter = container.get(ITTSAdapter)
        engine_info = tts_adapter.get_engine_info()
        
        logger.info(f"🔌 Engine TTS: {engine_info['name']}")
        logger.info(f"   Versão: {engine_info['version']}")
        logger.info(f"   Idiomas: {', '.join(engine_info['supported_languages'])}")
        
        if 'device' in engine_info:
            logger.info(f"   Device: {engine_info['device']}")
        if 'available_voices' in engine_info:
            logger.info(f"   Vozes disponíveis: {engine_info['available_voices']}")
        
        # Testar síntese básica
        logger.info("🧪 Testando síntese básica...")
        test_result = tts_adapter.test_synthesis("Teste de síntese com adaptador avançado.")
        
        if test_result:
            logger.info("✅ Teste de síntese bem-sucedido!")
        else:
            logger.warning("⚠️  Teste de síntese falhou, mas continuando...")
        
        # Criar modelos de domínio
        from src.domain.models.character import Character, CharacterRole, VoiceStyle
        from src.domain.models.voice_profile import VoiceProfile, VoiceGender
        from src.domain.models.dialogue import Dialogue, DialogueType
        from src.domain.models.podcast import Podcast, PodcastMetadata
        from src.domain.models.audio import AudioConfig, QualityPreset, AudioFormat
        from src.domain.models.synthesis import SynthesisParams
        
        # Configuração de áudio avançada
        audio_config = AudioConfig(
            sample_rate=config['audio_sample_rate'],
            format=AudioFormat.WAV,
            quality=QualityPreset.HIGH,
            enable_noise_reduction=True,
            enable_normalization=True,
            target_lufs=-23.0,
            max_peak=-3.0
        )
        
        # Criar personagens com perfis de voz específicos para cada engine
        if config['tts_engine'] == 'coqui':
            # Configuração para CoquiTTS
            ana_voice = VoiceProfile(
                id="ana_coqui",
                name="Ana (CoquiTTS)",
                speaker_wav_path=Path("static/speaker_samples/ana_sample.wav"),
                language="pt-BR",
                gender=VoiceGender.FEMALE
            )
            
            carlos_voice = VoiceProfile(
                id="carlos_coqui", 
                name="Carlos (CoquiTTS)",
                speaker_wav_path=Path("static/speaker_samples/carlos_sample.wav"),
                language="pt-BR",
                gender=VoiceGender.MALE
            )
        else:
            # Configuração para PiperTTS
            ana_voice = VoiceProfile(
                id="ana_piper",
                name="Ana (PiperTTS)",
                speaker_wav_path=Path("dummy.wav"),  # PiperTTS não usa speaker samples
                language="pt-BR",
                gender=VoiceGender.FEMALE
            )
            
            carlos_voice = VoiceProfile(
                id="carlos_piper",
                name="Carlos (PiperTTS)", 
                speaker_wav_path=Path("dummy.wav"),
                language="pt-BR",
                gender=VoiceGender.MALE
            )
        
        # Criar personagens
        ana = Character(
            id="ana",
            name="Ana",
            role=CharacterRole.HOST,
            voice_profile=ana_voice,
            voice_style=VoiceStyle.CONVERSATIONAL,
            personality_traits=["enthusiastic", "knowledgeable", "friendly"]
        )
        
        carlos = Character(
            id="carlos",
            name="Carlos",
            role=CharacterRole.GUEST,
            voice_profile=carlos_voice, 
            voice_style=VoiceStyle.PROFESSIONAL,
            personality_traits=["analytical", "experienced", "thoughtful"]
        )
        
        # Parâmetros de síntese avançados
        synthesis_params = SynthesisParams(
            temperature=0.7,
            speed=1.0,
            enable_text_splitting=True,
            chunk_size=200,
            overlap_size=20
        )
        
        # Criar diálogos do podcast
        dialogues = [
            Dialogue(
                id="intro_001",
                character=ana,
                text="Olá e bem-vindos ao nosso podcast sobre tecnologia! Eu sou a Ana, e hoje vamos falar sobre inteligência artificial.",
                dialogue_type=DialogueType.INTRODUCTION,
                synthesis_params=synthesis_params
            ),
            Dialogue(
                id="guest_intro_001",
                character=carlos,
                text="Olá Ana! É um prazer estar aqui. Sou Carlos, especialista em IA e machine learning há mais de dez anos.",
                dialogue_type=DialogueType.CONVERSATION,
                synthesis_params=synthesis_params
            ),
            Dialogue(
                id="conversation_001", 
                character=ana,
                text="Carlos, conte-nos: qual é o maior impacto da IA na sociedade moderna?",
                dialogue_type=DialogueType.CONVERSATION,
                synthesis_params=synthesis_params
            ),
            Dialogue(
                id="conversation_002",
                character=carlos,
                text="Excelente pergunta, Ana. Acredito que o maior impacto está na democratização do conhecimento e na automação de tarefas repetitivas, liberando os humanos para atividades mais criativas.",
                dialogue_type=DialogueType.CONVERSATION,
                synthesis_params=synthesis_params
            ),
            Dialogue(
                id="outro_001",
                character=ana,
                text="Muito obrigada Carlos! Foi uma conversa fantástica. Pessoal, não percam o próximo episódio! Até a próxima!",
                dialogue_type=DialogueType.CONCLUSION,
                synthesis_params=synthesis_params
            )
        ]
        
        # Metadados do podcast
        metadata = PodcastMetadata(
            title="Demo TTS Avançado",
            description=f"Podcast gerado com {engine_info['name']} demonstrando funcionalidades avançadas",
            episode_number=1,
            season_number=1,
            duration_estimate=120,  # segundos
            tags=["tecnologia", "ia", "demo", config['tts_engine']],
            language="pt-BR"
        )
        
        # Criar podcast
        podcast = Podcast(
            id="demo_advanced_tts",
            metadata=metadata,
            characters=[ana, carlos],
            dialogues=dialogues,
            audio_config=audio_config
        )
        
        # Callback de progresso
        def progress_callback(stage: str, percentage: float, message: str = "") -> None:
            print(f"🔄 [{stage}] {percentage:.1f}% - {message}")
        
        # Gerar podcast
        logger.info("🎬 Iniciando geração do podcast...")
        result = podcast_service.generate_podcast(podcast, progress_callback)
        
        if result.success:
            logger.info("🎉 Podcast gerado com sucesso!")
            logger.info(f"   Arquivo: {result.output_path}")
            logger.info(f"   Duração: {result.total_duration:.2f}s")
            logger.info(f"   Tempo de geração: {result.generation_time:.2f}s")
            
            # Mostrar estatísticas do adaptador
            stats = tts_adapter.get_performance_stats()
            logger.info("📊 Estatísticas de Performance:")
            logger.info(f"   Sínteses realizadas: {stats['successful_syntheses']}/{stats['total_syntheses']}")
            logger.info(f"   Taxa de sucesso: {stats['success_rate']:.1f}%")
            logger.info(f"   Tempo médio por síntese: {stats['average_synthesis_time']:.2f}s")
            
            if 'cache_hit_rate' in stats:
                logger.info(f"   Taxa de cache hit: {stats['cache_hit_rate']:.1f}%")
            if 'model_downloads' in stats:
                logger.info(f"   Downloads de modelo: {stats['model_downloads']}")
        else:
            logger.error("❌ Falha na geração do podcast:")
            for error in result.errors:
                logger.error(f"   - {error}")
        
        # Cleanup de recursos
        logger.info("🧹 Limpando recursos...")
        tts_adapter.cleanup()
        
        logger.info("✅ Demo concluído!")
        
    except Exception as e:
        logger.error(f"❌ Erro no demo: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main() 