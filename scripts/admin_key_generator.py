"""
scripts/admin_key_generator.py
Utilitário para gerar chaves de licença no formato DOFT-XXXX-XXXX-XXXX.
Permite copiar e colar na planilha ou injetar diretamente via API do Google Apps Script.
"""

import json
from pathlib import Path
import secrets
import string
import sys
from datetime import datetime
import requests


def generate_single_key(prefix: str = "DOFT") -> str:
    alphabet = string.ascii_uppercase + "23456789"  # Sem 0, O, 1, I para evitar confusão visual
    part1 = "".join(secrets.choice(alphabet) for _ in range(4))
    part2 = "".join(secrets.choice(alphabet) for _ in range(4))
    part3 = "".join(secrets.choice(alphabet) for _ in range(4))
    return f"{prefix}-{part1}-{part2}-{part3}"


def get_configured_api_url() -> str:
    config_file = Path(__file__).parent.parent / "license_config.json"
    if config_file.exists():
        try:
            with open(config_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("api_url", "").strip()
        except Exception:
            pass
    return ""


def main():
    print("=" * 60)
    print("🔑 GERADOR DE CHAVES DE LICENÇA - DOFUS CRAFT ANALYZER")
    print("=" * 60)

    try:
        qty_input = input("Quantas chaves deseja gerar? [Padrão: 5]: ").strip()
        qty = int(qty_input) if qty_input else 5
    except ValueError:
        qty = 5

    try:
        days_input = input("Duração padrão em dias de cada chave? [Padrão: 30]: ").strip()
        days = int(days_input) if days_input else 30
    except ValueError:
        days = 30

    client_prefix = input("Identificador inicial do cliente (ou deixe vazio): ").strip()

    today_str = datetime.now().strftime("%Y-%m-%d")
    keys_list = []

    print("\n📋 Formato de texto para copiar e colar manualmente na planilha:")
    print("-" * 60)
    print("Chave\tCliente\tDias\tData Criacao\tHWID Vinculado\tData Ativacao\tData Expiracao\tStatus\tObservacoes")
    print("-" * 60)

    for i in range(1, qty + 1):
        key = generate_single_key()
        client_name = f"{client_prefix} #{i}" if client_prefix else "Disponível"
        print(f"{key}\t{client_name}\t{days}\t{today_str}\t\t\t\tAtiva\tGerado via CLI")
        keys_list.append({
            "key": key,
            "cliente": client_name,
            "dias": days,
            "observacoes": "Gerado via admin_key_generator"
        })

    print("-" * 60)
    print(f"✅ {qty} chaves geradas!")

    api_url = get_configured_api_url()
    if api_url:
        send_choice = input("\nDeseja injetar essas chaves direto na planilha via API? [s/N]: ").strip().lower()
        if send_choice in ("s", "sim", "y", "yes"):
            print("⏳ Enviando chaves para o Google Sheets...")
            try:
                payload = {
                    "action": "admin_add_keys",
                    "keys": keys_list
                }
                r1 = requests.post(api_url, json=payload, allow_redirects=False, timeout=20)
                if r1.status_code in (301, 302, 303, 307, 308):
                    loc = r1.headers.get("Location")
                    if loc:
                        r2 = requests.get(loc, timeout=20)
                        res = r2.json()
                        print(f"🎉 Resposta da Planilha: {res.get('message', res)}")
                    else:
                        print("Erro: Redirecionamento sem Location.")
                else:
                    print("Resposta:", r1.text)
            except Exception as e:
                print(f"Falha ao enviar chaves: {e}")


if __name__ == "__main__":
    main()
