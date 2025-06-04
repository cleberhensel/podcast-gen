# 🎙️ CoquiTTS Podcast Generator

Gerador de podcasts de alta qualidade usando CoquiTTS com interface simplificada e CLI robusto.

## 📋 Visão Geral

Este projeto fornece duas interfaces para geração de podcasts:

1. **Módulo Python**: `coqui_podcast_generator.py` - Para integração em outros projetos
2. **Interface CLI**: `generate-podcast.py` - Para uso via linha de comando

## 🚀 Instalação e Configuração

### Dependências

```bash
# Ative o ambiente virtual
source .venv_coqui_macos_test_py311/bin/activate

# As dependências já estão instaladas no ambiente:
# - TTS (CoquiTTS)
# - torch
# - pydub
# - numpy
```

### Estrutura de Arquivos

```
podcast-docker/
├── coqui_podcast_generator.py    # Módulo principal
├── generate-podcast.py           # CLI
├── static/speaker_samples/       # Diretório de vozes
│   ├── marcela_ceribelli.wav
│   ├── rafael_trindade.wav
│   └── ana_suy.wav
└── output/                       # Podcasts gerados
```

## 🎯 Uso do CLI

### Comandos Básicos

#### 1. Listar Vozes Disponíveis
```bash
python generate-podcast.py --list-voices
```

#### 2. Criar Roteiro de Exemplo
```bash
python generate-podcast.py --create-sample --persons=marcela,rafael --script=meu_roteiro.txt
```

#### 3. Gerar Podcast
```bash
python generate-podcast.py --script=roteiro.txt --persons=marcela,rafael --output=podcast.mp3
```

### Exemplos Completos

#### Exemplo Básico
```bash
# Gera podcast com qualidade padrão (podcast)
python generate-podcast.py \
  --script=exemplo_roteiro.txt \
  --persons=marcela,rafael \
  --output=meu_podcast.mp3
```

#### Com Qualidade Específica
```bash
# Máxima qualidade (mais lento)
python generate-podcast.py \
  --script=roteiro.txt \
  --persons=ana,rafael \
  --output=output/podcast_hq.mp3 \
  --quality=quality
```

#### Modo Rápido
```bash
# Geração rápida para testes
python generate-podcast.py \
  --script=roteiro.txt \
  --persons=marcela,ana \
  --output=teste.mp3 \
  --quality=speed
```

### Parâmetros do CLI

| Parâmetro | Obrigatório | Descrição | Exemplo |
|-----------|-------------|-----------|---------|
| `--script`, `-s` | Sim* | Arquivo de roteiro (.txt ou .json) | `--script=roteiro.txt` |
| `--persons`, `-p` | Sim** | Lista de speakers | `--persons=marcela,rafael` |
| `--output`, `-o` | Não | Arquivo MP3 de saída | `--output=podcast.mp3` |
| `--quality`, `-q` | Não | Perfil de qualidade | `--quality=podcast` |
| `--create-sample` | Não | Criar roteiro de exemplo | `--create-sample` |
| `--list-voices` | Não | Listar vozes disponíveis | `--list-voices` |
| `--verbose`, `-v` | Não | Informações detalhadas | `--verbose` |

\* Não obrigatório ao usar `--create-sample`  
\** Não obrigatório ao usar `--list-voices`

### Perfis de Qualidade

| Perfil | Velocidade | Qualidade | Uso Recomendado |
|--------|------------|-----------|-----------------|
| `speed` | ⚡⚡⚡ | ⭐⭐ | Testes rápidos |
| `balanced` | ⚡⚡ | ⭐⭐⭐ | Uso geral |
| `quality` | ⚡ | ⭐⭐⭐⭐⭐ | Produção final |
| `podcast` | ⚡⚡ | ⭐⭐⭐⭐ | **Podcasts (padrão)** |

## 📝 Formatos de Roteiro

### Formato Texto Simples
```
# Comentários começam com #
marcela: Olá! Bem-vindos ao nosso podcast sobre tecnologia.
rafael: Oi pessoal! Hoje vamos falar sobre inteligência artificial.
marcela: É um tema muito interessante. Por onde começamos?
rafael: Vamos explicar os conceitos básicos primeiro.
```

