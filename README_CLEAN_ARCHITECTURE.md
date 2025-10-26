# 🏗️ Clean Architecture Migration - Podcast Generator

## 📋 Resumo da Migração

Este projeto foi migrado para **Clean Architecture** com foco em **CoquiTTS** e **PiperTTS** como engines de Text-to-Speech. A migração implementa uma arquitetura sofisticada, escalável e de alta qualidade seguindo os princípios de **Domain-Driven Design** e **SOLID**.

## 🎯 Arquitetura Implementada

### 📁 Estrutura de Camadas

```
src/
├── domain/          # 🎯 Camada de Domínio (Business Logic)
│   ├── models/      # Entidades e Value Objects
│   ├── interfaces/  # Ports (Contratos de Interface)
│   └── exceptions/ # Exceções de Domínio
├── application/     # 🚀 Camada de Aplicação (Use Cases)
│   ├── services/   # Application Services
│   └── dtos/       # Data Transfer Objects
├── infrastructure/ # 🔧 Camada de Infraestrutura (Implementações)
│   ├── tts_adapters/    # Adaptadores TTS Avançados
│   ├── audio_processors/ # Processadores de Áudio
│   ├── cache/          # Gerenciamento de Cache
│   └── monitoring/     # Monitoramento e Métricas
├── config/         # ⚙️ Configuração e DI
│   ├── di_container.py # Container de Injeção de Dependência
│   └── settings.py     # Configurações Centralizadas
└── legacy/         # 🔄 Compatibilidade com Sistema Antigo
```

## 🔌 Adaptadores TTS Avançados

### 🎤 CoquiTTS Advanced Adapter

**Funcionalidades:**
- ✨ **Multi-speaker synthesis** com cache inteligente de modelos
- 🔊 **Voice cloning** via speaker embeddings
- 🚀 **GPU/CPU optimization** automática
- 📊 **Performance monitoring** em tempo real
- 🔄 **Dynamic model loading** com cache LRU
- ⚡ **Timeout handling** e retry automático
- 📈 **Quality assessment** integrado

**Configuração:**
```python
config = {
    'tts_engine': 'coqui',
    'enable_gpu': True,
    'model_cache_size': 2,
    'default_model': 'tts_models/pt/cv/vits',
    'synthesis_timeout': 30.0,
    'max_text_length': 500
}
```

### 🎵 PiperTTS Advanced Adapter

**Funcionalidades:**
- 🌍 **Multi-voice synthesis** com vozes dinâmicas
- 📥 **Automatic model downloading**
- 🎯 **Quality-based voice selection**
- 🔤 **Advanced phoneme processing**
- 🚀 **Batch synthesis optimization**
- 📊 **Performance monitoring**
- 🎛️ **SSML support** (básico)

**Configuração:**
```python
config = {
    'tts_engine': 'piper',
    'piper_executable': None,  # Auto-detect
    'piper_models_directory': None,  # Default: ~/.local/share/piper-voices
    'piper_auto_download': True,
    'piper_cache_size': 5,
    'default_voices': ['pt_BR-faber-medium', 'en_US-lessac-medium']
}
```

## 🚀 Como Usar

### 1. 📦 Instalação de Dependências

```bash
# Dependências básicas
pip install -r requirements.txt

# Para CoquiTTS
pip install TTS torch torchaudio

# Para PiperTTS  
pip install piper-tts
# ou baixe o binário: https://github.com/rhasspy/piper
```

### 2. 🧪 Teste Rápido dos Adaptadores

```bash
# Testar todos os adaptadores
python test_adapters.py

# Ou usar o demo avançado
python demo_podcast_cli.py
```

### 3. 🎙️ Geração de Podcast com Clean Architecture

```python
from src.config.di_container import DIContainer
from src.domain.models.podcast import Podcast
from src.domain.models.character import Character

# Configurar container DI
config = {
    'tts_engine': 'coqui',  # ou 'piper'
    'enable_gpu': True,
    'audio_sample_rate': 22050
}

container = DIContainer(config)
podcast_service = container.create_podcast_generation_service()

# Criar modelos de domínio
podcast = Podcast(...)
characters = [Character(...), ...]

# Gerar podcast
result = podcast_service.generate_podcast(podcast, progress_callback)
```

### 4. 🔄 Compatibilidade Legada

O sistema antigo continua funcionando através do adaptador de compatibilidade:

```python
# Modo legado (ainda funciona)
python generate-podcast.py

# Novo modo (Clean Architecture)
python demo_podcast_cli.py
```

## 🏆 Benefícios da Nova Arquitetura

### ✨ **Separação de Responsabilidades**
- **Domínio:** Models ricos com validações de negócio
- **Aplicação:** Orquestração de casos de uso
- **Infraestrutura:** Implementações técnicas específicas

### 🔄 **Inversão de Dependências**
- Interfaces (Ports) definem contratos
- Implementações (Adapters) são intercambiáveis
- Facilita testes e manutenção

