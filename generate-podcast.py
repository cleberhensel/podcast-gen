#!/usr/bin/env python3
"""
CLI para Geração de Podcasts usando Clean Architecture
Interface de linha de comando robusta e intuitiva

Uso:
    python generate-podcast.py --script=roteiro.txt --persons=marcela,rafael --output=podcast.wav
    python generate-podcast.py --script=roteiro.json --persons=[marcela,rafael] --output=pasta/podcast.wav
    python generate-podcast.py --help
"""

import argparse
import sys
import os
import json
import re
import logging
from pathlib import Path
from typing import Dict, List, Optional

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import da nova arquitetura
try:
    from src.legacy.compatibility_adapter import LegacyPodcastGeneratorAdapter
    from src.core.script_parser import ScriptParser
    from src.models.character import Character, Gender
    from src.models.dialogue import Dialogue
    from src.models.podcast import Podcast
except ImportError as e:
    print(f"❌ Erro: Não foi possível importar módulos: {e}")
    print("   Certifique-se de que está executando do diretório raiz do projeto")
    sys.exit(1)


class PodcastCLI:
    """CLI para geração de podcasts usando Clean Architecture"""
    
    def __init__(self):
        self.voices_dir = self._find_voices_directory()
        self.available_voices = self._scan_available_voices()
        
        # Inicializar adaptador de compatibilidade
        try:
            config = self._load_configuration()
            self.generator = LegacyPodcastGeneratorAdapter(config)
            logger.info("🎯 Clean Architecture inicializada com sucesso")
        except Exception as e:
            print(f"❌ Erro inicializando gerador: {e}")
            sys.exit(1)
        
    def _find_voices_directory(self) -> Optional[Path]:
        """Encontra automaticamente o diretório de vozes"""
        possible_dirs = [
            Path("static/speaker_samples"),
            Path("voices"),
            Path("samples"),
            Path("static/voices"),
            Path("audio/voices"),
            Path("data/voices")
        ]
        
        for dir_path in possible_dirs:
            if dir_path.exists() and dir_path.is_dir():
                return dir_path
        
        return None
    
    def _scan_available_voices(self) -> Dict[str, str]:
        """Escaneia vozes disponíveis no diretório"""
        voices = {}
        
        if not self.voices_dir:
            return voices
        
        # Extensões de áudio suportadas
        audio_extensions = {'.wav', '.mp3', '.flac', '.m4a', '.ogg'}
        
        for file_path in self.voices_dir.iterdir():
            if file_path.is_file() and file_path.suffix.lower() in audio_extensions:
                # Remove extensão e usa como nome
                voice_name = file_path.stem.lower()
                voices[voice_name] = str(file_path.absolute())
        
        return voices
    
    def _load_configuration(self) -> Dict[str, any]:
        """Carrega configuração do sistema"""
        return {
            'engines': {
                'default': 'coqui',
                'coqui': {
                    'max_text_length': 180,
                    'sample_rate': 24000
                }
            },
            'output': {
                'default_directory': 'output/final',
                'segments_directory': 'output/segments',
                'temp_directory': 'output/temp'
            },
            'performance': {
                'max_workers': 4,
                'cache_enabled': True
            }
        }
    
    def _parse_persons_argument(self, persons_str: str) -> List[str]:
        """Faz parsing do argumento persons"""
        # Remove colchetes se presentes
        persons_str = persons_str.strip('[]')
        
        # Split por vírgula e limpa espaços
        persons = [p.strip() for p in persons_str.split(',')]
        
        # Remove entradas vazias
        persons = [p for p in persons if p]
        
        return persons
    
    def _auto_map_voices(self, persons: List[str], force_auto: bool = False) -> Dict[str, str]:
        """Mapeia automaticamente pessoas para vozes disponíveis"""
        mapping = {}
        
        # Mapeamentos inteligentes baseados em padrões
        male_voices = [v for name, v in self.available_voices.items() if 'rafael' in name.lower()]
        female_voices = [v for name, v in self.available_voices.items() if any(x in name.lower() for x in ['marcela', 'ana'])]
        
        # Se não encontrou por nome, usa o primeiro disponível
        if not male_voices and self.available_voices:
            male_voices = [list(self.available_voices.values())[0]]
        if not female_voices and self.available_voices:
            female_voices = [list(self.available_voices.values())[-1]]
        
        for person in persons:
            person_lower = person.lower()
            
            # Procura correspondência exata primeiro
            if person_lower in self.available_voices:
                mapping[person] = self.available_voices[person_lower]
                continue
            
            # Procura correspondência parcial
            found = False
            for voice_name, voice_path in self.available_voices.items():
                if person_lower in voice_name or voice_name in person_lower:
                    mapping[person] = voice_path
                    found = True
                    break
            
            if found:
                continue
            
            # Mapeamento inteligente baseado em padrões de gênero
            if any(pattern in person_lower for pattern in ['male', 'host_male', 'homem', 'masculino']):
                if male_voices:
                    mapping[person] = male_voices[0]
                    print(f"   🤖 Mapeamento automático: {person} → {os.path.basename(male_voices[0])} (voz masculina)")
                    continue
            
            if any(pattern in person_lower for pattern in ['female', 'host_female', 'female_host', 'mulher', 'feminina']):
                if female_voices:
                    mapping[person] = female_voices[0]
                    print(f"   🤖 Mapeamento automático: {person} → {os.path.basename(female_voices[0])} (voz feminina)")
                    continue
            
            # Se force_auto está ativo, usa fallback automático
            if force_auto:
                # Usa a primeira voz disponível como fallback
                if self.available_voices:
                    fallback_voice = list(self.available_voices.values())[0]
                    mapping[person] = fallback_voice
                    print(f"   🔄 Fallback automático: {person} → {os.path.basename(fallback_voice)}")
                    continue
            
            # Se chegou até aqui e não é auto, pergunta ao usuário
            if not force_auto:
                print(f"⚠️  Aviso: Não foi encontrada voz para '{person}'")
                print(f"   Vozes disponíveis: {list(self.available_voices.keys())}")
                
                # Pergunta ao usuário apenas se não conseguiu mapear automaticamente
                while True:
                    choice = input(f"   Escolha uma voz para '{person}' (ou 'skip'): ").strip()
                    
                    if choice.lower() == 'skip':
                        break
                    
                    if choice.lower() in self.available_voices:
                        mapping[person] = self.available_voices[choice.lower()]
                        break
                    
                    print(f"   Voz '{choice}' não encontrada. Tente novamente.")
        
        return mapping
    
    def _create_sample_transcript(self, output_path: str, persons: List[str]) -> None:
        """Cria um arquivo de roteiro de exemplo"""
        content = f"""# Exemplo de roteiro para podcast
# Formato: SPEAKER: texto do que será falado

{persons[0]}: Olá! Bem-vindos ao nosso podcast.

{persons[1] if len(persons) > 1 else persons[0]}: Oi pessoal! Hoje vamos falar sobre tecnologia.

{persons[0]}: Esse é um exemplo de como estruturar o roteiro.

{persons[1] if len(persons) > 1 else persons[0]}: Cada linha com SPEAKER: define quem está falando.

{persons[0]}: Até a próxima!
"""
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"📝 Arquivo de exemplo criado: {output_path}")
    
    def _validate_arguments(self, args) -> bool:
        """Valida os argumentos fornecidos"""
        errors = []
        
        # Verifica se script existe (a menos que seja --create-sample)
        if not args.create_sample and not os.path.exists(args.script):
            errors.append(f"Arquivo de roteiro não encontrado: {args.script}")
        
        # Verifica diretório de saída
        output_dir = os.path.dirname(args.output)
        if output_dir and not os.path.exists(output_dir):
            try:
                os.makedirs(output_dir, exist_ok=True)
            except Exception as e:
                errors.append(f"Não foi possível criar diretório de saída: {e}")
        
        # Verifica extensão do arquivo de saída
        if not args.output.lower().endswith(('.wav', '.mp3')):
            print("⚠️ Aviso: Arquivo de saída recomendado: .wav ou .mp3")
        
        if errors:
            print("❌ Erros encontrados:")
            for error in errors:
                print(f"   • {error}")
            return False
        
        return True
    
    def run(self, args) -> None:
        """Executa a geração do podcast"""
        
        # Caso especial: criar arquivo de exemplo
        if args.create_sample:
            persons = self._parse_persons_argument(args.persons) if args.persons else ['host_male', 'host_female']
            self._create_sample_transcript(args.script, persons)
            return
        
        # Validar argumentos
        if not self._validate_arguments(args):
            sys.exit(1)
        
        # Parsing das pessoas
        persons = self._parse_persons_argument(args.persons)
        
        if not persons:
            print("❌ Erro: É necessário especificar pelo menos uma pessoa")
            print("   Use: --persons=nome1,nome2")
            sys.exit(1)
        
        print(f"🎙️ Iniciando geração de podcast usando Clean Architecture")
        print(f"📁 Arquivo de script: {args.script}")
        print(f"👥 Pessoas: {', '.join(persons)}")
        print(f"🎵 Arquivo de saída: {args.output}")
        
        # Mapear vozes
        print("\n📋 Mapeando vozes...")
        voice_mapping = self._auto_map_voices(persons, args.auto_voices)
        
        if not voice_mapping:
            print("❌ Erro: Nenhuma voz foi mapeada")
            print("   Certifique-se de que existem arquivos de voz no diretório correto")
            sys.exit(1)
        
        print("✅ Mapeamento de vozes:")
        for person, voice_path in voice_mapping.items():
            print(f"   • {person} → {os.path.basename(voice_path)}")
        
        # Gerar podcast usando nova arquitetura
        try:
            print("\n🚀 Gerando podcast...")
            
            # Usar o adaptador de compatibilidade para manter interface
            output_file = self.generator.generate_from_script_file(
                script_file=args.script,
                output_file=args.output,
                voice_mapping=voice_mapping,
                quality_level=args.quality
            )
            
            print(f"\n✅ Podcast gerado com sucesso!")
            print(f"📁 Arquivo de saída: {output_file}")
            print(f"🔊 Para ouvir: Abra o arquivo em seu player de áudio favorito")
            
            # Validar setup se solicitado
            if args.validate:
                print("\n🔍 Validando configuração do sistema...")
                status = self.generator.validate_setup()
                
                print("📊 Status do sistema:")
                for component, status_info in status.items():
                    print(f"   • {component}: {'✅' if status_info.get('operational', True) else '❌'}")
            
        except Exception as e:
            print(f"\n❌ Erro durante a geração: {e}")
            logger.error(f"Erro na geração: {e}", exc_info=True)
            sys.exit(1)