### Formato JSON
```json
[
  {
    "speaker": "marcela",
    "text": "Olá! Bem-vindos ao nosso podcast sobre tecnologia.",
    "pause_after": 0.8
  },
  {
    "speaker": "rafael", 
    "text": "Oi pessoal! Hoje vamos falar sobre inteligência artificial."
  },
  {
    "speaker": "marcela",
    "text": "É um tema muito interessante. Por onde começamos?"
  }
]
```

## 🔧 Uso do Módulo Python

### Importação Básica
```python
from coqui_podcast_generator import (
    CoquiPodcastGenerator,
    QualityProfile,
    generate_podcast_simple
)
```

### Uso Simplificado
```python
# Função de conveniência para uso rápido
result = generate_podcast_simple(
    transcript_file="roteiro.txt",
    speaker_mapping={
        "marcela": "static/speaker_samples/marcela_ceribelli.wav",
        "rafael": "static/speaker_samples/rafael_trindade.wav"
    },
    output_path="podcast.mp3",
    quality_profile=QualityProfile.PODCAST
)
print(f"Podcast gerado: {result}")
```

### Uso Avançado
```python
# Controle total sobre o processo
generator = CoquiPodcastGenerator()

# Configurar speakers individualmente
generator.configure_speaker(
    name="marcela",
    voice_path="static/speaker_samples/marcela_ceribelli.wav"
)

# Ou configurar múltiplos speakers
speaker_mapping = {
    "rafael": "static/speaker_samples/rafael_trindade.wav",
    "ana": "static/speaker_samples/ana_suy.wav"
}
generator.configure_speakers_from_mapping(
    speaker_mapping, 
    quality_profile=QualityProfile.QUALITY
)

# Fazer parsing do roteiro
from coqui_podcast_generator import parse_transcript_file
transcript = parse_transcript_file("roteiro.txt")

# Gerar podcast
result = generator.generate_podcast(transcript, "podcast_final.mp3")
```

### Classes e Configurações

#### QualityProfile
```python
from coqui_podcast_generator import QualityProfile

# Perfis disponíveis
QualityProfile.SPEED     # Rápido
QualityProfile.BALANCED  # Equilibrado
QualityProfile.QUALITY   # Alta qualidade
QualityProfile.PODCAST   # Otimizado para podcast
```

#### AudioGenerationConfig
```python
from coqui_podcast_generator import AudioGenerationConfig

# Configuração personalizada
config = AudioGenerationConfig(
    sample_rate=22050,
    temperature=0.6,
    speed=1.0,
    enable_normalize=True,
    target_lufs=-23.0,
    fade_duration=0.15
)
```

## 🎯 Casos de Uso Comuns

### 1. Workflow Completo via CLI
```bash
# 1. Verificar vozes disponíveis
python generate-podcast.py --list-voices

# 2. Criar roteiro base
python generate-podcast.py --create-sample --persons=host,convidado

# 3. Editar o roteiro criado
# (edite o arquivo roteiro_exemplo.txt)

# 4. Gerar podcast final
python generate-podcast.py \
  --script=roteiro_exemplo.txt \
  --persons=host,convidado \
  --output=output/meu_podcast.mp3 \
  --quality=podcast
```

### 2. Integração em Script Python
```python
#!/usr/bin/env python3
"""Script para automatizar geração de podcasts"""

from coqui_podcast_generator import generate_podcast_simple, QualityProfile

def gerar_episodio(numero):
    """Gera um episódio específico"""
    
    transcript_file = f"scripts/episodio_{numero}.txt"
    output_file = f"output/episodio_{numero}.mp3"
    
    speakers = {
        "host": "voices/host.wav",
        "convidado": f"voices/convidado_{numero}.wav"
    }
    
    resultado = generate_podcast_simple(
        transcript_file=transcript_file,
        speaker_mapping=speakers,
        output_path=output_file,
        quality_profile=QualityProfile.PODCAST
    )
    
    print(f"✅ Episódio {numero} gerado: {resultado}")

# Gerar vários episódios
for ep in range(1, 6):
    gerar_episodio(ep)
```

### 3. Processamento em Lote
```bash
#!/bin/bash
# Script para gerar múltiplos podcasts

for roteiro in scripts/*.txt; do
    nome=$(basename "$roteiro" .txt)
    echo "Gerando: $nome"
    
    python generate-podcast.py \
      --script="$roteiro" \
      --persons=marcela,rafael \
      --output="output/${nome}.mp3" \
      --quality=podcast
done
```

## 📊 Monitoramento e Logs

O sistema fornece logs detalhados durante a geração:

