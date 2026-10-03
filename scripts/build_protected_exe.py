"""
scripts/build_protected_exe.py
Compila o executável do Dofus Craft Analyzer com criptografia de bytecode (PyArmor)
e empacotamento standalone do Windows (PyInstaller).
"""

import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass


def build():
    print("=" * 65)
    print("🛡️ COMPILANDO EXECUTÁVEL PROTEGIDO & CRIPTOGRAFADO (PYARMOR)")
    print("=" * 65)

    obf_dir = ROOT_DIR / "obf_build"
    if obf_dir.exists():
        shutil.rmtree(obf_dir, ignore_errors=True)

    # 1. Criptografia via PyArmor do pacote de regras de negócio craft_analyzer
    print("\n[1/4] Criptografando código-fonte completo via PyArmor...")
    cmd_obf = [
        "pyarmor", "gen", "-r", "-O", str(obf_dir),
        str(ROOT_DIR / "craft_analyzer")
    ]
    res = subprocess.run(cmd_obf, cwd=ROOT_DIR)
    if res.returncode != 0:
        print("❌ Falha na criptografia com PyArmor.")
        sys.exit(1)

    # 2. Escrever especificação PyInstaller dedicada para código protegido
    spec_content = f'''# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all
from pathlib import Path

ROOT_DIR = Path(r"{str(ROOT_DIR)}")
OBF_DIR = Path(r"{str(obf_dir)}")

datas = []
binaries = []
hiddenimports = []

# Coletar todas as dependências críticas (sqlite3, customtkinter, PIL, etc.)
for pkg in ['customtkinter', 'sqlite3', 'PIL', 'openpyxl', 'pandas', 'darkdetect']:
    try:
        tmp_ret = collect_all(pkg)
        datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
    except Exception:
        pass

# Assets & Configs
datas += [
    (str(ROOT_DIR / 'assets'), 'assets'),
    (str(ROOT_DIR / 'license_config.json'), '.'),
    (str(ROOT_DIR / 'servers_config.json'), '.'),
    (str(ROOT_DIR / 'crafting_database.db'), '.'),
]

# PyArmor Runtime & Pacote Criptografado
binaries += [(str(OBF_DIR / 'pyarmor_runtime_000000' / 'pyarmor_runtime.pyd'), 'pyarmor_runtime_000000')]
datas += [(str(OBF_DIR / 'craft_analyzer'), 'craft_analyzer')]
hiddenimports += [
    'sqlite3', '_sqlite3',
    'json', 'csv', 'urllib', 'urllib.request', 'urllib.parse', 'urllib.error',
    'hashlib', 'hmac', 'base64', 'ctypes', 'logging', 'threading', 'secrets',
    'string', 're', 'math', 'shutil', 'subprocess',
    'pyarmor_runtime_000000', 'craft_analyzer'
]

a = Analysis(
    [str(ROOT_DIR / 'run_app.py')],
    pathex=[str(OBF_DIR), str(ROOT_DIR)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={{}},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='DofusCraftAnalyzer',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ROOT_DIR / 'assets' / 'icon.ico'),
)
'''

    spec_path = ROOT_DIR / "DofusCraftAnalyzer_protected.spec"
    with open(spec_path, "w", encoding="utf-8") as f:
        f.write(spec_content)

    # 3. Compilar executável com PyInstaller
    print("\n[2/4] Empacotando executável binário final com PyInstaller...")
    cmd_build = [
        sys.executable, "-m", "PyInstaller", "--clean", str(spec_path)
    ]
    res_build = subprocess.run(cmd_build, cwd=ROOT_DIR)
    if res_build.returncode != 0:
        print("❌ Falha no empacotamento com PyInstaller.")
        sys.exit(1)

    # 4. Copiar executável compilado para a raiz
    dist_exe = ROOT_DIR / "dist" / "DofusCraftAnalyzer.exe"
    root_exe = ROOT_DIR / "DofusCraftAnalyzer.exe"
    if dist_exe.exists():
        print("\n[3/5] Atualizando executável oficial na raiz...")
        shutil.copy2(dist_exe, root_exe)
        print(f"✅ Executável atualizado com sucesso: {root_exe}")

    # 5. Criar ZIP oficial atualizado para distribuição aos clientes
    print("\n[4/5] Empacotando DofusCraftAnalyzer_v1.0.1.zip para distribuição...")
    import zipfile
    zip_path = ROOT_DIR / "DofusCraftAnalyzer_v1.0.1.zip"
    files_to_zip = [
        "DofusCraftAnalyzer.exe",
        "crafting_database.db",
        "license_config.json",
        "servers_config.json",
        "Executar_Craft_Analyzer.bat"
    ]
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for fname in files_to_zip:
            fpath = ROOT_DIR / fname
            if fpath.exists():
                zf.write(fpath, arcname=fname)
                print(f"  + Adicionado ao ZIP: {fname}")
    print(f"✅ Pacote ZIP atualizado com sucesso: {zip_path.stat().st_size / (1024*1024):.1f} MB")

    # Limpeza de arquivos temporários de build
    print("\n[5/5] Limpando diretórios temporários...")
    if obf_dir.exists():
        shutil.rmtree(obf_dir, ignore_errors=True)
    if spec_path.exists():
        spec_path.unlink()

    print("\n" + "=" * 65)
    print("🎉 SUCESSO! Executável e ZIP atualizados e prontos para distribuição.")
    print("=" * 65)


if __name__ == "__main__":
    build()
