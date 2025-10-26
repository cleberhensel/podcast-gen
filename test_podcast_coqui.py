#!/usr/bin/env python3
"""
🎙️ TESTE DE GERAÇÃO DE PODCAST - CoquiTTS
Teste completo usando Clean Architecture para gerar podcast do roteiro episódio 1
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
from src.application.services.podcast_generation_service import PodcastGenerationService


def parse_script_file(script_path: Path) -> List[Dict[str, str]]:
    """
    Parse do arquivo de roteiro no formato [personagem]: texto
    
    Returns:
        Lista de diálogos {'character': nome, 'text': texto}
    """
    logger.info(f"📖 Fazendo parse do roteiro: {script_path}")
    
    if not script_path.exists():
        raise FileNotFoundError(f"Roteiro não encontrado: {script_path}")
    
    dialogues = []
    line_pattern = re.compile(r'^\[([^\]]+)\]:\s*(.+)$')
    
    with open(script_path, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            
            match = line_pattern.match(line)
            if match:
                character_name = match.group(1).strip()
                text = match.group(2).strip()
                
                dialogues.append({
                    'character': character_name,
                    'text': text,
                    'line_number': line_num
                })
            else:
                logger.warning(f"Linha {line_num} não reconhecida: {line}")
    
    logger.info(f"✅ Parse concluído: {len(dialogues)} diálogos encontrados")
    return dialogues


def create_characters() -> Dict[str, Character]:
    """Cria os personagens do podcast"""
    logger.info("👥 Criando personagens...")
    
    # Importar enums necessários
    from src.domain.models.character import CharacterRole, VoiceStyle
    
    # Rafael Trindade - Voz masculina
    rafael_voice = VoiceProfile(
        id="rafael_trindade",
        name="Rafael Trindade",
        speaker_wav_path=Path("static/speaker_samples/rafael_trindade.wav"),
        language="pt-BR",
        gender=VoiceGender.MALE,
        description="Voz masculina profissional para apresentador de podcast",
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
    
    # Marcela Ceribelli - Voz feminina
    marcela_voice = VoiceProfile(
        id="marcela_ceribelli",
        name="Marcela Ceribelli",
        speaker_wav_path=Path("static/speaker_samples/marcela_ceribelli.wav"),
        language="pt-BR",
        gender=VoiceGender.FEMALE,
        description="Voz feminina profissional para co-apresentadora de podcast",
        preferred_speed=1.0,
        preferred_temperature=0.85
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
    
    characters = {
        "rafael_trindade": rafael,
        "marcela_ceribelli": marcela
    }
    
    logger.info(f"✅ Personagens criados: {list(characters.keys())}")
    return characters


def create_dialogues(script_dialogues: List[Dict[str, str]], characters: Dict[str, Character]) -> List[Dialogue]:
    """Converte script parsed em objetos Dialogue"""
    logger.info("💬 Criando diálogos...")
    
    dialogues = []
    
    for i, script_dialogue in enumerate(script_dialogues):
        character_key = script_dialogue['character']
        text = script_dialogue['text']
        
        # Encontrar personagem correspondente
        character = None
        if character_key in characters:
            character = characters[character_key]
        else:
            # Fallback - tentar encontrar por nome similar
            for char_key, char_obj in characters.items():
                if character_key.lower() in char_key.lower():
                    character = char_obj
                    break
        
        if not character:
            logger.warning(f"Personagem '{character_key}' não encontrado, usando Rafael como fallback")
            character = characters["rafael_trindade"]
        
        # Criar parâmetros de síntese específicos
        synthesis_params = SynthesisParams(
            speed=1.0,
            temperature=0.85,
            repetition_penalty=5.0,
            enable_text_splitting=True
        )
        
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
    
    logger.info(f"✅ Diálogos criados: {len(dialogues)}")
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
    
    logger.info(f"✅ Podcast criado: {metadata.title}")
    return podcast


def progress_callback(stage: str, percentage: float, message: str):
    """Callback para mostrar progresso"""
    bar_length = 30
    filled_length = int(bar_length * percentage / 100)
    bar = '█' * filled_length + '░' * (bar_length - filled_length)
    
    print(f"\r🎬 {stage.upper()}: [{bar}] {percentage:5.1f}% - {message}", end='', flush=True)
    
    if percentage >= 100:
        print()  # Nova linha quando completo


def main():
    """Função principal do teste"""
    try:
        logger.info("🚀 INICIANDO TESTE DE GERAÇÃO DE PODCAST")
        logger.info("=" * 60)
        
        # 1. Parse do roteiro
        script_path = Path("/Users/cleberdasilvahensel/Desktop/source/ono-sendae/game-dev/podcast-docker/scripts/roteiro-episodio-1.txt")
        script_dialogues = parse_script_file(script_path)
        
        # 2. Criar personagens
        characters = create_characters()
        
        # 3. Criar diálogos
        dialogues = create_dialogues(script_dialogues, characters)
        
        # 4. Criar podcast
        podcast = create_podcast(dialogues, characters)
        
        # 5. Configurar DI Container NOVO (forçar recriação)
        logger.info("⚙️ Configurando Dependency Injection (NOVO)...")
        
        # Limpar qualquer estado anterior
        import gc
        gc.collect()
        
        container = DIContainer()
        
        # Configurações específicas para CoquiTTS
        container.register_config('tts_engine', 'coqui')
        container.register_config('model_name', 'tts_models/pt/cv/vits')
        container.register_config('enable_gpu', True)
        container.register_config('cache_enabled', True)
        container.register_config('audio_sample_rate', 22050)
        
        # Configurar dependências padrão
        container.configure_defaults()
        container.setup_for_podcast_generation()
        
        # 6. Obter serviço de geração
        podcast_service = container.create_podcast_generation_service()
        
        logger.info(f"📊 Informações do serviço:")
        service_info = podcast_service.get_service_info()
        for key, value in service_info.items():
            if isinstance(value, dict):
                logger.info(f"  {key}: {value.get('name', value)}")
            else:
                logger.info(f"  {key}: {value}")
        
        # 7. Gerar podcast
        logger.info("\n🎙️ INICIANDO GERAÇÃO DO PODCAST")
        logger.info("-" * 40)
        
        result = podcast_service.generate_podcast(
            podcast=podcast,
            progress_callback=progress_callback
        )
        
        # 8. Analisar resultado
        print("\n")
        logger.info("📋 RESULTADO DA GERAÇÃO")
        logger.info("=" * 40)
        
        if result.success:
            logger.info("✅ PODCAST GERADO COM SUCESSO!")
            logger.info(f"📁 Arquivo: {result.output_path}")
            logger.info(f"⏱️  Duração: {result.total_duration:.1f} segundos")
            logger.info(f"🕒 Tempo de geração: {result.generation_time:.1f} segundos")
            
            if result.metadata:
                logger.info("📊 Metadados:")
                for key, value in result.metadata.items():
                    if key != 'synthesis_results':  # Muito verboso
                        logger.info(f"  {key}: {value}")
            
            # Verificar se arquivo existe
            if result.output_path and result.output_path.exists():
                file_size = result.output_path.stat().st_size
                logger.info(f"💾 Tamanho do arquivo: {file_size / 1024 / 1024:.2f} MB")
            
        else:
            logger.error("❌ FALHA NA GERAÇÃO DO PODCAST")
            if result.errors:
                for error in result.errors:
                    logger.error(f"  ❌ {error}")
            
            if result.warnings:
                for warning in result.warnings:
                    logger.warning(f"  ⚠️  {warning}")
        
        logger.info("\n✨ TESTE CONCLUÍDO")
        
    except Exception as e:
        logger.error(f"💥 ERRO CRÍTICO NO TESTE: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main() 