def main():
    """Função principal do CLI"""
    parser = argparse.ArgumentParser(
        description="🎙️ Gerador de Podcasts com Clean Architecture",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos de uso:

  # Geração básica
  python generate-podcast.py --script=roteiro.txt --persons=marcela,rafael --output=podcast.wav

  # Com qualidade alta e mapeamento automático
  python generate-podcast.py --script=roteiro.txt --persons=host1,host2 --output=podcast.wav --quality=high --auto-voices

  # Criar arquivo de exemplo
  python generate-podcast.py --create-sample --script=exemplo.txt --persons=ana,carlos

  # Validar configuração
  python generate-podcast.py --script=roteiro.txt --persons=marcela,rafael --output=podcast.wav --validate

Formatos de roteiro suportados:
  • Texto simples: SPEAKER: texto
  • JSON: {"dialogues": [{"speaker": "SPEAKER", "text": "texto"}]}
        """
    )
    
    # Argumentos obrigatórios
    parser.add_argument(
        '--script', '-s',
        type=str,
        required=True,
        help='Arquivo de roteiro (.txt ou .json)'
    )
    
    parser.add_argument(
        '--persons', '-p',
        type=str,
        required=True,
        help='Lista de pessoas separadas por vírgula (ex: marcela,rafael)'
    )
    
    parser.add_argument(
        '--output', '-o',
        type=str,
        required=True,
        help='Arquivo de saída (.wav recomendado)'
    )
    
    # Argumentos opcionais
    parser.add_argument(
        '--quality', '-q',
        choices=['low', 'medium', 'high'],
        default='medium',
        help='Qualidade do áudio (default: medium)'
    )
    
    parser.add_argument(
        '--auto-voices',
        action='store_true',
        help='Mapear vozes automaticamente sem interação'
    )
    
    parser.add_argument(
        '--create-sample',
        action='store_true',
        help='Criar arquivo de roteiro de exemplo'
    )
    
    parser.add_argument(
        '--validate',
        action='store_true',
        help='Validar configuração do sistema após geração'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Output verbose (debug)'
    )
    
    # Parse argumentos
    args = parser.parse_args()
    
    # Configurar logging verbose
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        print("🔍 Modo verbose ativado")
    
    # Verificar dependências básicas
    if not Path("src").exists():
        print("❌ Erro: Diretório 'src' não encontrado")
        print("   Execute este script do diretório raiz do projeto")
        sys.exit(1)
    
    # Executar CLI
    try:
        cli = PodcastCLI()
        cli.run(args)
    except KeyboardInterrupt:
        print("\n\n⏹️ Geração interrompida pelo usuário")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Erro fatal: {e}")
        logger.error(f"Erro fatal: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main() 