### 🎯 **Models de Domínio Ricos**
```python
# Exemplo: VoiceProfile com validações
voice_profile = VoiceProfile(
    id="ana_voice",
    name="Ana Professional",
    language="pt-BR",
    gender=VoiceGender.FEMALE,
    speaker_wav_path=Path("samples/ana.wav")
)

# Exemplo: SynthesisParams com configurações avançadas
synthesis_params = SynthesisParams(
    temperature=0.7,
    speed=1.0,
    enable_text_splitting=True,
    chunk_size=200,
    overlap_size=20
)
```

### 📊 **Sistema de Monitoramento Integrado**
```python
# Estatísticas automáticas
stats = adapter.get_performance_stats()
print(f"Taxa de sucesso: {stats['success_rate']:.1f}%")
print(f"Tempo médio: {stats['average_synthesis_time']:.2f}s")
print(f"Cache hit rate: {stats['cache_hit_rate']:.1f}%")
```

### 🧪 **Testabilidade**
- Mocks e stubs fáceis via interfaces
- Testes unitários isolados
- Testes de integração limpos

## 🔧 Configurações Avançadas

### 🎛️ AudioConfig Sophisticado
```python
audio_config = AudioConfig(
    sample_rate=22050,
    format=AudioFormat.WAV,
    quality=QualityPreset.HIGH,
    enable_noise_reduction=True,
    enable_normalization=True,
    target_lufs=-23.0,  # Broadcast standard
    max_peak=-3.0
)
```

### 🚀 Synthesis Parameters
```python
synthesis_params = SynthesisParams(
    temperature=0.7,           # Criatividade do modelo
    speed=1.0,                # Velocidade da fala
    enable_text_splitting=True, # Divisão inteligente
    chunk_size=200,           # Tamanho dos chunks
    overlap_size=20           # Sobreposição para suavidade
)
```

## 📈 Performance e Otimizações

### 🔄 **Cache Inteligente**
- Cache de modelos TTS com LRU
- Cache de embeddings de voz
- Cache de sínteses anteriores

### ⚡ **Processamento Otimizado**
- Síntese assíncrona quando possível
- Batch processing para múltiplos chunks
- GPU acceleration automática

### 📊 **Monitoramento em Tempo Real**
- Métricas de performance
- Alertas de qualidade
- Logs estruturados

## 🛠️ Desenvolvimento e Extensão

### 🔌 **Adicionando Novo Adaptador TTS**
```python
class NovoTTSAdapter(ITTSAdapter):
    def initialize(self, config: Dict[str, Any]) -> bool:
        # Implementar inicialização
        pass
    
    def synthesize_chunk(self, text: str, voice_profile: VoiceProfile, params: SynthesisParams) -> np.ndarray:
        # Implementar síntese
        pass
    
    # ... outros métodos obrigatórios
```

### 🧪 **Testes**
```bash
# Testes unitários
python -m pytest tests/unit/

# Testes de integração  
python -m pytest tests/integration/

# Teste específico de adaptadores
python test_adapters.py
```

## 🐛 Troubleshooting

### ❌ **Problemas Comuns**

1. **CoquiTTS não inicializa:**
   ```bash
   pip install --upgrade TTS torch torchaudio
   ```

2. **PiperTTS executable não encontrado:**
   ```bash
   # Instalar via pip
   pip install piper-tts
   
   # Ou baixar binário manualmente
   wget https://github.com/rhasspy/piper/releases/latest/download/piper_linux_x86_64.tar.gz
   ```

3. **Problemas de imports:**
   ```bash
   # Executar da raiz do projeto
   export PYTHONPATH="${PYTHONPATH}:$(pwd)"
   python demo_podcast_cli.py
   ```

4. **GPU não detectada (CoquiTTS):**
   ```python
   config = {'enable_gpu': False}  # Forçar CPU
   ```

### 📝 **Logs Detalhados**
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## 🎯 Próximos Passos

### 🚀 **Roadmap de Melhorias**
- [ ] **SSML Support** completo
- [ ] **Real-time synthesis** streaming
- [ ] **Voice emotion control**
- [ ] **Multi-language mixing** em um podcast
- [ ] **Advanced audio effects** pipeline
- [ ] **Cloud deployment** configuration
- [ ] **API REST** para serviços externos

### 🔄 **Otimizações Planejadas**
- [ ] **Async/await** pattern para síntese
- [ ] **WebSocket** support para real-time
- [ ] **Distributed caching** com Redis
- [ ] **Load balancing** entre múltiplos adapters
- [ ] **Auto-scaling** baseado em demanda

## 📚 Documentação Adicional

- 📖 **[Domain Models](src/domain/models/)** - Documentação dos modelos de domínio
- 🔌 **[TTS Adapters](src/infrastructure/tts_adapters/)** - Guia dos adaptadores
- ⚙️ **[Configuration](src/config/)** - Opções de configuração
- 🧪 **[Testing](test_adapters.py)** - Guia de testes

---

**🎉 A migração para Clean Architecture está completa!** 

A arquitetura agora suporta extensibilidade, testabilidade e manutenibilidade de alto nível, mantendo toda a complexidade e sofisticação necessárias para um sistema de geração de podcasts profissional. 