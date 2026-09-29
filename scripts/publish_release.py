"""
scripts/publish_release.py
Cria a release oficial v1.0.0 no GitHub e faz o upload dos binários protegidos.
"""

import json
import os
from pathlib import Path
import sys
import urllib.request
import urllib.parse
import urllib.error

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

TOKEN = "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"
REPO = "Leonardo3518/dofus-craft-analyzer-releases"
TAG = "v1.0.0"
TITLE = "Dofus Craft Analyzer v1.0.0 (Oficial)"
DESCRIPTION = """## ⚔️ Dofus Craft Analyzer & Stuff Creator v1.0.0

Versão inicial de distribuição do Dofus Craft Analyzer.

### 🚀 Funcionalidades Incluídas:
* **Simulador de Artesanato & Decomposição de Lotes (1, 10, 100, 1.000):** Cálculo exato de custos de insumos no HDV.
* **Stuff Creator Completo:** Montador de equipamentos, cálculo de resistências elementais (teto 50%) e bônus de panóplia.
* **Análise Econômica:** Comparativo direto entre Custo de Fabricação e Preço de Loja (HDV) com cálculo de economia.
* **Ranking de Lucros com Carregamento Rápido:** Consulta suave sem travamentos ou reconstrução de tela.
* **Sincronização Online Multi-Servidor:** Cotações atualizadas diretamente de planilhas online por servidor.
* **Proteção de Bytecode:** Binários compilados com ofuscação avançada (PyArmor).

### 📥 Como Instalar / Executar:
1. Baixe o arquivo **`DofusCraftAnalyzer_v1.0.0.zip`** abaixo.
2. Extraia para qualquer pasta no seu computador.
3. Dê dois cliques em **`DofusCraftAnalyzer.exe`** para iniciar!
"""

ROOT_DIR = Path(__file__).resolve().parent.parent


def make_request(url, method="GET", data=None, headers=None):
    if headers is None:
        headers = {}
    headers["Authorization"] = f"token {TOKEN}"
    headers["User-Agent"] = "DofusReleasePublisher/1.0"
    
    body = None
    if data is not None:
        if isinstance(data, (dict, list)):
            body = json.dumps(data).encode("utf-8")
            headers["Content-Type"] = "application/json"
        elif isinstance(data, bytes):
            body = data

    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    with urllib.request.urlopen(req) as resp:
        content = resp.read()
        if resp.headers.get_content_type() == "application/json":
            return json.loads(content.decode("utf-8"))
        return content


def upload_asset(upload_url_template, file_path: Path, content_type="application/octet-stream"):
    base_url = upload_url_template.split("{")[0]
    filename = file_path.name
    full_url = f"{base_url}?name={urllib.parse.quote(filename)}"
    
    file_size_mb = file_path.stat().st_size / (1024 * 1024)
    print(f"  -> Fazendo upload de {filename} ({file_size_mb:.1f} MB)... Aguarde...")
    
    with open(file_path, "rb") as f:
        file_bytes = f.read()

    headers = {
        "Content-Type": content_type,
        "Content-Length": str(len(file_bytes))
    }
    resp = make_request(full_url, method="POST", data=file_bytes, headers=headers)
    print(f"  ✅ Upload concluído: {resp.get('browser_download_url')}")
    return resp.get("browser_download_url")


def main():
    print("=" * 60)
    print(f"🚀 PUBLICANDO RELEASE NO GITHUB: {REPO}")
    print("=" * 60)

    # 1. Cria ou obtém a release
    release_api_url = f"https://api.github.com/repos/{REPO}/releases"
    
    release_payload = {
        "tag_name": TAG,
        "target_commitish": "main",
        "name": TITLE,
        "body": DESCRIPTION,
        "draft": False,
        "prerelease": False
    }

    try:
        print(f"\n[1/3] Criando release {TAG}...")
        rel = make_request(release_api_url, method="POST", data=release_payload)
        print(f"✅ Release criada com sucesso! ID: {rel.get('id')}")
    except urllib.error.HTTPError as e:
        if e.code == 422:
            print("ℹ️ Release já existente. Obtendo release existente...")
            rel = make_request(f"{release_api_url}/tags/{TAG}")
        else:
            raise

    upload_url = rel.get("upload_url")
    release_html_url = rel.get("html_url")

    # Remove assets anteriores se já existirem para permitir atualização atômica
    for a in rel.get("assets", []):
        a_id = a.get("id")
        a_name = a.get("name")
        if a_name in ["DofusCraftAnalyzer_v1.0.0.zip", "DofusCraftAnalyzer.exe"]:
            print(f"🗑️ Removendo asset antigo '{a_name}' (ID: {a_id})...")
            try:
                make_request(f"https://api.github.com/repos/{REPO}/releases/assets/{a_id}", method="DELETE")
                print(f"  ✅ Removido com sucesso.")
            except Exception as e:
                print(f"  ⚠️ Aviso ao remover {a_name}: {e}")
    
    # 2. Upload do ZIP completo
    zip_path = ROOT_DIR / "DofusCraftAnalyzer_v1.0.0.zip"
    exe_path = ROOT_DIR / "DofusCraftAnalyzer.exe"

    print("\n[2/3] Enviando binários para a Release...")
    urls = []
    if zip_path.exists():
        urls.append(upload_asset(upload_url, zip_path, "application/zip"))

    # 3. Upload do EXE avulso
    if exe_path.exists():
        urls.append(upload_asset(upload_url, exe_path, "application/vnd.microsoft.portable-executable"))

    print("\n" + "=" * 60)
    print("🎉 RELEASE PUBLICADA COM SUCESSO!")
    print(f"🔗 Página da Release: {release_html_url}")
    for u in urls:
        print(f"📥 Link Direto de Download: {u}")
    print("=" * 60)


if __name__ == "__main__":
    main()
