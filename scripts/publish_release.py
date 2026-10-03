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

ROOT_DIR = Path(__file__).resolve().parent.parent

def get_token():
    if len(sys.argv) > 1 and sys.argv[1].startswith("ghp_"):
        return sys.argv[1]
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        return token
    token_file = ROOT_DIR / ".github_token"
    if token_file.exists():
        return token_file.read_text("utf-8").strip()
    return ""

TOKEN = get_token()
TAG = "v1.0.2"
TITLE = "Dofus Craft Analyzer v1.0.2 (Atualização Oficial)"
DESCRIPTION = """## ⚔️ Dofus Craft Analyzer & Stuff Creator v1.0.2

Esta versão traz melhorias críticas de usabilidade, layout e desempenho:

### 🚀 Novidades e Correções da Versão v1.0.2:
* **Distribuição de Categorias Reestruturada:** Novo visual em duas linhas para cada categoria analítica, eliminando sobreposição de textos e garantindo exibição nítida e completa dos valores em Kamas e percentuais.
* **Tabela de Ingredientes Otimizada:** Ajuste proporcional nas colunas para que todas as informações (incluindo preço unitário médio, custo total e status de estoque) caibam perfeitamente na tela em qualquer resolução sem corte horizontal.
* **Mais Espaço e Menos Aperto:** A barra superior e o seletor de itens foram otimizados para oferecer mais altura útil de navegação e busca de receitas.
* **Ícones 100% Offline e Embutidos:** Mais de 21.000 ícones de itens e símbolos das 19 classes agora vêm embutidos diretamente no banco de dados SQLite, funcionando para todos os usuários sem requisições de rede.
* **Layout Responsivo Adaptável:** O painel de cálculos financeiros e o painel de atributos/resistências agora são exibidos imediatamente ao abrir o aplicativo em qualquer resolução de tela, sem necessidade de redimensionamento.
* **Busca Instantânea em Memória:** Pesquisa de equipamentos do Stuff Creator com resposta ultra-rápida (0.1ms).
* **Auto-Atualização Autônoma:** Ao abrir o programa, ele verifica atualizações e atualiza o executável automaticamente.

### 📥 Como Atualizar / Executar:
* **Atualização Automática:** Se você já possui o programa aberto, basta aceitar o prompt de atualização ao iniciar.
* **Download Manual:** Para novas instalações ou atualização manual, baixe **`DofusCraftAnalyzer_v1.0.2.zip`** abaixo.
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


def publish_to_repo(repo_name: str):
    print("=" * 60)
    print(f"🚀 PUBLICANDO RELEASE NO GITHUB: {repo_name}")
    print("=" * 60)

    release_api_url = f"https://api.github.com/repos/{repo_name}/releases"
    release_payload = {
        "tag_name": TAG,
        "target_commitish": "main",
        "name": TITLE,
        "body": DESCRIPTION,
        "draft": False,
        "prerelease": False
    }

    try:
        print(f"\n[1/3] Criando release {TAG} em {repo_name}...")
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
        if a_name in ["DofusCraftAnalyzer_v1.0.2.zip", "DofusCraftAnalyzer.exe"]:
            print(f"🗑️ Removendo asset antigo '{a_name}' (ID: {a_id})...")
            try:
                make_request(f"https://api.github.com/repos/{repo_name}/releases/assets/{a_id}", method="DELETE")
                print(f"  ✅ Removido com sucesso.")
            except Exception as e:
                print(f"  ⚠️ Aviso ao remover {a_name}: {e}")
    
    zip_path = ROOT_DIR / "DofusCraftAnalyzer_v1.0.2.zip"
    exe_path = ROOT_DIR / "DofusCraftAnalyzer.exe"

    print("\n[2/3] Enviando binários para a Release...")
    urls = []
    if zip_path.exists():
        urls.append(upload_asset(upload_url, zip_path, "application/zip"))

    if exe_path.exists():
        urls.append(upload_asset(upload_url, exe_path, "application/vnd.microsoft.portable-executable"))

    print("\n" + "=" * 60)
    print(f"🎉 RELEASE {TAG} PUBLICADA COM SUCESSO EM {repo_name}!")
    print(f"🔗 Página da Release: {release_html_url}")
    for u in urls:
        print(f"📥 Link Direto de Download: {u}")
    print("=" * 60)


def main():
    if not TOKEN:
        print("❌ Nenhum GitHub Token encontrado.")
        print("Execute: python scripts/publish_release.py <SEU_TOKEN_GHP>")
        print("Ou salve seu token no arquivo .github_token")
        sys.exit(1)

    target_repos = [
        "Leonardo3518/dofus-craft-analyzer-releases",
        "Leonardo3518/dofus-craft-analyzer"
    ]
    for r in target_repos:
        try:
            publish_to_repo(r)
        except Exception as e:
            print(f"❌ Erro ao publicar em {r}: {e}")


if __name__ == "__main__":
    main()