```
🎙️  Iniciando geração do podcast...
   📄 Roteiro: exemplo_roteiro.txt
   👥 Pessoas: marcela, rafael
   🎵 Saída: podcast.mp3
   ⚙️  Qualidade: podcast

🔍 Mapeando vozes...
   Mapeamento final:
   • marcela → marcela_ceribelli.wav
   • rafael → rafael_trindade.wav

🚀 Gerando podcast...
2024-01-XX XX:XX:XX - coqui_podcast_generator - INFO - Inicializando CoquiTTS: tts_models/multilingual/multi-dataset/xtts_v2
2024-01-XX XX:XX:XX - coqui_podcast_generator - INFO - Usando device: cpu
2024-01-XX XX:XX:XX - coqui_podcast_generator - INFO - Engine CoquiTTS inicializado com sucesso
2024-01-XX XX:XX:XX - coqui_podcast_generator - INFO - Transcript validado: 5 segmentos, 2 speakers únicos
2024-01-XX XX:XX:XX - coqui_podcast_generator - INFO - Processando segmento 1/5 - Speaker: marcela
...

✅ Podcast gerado com sucesso!
   📁 Arquivo: podcast.mp3
   📊 Tamanho: 2.3 MB
```

## 🔧 Troubleshooting

### Problemas Comuns

#### 1. Arquivo de voz não encontrado
```
FileNotFoundError: Arquivo de voz não encontrado: voice.wav
```
**Solução**: Verifique se o arquivo existe e o caminho está correto:
```bash
python generate-podcast.py --list-voices
```

#### 2. Speaker não configurado
```
ValueError: Speakers não configurados: ['nome_speaker']
```
**Solução**: Certifique-se de que o nome no roteiro corresponde às vozes disponíveis ou ajuste o mapeamento.

#### 3. Erro de inicialização do CoquiTTS
```
RuntimeError: Falha na inicialização do CoquiTTS
```
**Solução**: Ative o ambiente virtual e verifique as dependências:
```bash
source .venv_coqui_macos_test_py311/bin/activate
pip list | grep -i tts
```

#### 4. Texto vazio após limpeza
```
WARNING - Texto vazio após limpeza para speaker X
```
**Solução**: Verifique o formato do roteiro e remova caracteres especiais problemáticos.

### Debug Mode

Use `--verbose` para informações detalhadas:
```bash
python generate-podcast.py \
  --script=roteiro.txt \
  --persons=marcela,rafael \
  --output=debug.mp3 \
  --verbose
```

## 🏗️ Arquitetura

### Módulo Principal (`coqui_podcast_generator.py`)
- **CoquiPodcastGenerator**: Classe principal
- **QualityProfile**: Enum com perfis predefinidos
- **AudioGenerationConfig**: Configurações de áudio
- **SpeakerConfig**: Configuração de speakers
- **TranscriptSegment**: Segmento individual do roteiro

### CLI (`generate-podcast.py`)
- **PodcastCLI**: Interface de linha de comando
- Detecção automática de vozes
- Mapeamento inteligente speaker→voz
- Validação robusta de argumentos
- Criação de exemplos

### Pipeline de Processamento
1. **Inicialização**: Carrega modelo CoquiTTS
2. **Validação**: Verifica roteiro e speakers
3. **Mapeamento**: Associa speakers às vozes
4. **Síntese**: Gera áudio para cada segmento
5. **Processamento**: Aplica efeitos e normalização
6. **Combinação**: Concatena todos os segmentos
7. **Exportação**: Salva como MP3 de alta qualidade

## 📈 Performance

### Tempos Estimados (CPU)
- **Speed**: ~5-10 segundos/minuto de áudio
- **Balanced**: ~10-20 segundos/minuto de áudio
- **Quality**: ~20-40 segundos/minuto de áudio
- **Podcast**: ~15-25 segundos/minuto de áudio

### Recursos
- **RAM**: ~2-4 GB durante processamento
- **Disk**: ~50-100 MB por minuto de áudio final
- **GPU**: Acelera significativamente se disponível

## 📄 Licença

Este projeto utiliza as dependências do CoquiTTS e segue suas respectivas licenças.

---

**🎯 Objetivo**: Fornecer uma solução completa, robusta e fácil de usar para geração de podcasts de alta qualidade usando CoquiTTS.

**📞 Suporte**: Para dúvidas ou problemas, consulte os logs detalhados e a documentação acima. 