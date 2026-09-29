"""
run_app.py
Ponto de entrada na raiz para execução e empacotamento com PyInstaller.
"""

import sys
from pathlib import Path

# Garante que a raiz do projeto esteja no sys.path
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

# Garante que o Windows vincule o ícone oficial ao processo na barra de tarefas
if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("antigravity.dofuscraftanalyzer.app.1.0")
    except Exception:
        pass

from craft_analyzer.main import main

if __name__ == "__main__":
    main()
