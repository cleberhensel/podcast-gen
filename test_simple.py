#!/usr/bin/env python3
"""
🧪 TESTE SIMPLIFICADO - CoquiTTS
Teste mínimo para verificar se CoquiTTS está funcionando
"""

import logging
import sys

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def test_coqui_basic():
    """Teste básico do CoquiTTS"""
    logger.info("🔬 Teste básico CoquiTTS...")
    
    try:
        # Importar diretamente só o que precisamos
        from src.infrastructure.tts_adapters.coqui_adapter import CoquiTTSAdapter
        
        logger.info("✅ Import bem-sucedido")
        
        # Criar adaptador (modo CPU para simplicidade)
        adapter = CoquiTTSAdapter(enable_gpu=False, model_cache_size=1)
        logger.info("✅ Adaptador criado")
        
        # Configuração mínima
        config = {
            'synthesis_timeout': 30.0,
            'max_text_length': 100,
            'enable_gpu': False
        }
        
        # Tentar inicializar
        logger.info("🔧 Inicializando adaptador...")
        success = adapter.initialize(config)
        
        if success:
            logger.info("✅ Inicialização bem-sucedida")
            
            # Mostrar informações básicas
            info = adapter.get_engine_info()
            logger.info(f"   Engine: {info.get('name', 'N/A')}")
            logger.info(f"   Device: {info.get('device', 'N/A')}")
            logger.info(f"   Disponível: {adapter.is_available()}")
            
            return True
        else:
            logger.error("❌ Falha na inicialização")
            return False
            
    except Exception as e:
        logger.error(f"❌ Erro: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Função principal"""
    logger.info("🚀 Iniciando teste simplificado")
    
    success = test_coqui_basic()
    
    if success:
        logger.info("🎉 Teste passou!")
        sys.exit(0)
    else:
        logger.error("❌ Teste falhou!")
        sys.exit(1)

if __name__ == "__main__":
    main() 