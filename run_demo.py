#!/usr/bin/env python3
"""
Script wrapper para executar o demo_podcast_cli.py com configuração correta de PYTHONPATH
"""

import sys
import os
from pathlib import Path

# Adicionar o diretório raiz do projeto ao PYTHONPATH
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Agora executar o demo
if __name__ == "__main__":
    try:
        import demo_podcast_cli
        demo_podcast_cli.main()
    except Exception as e:
        print(f"❌ Erro executando demo: {e}")
        import traceback
        traceback.print_exc() 