#!/usr/bin/env python3
"""
Demo CLI para Teste de Alta Qualidade
Exemplo prático de uso do gerador de podcast com máxima qualidade
"""

import os
from pathlib import Path
from coqui_podcast_generator import (
    generate_podcast_high_quality,
    generate_podcast_simple,
    QualityProfile
)

def main():
    """Exemplo de uso com alta qualidade"""
    
    # 📁 Verifica estrutura de diretórios
    voices_dir = Path("static/speaker_samples")
    if not voices_dir.exists():
        print("❌ Diretório de vozes não encontrado: static/speaker_samples/")
        print("   Crie o diretório e adicione arquivos de voz (.wav, .mp3)")
        return
    
    # 🎵 Mapeia vozes automaticamente
    voice_files = list(voices_dir.glob("*.wav")) + list(voices_dir.glob("*.mp3"))
    
    if len(voice_files) < 2:
        print("❌ Necessário pelo menos 2 arquivos de voz")
        print(f"   Encontrados: {len(voice_files)} em {voices_dir}")
        return
    
    # Mapeamento automático
    speaker_mapping = {
        "ana": str(voice_files[0]),
        "joao": str(voice_files[1])
    }
    
    print("🎯 TESTE DE ALTA QUALIDADE PARA PODCAST")
    print("=" * 50)
    print(f"🎵 Vozes mapeadas:")
    for speaker, voice in speaker_mapping.items():
        voice_name = Path(voice).name
        print(f"   • {speaker} → {voice_name}")
    
    # 📝 Cria roteiro de teste
    roteiro_teste = """ana: Olá! Bem-vindos ao nosso podcast de teste de alta qualidade.

joao: Oi pessoal! Hoje vamos demonstrar a síntese de voz com CoquiTTS.

ana: Este é um exemplo de como configurar a velocidade e qualidade da fala.

joao: Note como a velocidade está calibrada para 0.85x, proporcionando uma fala mais clara e natural.

ana: A configuração de alta qualidade usa sample rate de 24kHz e redução de ruído.

joao: Vamos ouvir o resultado final!

ana: Até a próxima!"""
    
    roteiro_path = "roteiro_teste_hq.txt"
    with open(roteiro_path, 'w', encoding='utf-8') as f:
        f.write(roteiro_teste)
    
    print(f"\n📝 Roteiro criado: {roteiro_path}")
    
    # 🚀 Gera podcast com alta qualidade
    output_path = "output/demo_alta_qualidade.mp3"
    
    print(f"\n🚀 Gerando podcast de alta qualidade...")
    print(f"   📄 Roteiro: {roteiro_path}")
    print(f"   🎵 Saída: {output_path}")
    print(f"   ⚙️  Configuração: Velocidade 0.85x, Sample Rate 24kHz")
    
    try:
        # Usa a função de alta qualidade
        result_path = generate_podcast_high_quality(
            transcript_file=roteiro_path,
            speaker_mapping=speaker_mapping,
            output_path=output_path,
            speed=0.85,  # Velocidade otimizada para clareza
            custom_config={
                'target_lufs': -23.0,
                'fade_duration': 0.3
            }
        )
        
        print(f"\n✅ Podcast gerado com sucesso!")
        print(f"   📁 Arquivo: {result_path}")
        
        # Informações do arquivo
        if os.path.exists(result_path):
            file_size = os.path.getsize(result_path)
            size_mb = file_size / (1024 * 1024)
            print(f"   📊 Tamanho: {size_mb:.1f} MB")
        
        print(f"\n🎧 Para ouvir:")
        print(f"   macOS: open {result_path}")
        print(f"   Linux: xdg-open {result_path}")
        print(f"   Windows: start {result_path}")
        
    except Exception as e:
        print(f"\n❌ Erro durante a geração:")
        print(f"   {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main() 