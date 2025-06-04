#!/usr/bin/env python3
"""
CLI para Geração de Podcasts usando CoquiTTS
Interface de linha de comando robusta e intuitiva

Uso:
    python generate-podcast.py --script=roteiro.txt --persons=marcela,rafael --output=podcast.mp3
    python generate-podcast.py --script=roteiro.json --persons=[marcela,rafael] --output=pasta/podcast.mp3
    python generate-podcast.py --help
"""

import argparse
import sys
import os
import json
import re
from pathlib import Path
from typing import Dict, List, Optional

# Import do nosso módulo
try:
    from coqui_podcast_generator import (
        CoquiPodcastGenerator, 
        QualityProfile, 
        generate_podcast_simple,
        parse_transcript_file
    )
except ImportError:
    print("❌ Erro: Não foi possível importar coqui_podcast_generator.py")
    print("   Certifique-se de que o arquivo está no mesmo diretório")
    sys.exit(1)


class PodcastCLI:
    """CLI para geração de podcasts"""
    
    def __init__(self):
        self.voices_dir = self._find_voices_directory()
        self.available_voices = self._scan_available_voices()
        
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
        
        if errors:
            print("❌ Erros encontrados:")
            for error in errors:
                print(f"   • {error}")
            return False
        
        return True
    
    def run(self, args) -> None:
        """Executa a geração do podcast"""
        
        # Modo listar vozes
        if args.list_voices:
            print("🎵 Vozes disponíveis:")
            if self.available_voices:
                for name, path in self.available_voices.items():
                    print(f"   • {name} → {path}")
            else:
                print("   Nenhuma voz encontrada")
                print("   Coloque arquivos de áudio em 'static/speaker_samples/'")
            return
        
        # Modo criar exemplo
        if args.create_sample:
            persons = self._parse_persons_argument(args.persons)
            if not persons:
                print("❌ Erro: Especifique pelo menos uma pessoa com --persons")
                return
            
            sample_path = args.script or "roteiro_exemplo.txt"
            self._create_sample_transcript(sample_path, persons)
            return
        
        # Validação
        if not self._validate_arguments(args):
            return
        
        # Parse das pessoas
        persons = self._parse_persons_argument(args.persons)
        if not persons:
            print("❌ Erro: Nenhuma pessoa especificada")
            return
        
        print(f"🎙️  Iniciando geração do podcast...")
        print(f"   📄 Roteiro: {args.script}")
        print(f"   👥 Pessoas: {', '.join(persons)}")
        print(f"   🎵 Saída: {args.output}")
        print(f"   ⚙️  Qualidade: {args.quality}")
        
        # Mapeia vozes automaticamente
        if not self.available_voices:
            print("⚠️  Nenhuma voz encontrada automaticamente.")
            print("   Certifique-se de ter arquivos de voz no diretório 'static/speaker_samples'")
            return
        
        print(f"\n🔍 Mapeando vozes...")
        speaker_mapping = self._auto_map_voices(persons, args.auto_map)
        
        if not speaker_mapping:
            print("❌ Erro: Nenhuma voz foi mapeada")
            return
        
        # Mostra o mapeamento
        print("   Mapeamento final:")
        for person, voice_path in speaker_mapping.items():
            voice_name = os.path.basename(voice_path)
            print(f"   • {person} → {voice_name}")
        
        # Converte qualidade para enum
        try:
            quality_profile = QualityProfile(args.quality.lower())
        except ValueError:
            print(f"❌ Erro: Perfil de qualidade inválido: {args.quality}")
            print(f"   Perfis disponíveis: {[p.value for p in QualityProfile]}")
            return
        
        # Gera o podcast
        try:
            print(f"\n🚀 Gerando podcast...")
            
            result_path = generate_podcast_simple(
                transcript_file=args.script,
                speaker_mapping=speaker_mapping,
                output_path=args.output,
                quality_profile=quality_profile
            )
            
            print(f"\n✅ Podcast gerado com sucesso!")
            print(f"   📁 Arquivo: {result_path}")
            
            # Informações do arquivo
            if os.path.exists(result_path):
                file_size = os.path.getsize(result_path)
                size_mb = file_size / (1024 * 1024)
                print(f"   📊 Tamanho: {size_mb:.1f} MB")
            
        except Exception as e:
            print(f"\n❌ Erro durante a geração:")
            print(f"   {str(e)}")
            if args.verbose:
                import traceback
                traceback.print_exc()


def main():
    """Função principal do CLI"""
    parser = argparse.ArgumentParser(
        description="🎙️ Gerador de Podcasts usando CoquiTTS",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos de uso:

  # Gerar podcast básico
  python generate-podcast.py --script=roteiro.txt --persons=marcela,rafael --output=podcast.mp3

  # Com qualidade específica
  python generate-podcast.py --script=roteiro.txt --persons=ana,joao --output=output/podcast.mp3 --quality=quality

  # Criar roteiro de exemplo
  python generate-podcast.py --create-sample --persons=host,convidado --script=exemplo.txt

  # Formato JSON do roteiro
  [
    {"speaker": "host", "text": "Bem-vindos ao podcast!"},
    {"speaker": "convidado", "text": "Obrigado por me receber!"}
  ]

  # Formato texto do roteiro
  host: Bem-vindos ao nosso podcast!
  convidado: Obrigado por me receber!
  host: Vamos começar?

Perfis de qualidade:
  • speed    - Mais rápido, qualidade básica
  • balanced - Equilíbrio velocidade/qualidade  
  • quality  - Máxima qualidade, mais lento
  • podcast  - Otimizado para podcasts (padrão)
  • podcast_high_quality - Máxima qualidade para podcast profissional (velocidade 0.9x)
        """
    )
    
    # Argumentos principais
    parser.add_argument(
        '--script', '-s',
        required=False,
        help='Caminho para o arquivo de roteiro (.txt ou .json)'
    )
    
    parser.add_argument(
        '--persons', '-p',
        required=False,
        help='Lista de pessoas/speakers (ex: marcela,rafael ou [ana,joao])'
    )
    
    parser.add_argument(
        '--output', '-o',
        default='podcast.mp3',
        help='Caminho de saída para o arquivo MP3 (padrão: podcast.mp3)'
    )
    
    # Argumentos opcionais
    parser.add_argument(
        '--quality', '-q',
        choices=['speed', 'balanced', 'quality', 'podcast', 'podcast_high_quality'],
        default='podcast',
        help='Perfil de qualidade (padrão: podcast)'
    )
    
    parser.add_argument(
        '--create-sample',
        action='store_true',
        help='Cria um arquivo de roteiro de exemplo'
    )
    
    parser.add_argument(
        '--list-voices',
        action='store_true',
        help='Lista vozes disponíveis no sistema'
    )
    
    parser.add_argument(
        '--auto-map',
        action='store_true',
        help='Ativa o mapeamento automático'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Mostra informações detalhadas e stack traces'
    )
    
    # Parse dos argumentos
    args = parser.parse_args()
    
    # Cria e executa CLI
    cli = PodcastCLI()
    
    # Validação de argumentos obrigatórios
    if args.list_voices:
        # Para --list-voices, não precisamos de outros argumentos
        cli.run(args)
        return
        
    if not args.persons:
        print("❌ Erro: --persons é obrigatório (exceto para --list-voices)")
        parser.print_help()
        return
        
    if not args.create_sample and not args.script:
        print("❌ Erro: Especifique --script ou use --create-sample")
        parser.print_help()
        return
    
    # Executa
    cli.run(args)


if __name__ == "__main__":
    main() 