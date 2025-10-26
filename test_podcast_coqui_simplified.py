#!/usr/bin/env python3

"""
🎙️ TESTE SIMPLIFICADO DE GERAÇÃO DE PODCAST - CoquiTTS
Gera podcast usando vozes padrão (sem speaker cloning) para demonstrar a arquitetura funcionando
"""

import logging
import sys
import re
from pathlib import Path
from typing import List, Dict, Any

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Imports da arquitetura
from src.config.di_container import DIContainer
from src.domain.models.podcast import Podcast, PodcastMetadata
from src.domain.models.character import Character, CharacterRole, VoiceStyle
from src.domain.models.dialogue import Dialogue
from src.domain.models.voice_profile import VoiceProfile, VoiceGender
from src.domain.models.audio import AudioConfig, QualityPreset, AudioFormat
from src.domain.models.synthesis import SynthesisParams


def parse_roteiro(arquivo_roteiro: Path) -> List[Dict[str, str]]:
    """Parse do roteiro extraindo personagens e diálogos"""
    logger.info(f"📝 Fazendo parse do roteiro: {arquivo_roteiro}")
    
    dialogues = []
    
    with open(arquivo_roteiro, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Regex corrigido para o formato [personagem]: texto
    dialogue_pattern = r'^\[([^\]]+)\]:\s*(.+)$'
    
    for line_num, line in enumerate(content.split('\n'), 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
            
        match = re.match(dialogue_pattern, line)
        if match:
            speaker_name = match.group(1).strip()
            text = match.group(2).strip()
            
            # Mapear nomes para IDs consistentes
            if 'rafael' in speaker_name.lower():
                character_key = 'rafael_trindade'
            elif 'marcela' in speaker_name.lower():
                character_key = 'marcela_ceribelli'
            else:
                character_key = 'rafael_trindade'  # fallback
                logger.warning(f"Personagem desconhecido '{speaker_name}', usando Rafael como fallback")
            
            dialogues.append({
                'character': character_key,
                'text': text,
                'line_number': line_num,
                'original_speaker': speaker_name
            })
        else:
            logger.debug(f"Linha {line_num} não é diálogo: {line}")
    
    logger.info(f"📋 Extraídos {len(dialogues)} diálogos do roteiro")
    return dialogues


def create_characters() -> Dict[str, Character]:
    """Cria os personagens do podcast usando vozes padrão"""
    logger.info("👥 Criando personagens (vozes padrão)...")
    
    from src.domain.models.character import CharacterRole, VoiceStyle
    
    # Rafael Trindade - Voz masculina (SEM speaker cloning)
    # Criar um arquivo WAV dummy vazio para satisfazer o modelo
    dummy_wav_path = Path("static/dummy_male.wav")
    dummy_wav_path.parent.mkdir(exist_ok=True)
    if not dummy_wav_path.exists():
        dummy_wav_path.touch()  # Criar arquivo vazio
    
    rafael_voice = VoiceProfile(
        id="rafael_trindade",
        name="Rafael Trindade", 
        speaker_wav_path=dummy_wav_path,  # Arquivo dummy
        language="pt-BR",
        gender=VoiceGender.MALE,
        description="Voz masculina padrão para apresentador de podcast",
        preferred_speed=1.0,
        preferred_temperature=0.85
    )
    
    rafael = Character(
        id="rafael_trindade",
        name="Rafael Trindade",
        role=CharacterRole.HOST,
        gender=VoiceGender.MALE,
        voice_style=VoiceStyle.PROFESSIONAL,
        voice_profile=rafael_voice,
        description="Apresentador principal do podcast IAspas"
    )
    
    # Marcela Ceribelli - Voz feminina (SEM speaker cloning)
    dummy_wav_path_female = Path("static/dummy_female.wav")
    if not dummy_wav_path_female.exists():
        dummy_wav_path_female.touch()  # Criar arquivo vazio
    
    marcela_voice = VoiceProfile(
        id="marcela_ceribelli",
        name="Marcela Ceribelli",
        speaker_wav_path=dummy_wav_path_female,  # Arquivo dummy
        language="pt-BR", 
        gender=VoiceGender.FEMALE,
        description="Voz feminina padrão para co-apresentadora de podcast",
        preferred_speed=1.0,
        preferred_temperature=0.90
    )
    
    marcela = Character(
        id="marcela_ceribelli",
        name="Marcela Ceribelli",
        role=CharacterRole.CO_HOST,
        gender=VoiceGender.FEMALE,
        voice_style=VoiceStyle.PROFESSIONAL,
        voice_profile=marcela_voice,
        description="Co-apresentadora do podcast IAspas"
    )
    
    return {
        'rafael_trindade': rafael,
        'marcela_ceribelli': marcela
    }


def create_dialogues(roteiro_data: List[Dict[str, str]], characters: Dict[str, Character]) -> List[Dialogue]:
    """Cria objetos Dialogue a partir do roteiro"""
    logger.info("💬 Criando diálogos...")
    
    dialogues = []
    
    for i, script_dialogue in enumerate(roteiro_data):
        character_key = script_dialogue['character']
        text = script_dialogue['text']
        
        if character_key not in characters:
            logger.warning(f"Personagem desconhecido: {character_key}, usando Rafael como fallback")
            character_key = 'rafael_trindade'
        
        character = characters[character_key]
        
        dialogue = Dialogue(
            id=f"dialogue_{i+1:03d}",
            character_id=character.id,
            text=text,
            sequence=i,
            metadata={
                'line_number': script_dialogue.get('line_number'),
                'original_character_name': character_key
            }
        )
        
        dialogues.append(dialogue)
    
    logger.info(f"✅ Criados {len(dialogues)} diálogos")
    return dialogues


def create_podcast(dialogues: List[Dialogue], characters: Dict[str, Character]) -> Podcast:
    """Cria o objeto Podcast completo"""
    logger.info("🎙️ Criando podcast...")
    
    # Metadados do podcast
    metadata = PodcastMetadata(
        title="IAspas - Episódio 1",
        description="Podcast que decifra o Diário Oficial de Porto Alegre - Episódio sobre edições de 2 e 3 de junho de 2025",
        author="Rafael Trindade e Marcela Ceribelli",
        episode_number=1,
        season_number=1,
        duration_estimate=len(dialogues) * 4.0,  # Estimativa: ~4s por diálogo
        tags=["porto alegre", "diário oficial", "política", "administração pública"],
        language="pt"
    )
    
    podcast = Podcast(
        title="IAspas - Episódio 1",
        dialogues=dialogues,
        characters=characters,
        metadata=metadata,
        id="iaspas_ep01"
    )
    
    logger.info("✅ Podcast criado com sucesso")
    return podcast


def main():
    """Função principal do teste"""
    try:
        logger.info("🎬 INICIANDO TESTE DE GERAÇÃO DE PODCAST COM COQUI TTS")
        logger.info("=====================================================")
        
        # 1. Parse do roteiro
        roteiro_path = Path("/Users/cleberdasilvahensel/Desktop/source/ono-sendae/game-dev/podcast-docker/scripts/roteiro-episodio-1.txt")
        roteiro_data = parse_roteiro(roteiro_path)
        
        # 2. Criar personagens (vozes padrão)
        characters = create_characters()
        
        # 3. Criar diálogos
        dialogues = create_dialogues(roteiro_data, characters)
        
        # 4. Criar podcast
        podcast = create_podcast(dialogues, characters)
        
        # 5. Configurar DI Container 
        logger.info("⚙️ Configurando Dependency Injection...")
        
        # Limpar qualquer estado anterior
        import gc
        gc.collect()
        
        container = DIContainer()
        
        # Configurações específicas para CoquiTTS (vozes padrão)
        container.register_config('tts_engine', 'coqui')
        container.register_config('model_name', 'tts_models/pt/cv/vits')
        container.register_config('enable_gpu', True)
        container.register_config('cache_enabled', True)
        container.register_config('audio_sample_rate', 22050)
        container.register_config('use_speaker_cloning', False)  # IMPORTANTE: Desabilitar cloning
        container.register_config('synthesis_timeout', 60.0)  # Mais tempo para primeira síntese
        
        # Configurar dependências padrão
        container.configure_defaults()
        container.setup_for_podcast_generation()
        
        # 6. Obter serviço de geração
        podcast_service = container.create_podcast_generation_service()
        
        logger.info("✅ Todos os componentes inicializados com sucesso!")
        
        # 7. Gerar podcast
        logger.info("\n🎬 INICIANDO GERAÇÃO DO PODCAST")
        logger.info("=====================================")
        
        def progress_callback(stage: str, progress: float, message: str):
            """Callback para mostrar progresso"""
            bar_length = 30
            filled_length = int(bar_length * progress // 100)
            bar = '█' * filled_length + '░' * (bar_length - filled_length)
            print(f"\r🎬 {stage.upper()}: [{bar}] {progress:5.1f}% - {message}", end='', flush=True)
        
        result = podcast_service.generate_podcast(podcast, progress_callback)
        
        print()  # Nova linha após progress bar
        
        # 8. Mostrar resultado
        logger.info("\n📋 RESULTADO DA GERAÇÃO")
        logger.info("========================================")
        
        if result.success:
            logger.info("✅ PODCAST GERADO COM SUCESSO!")
            logger.info(f"🎵 Arquivo gerado: {result.output_file}")
            logger.info(f"⏱️  Duração: {result.total_duration:.2f} segundos")
            logger.info(f"🎯 Diálogos processados: {result.successful_dialogues}/{result.total_dialogues}")
            logger.info(f"📊 Tempo total: {result.generation_time:.2f}s")
            
            if result.audio_file:
                file_size = result.audio_file.stat().st_size / (1024 * 1024)  # MB
                logger.info(f"📦 Tamanho do arquivo: {file_size:.1f} MB")
            
            if result.warnings:
                logger.warning("⚠️  Avisos durante a geração:")
                for warning in result.warnings:
                    logger.warning(f"   • {warning}")
        
        else:
            logger.error("❌ FALHA NA GERAÇÃO DO PODCAST")
            for error in result.errors:
                logger.error(f"   ❌ {error}")
        
        logger.info("\n✨ TESTE CONCLUÍDO")
        
    except Exception as e:
        logger.error(f"💥 Erro crítico durante o teste: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main() 