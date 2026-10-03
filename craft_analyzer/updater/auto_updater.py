"""
craft_analyzer/updater/auto_updater.py
Sistema de Atualização Automática Transparente e Autônoma via GitHub Releases.
Inspirado na arquitetura do Projeto Gani com substituição atômica de executável no Windows.
"""

import json
import os
import re
import subprocess
import sys
import threading
import urllib.request
from pathlib import Path
from tkinter import messagebox, ttk
import tkinter as tk
from typing import Optional, Callable

from craft_analyzer.config import ROOT_DIR

# Versão atual do aplicativo
APP_VERSION = "1.0.2"
# Repositório público oficial exclusivo para publicação de Releases e Auto-Update
DEFAULT_GITHUB_REPO = "Leonardo3518/dofus-craft-analyzer-releases"


def parse_version(v_str: str) -> tuple:
    """Extrai números de versão para comparação (ex: 'v1.2.3' -> (1, 2, 3))."""
    nums = re.findall(r"\d+", v_str)
    return tuple(int(n) for n in nums) if nums else (0,)


def is_newer_version(current: str, remote: str) -> bool:
    """Retorna True se a versão remota for estritamente mais recente que a atual."""
    return parse_version(remote) > parse_version(current)


class AutoUpdater:
    """Gerenciador de verificação e aplicação de atualizações do executável."""

    def __init__(self, master_window, repo: str = DEFAULT_GITHUB_REPO):
        self.master = master_window
        self.repo = repo
        self.api_url = f"https://api.github.com/repos/{repo}/releases/latest"

    def cleanup_old_executables(self):
        """Remove arquivos .old temporários deixados por atualizações anteriores."""
        try:
            exe_atual = sys.executable if getattr(sys, "frozen", False) else str(ROOT_DIR / "DofusCraftAnalyzer.exe")
            pasta = os.path.dirname(os.path.abspath(exe_atual))
            for f in os.listdir(pasta):
                if f.endswith(".old") or f.endswith(".new"):
                    try:
                        caminho = os.path.join(pasta, f)
                        os.remove(caminho)
                    except Exception:
                        pass
        except Exception:
            pass

    def check_for_updates_async(self, silencioso: bool = True):
        """Inicia a checagem de versão no GitHub em segundo plano."""
        threading.Thread(target=self._check_worker, args=(silencioso,), daemon=True).start()

    def _check_worker(self, silencioso: bool):
        try:
            req = urllib.request.Request(
                self.api_url,
                headers={"User-Agent": "Dofus-Craft-Analyzer-Updater/1.0"}
            )
            with urllib.request.urlopen(req, timeout=6) as response:
                dados = json.loads(response.read().decode("utf-8"))

            tag_remota = dados.get("tag_name", "").strip()
            if not tag_remota:
                return

            if is_newer_version(APP_VERSION, tag_remota):
                download_url = None
                for asset in dados.get("assets", []):
                    name = asset.get("name", "").lower()
                    if name.endswith(".exe"):
                        download_url = asset.get("browser_download_url")
                        break

                if not download_url:
                    download_url = dados.get("html_url")

                self.master.after(0, lambda: self._prompt_update(tag_remota, download_url))
            else:
                if not silencioso:
                    self.master.after(0, lambda: messagebox.showinfo(
                        "Atualizado",
                        f"Você já está na versão mais recente (v{APP_VERSION})!",
                        parent=self.master
                    ))
        except Exception as e:
            if not silencioso:
                self.master.after(0, lambda: messagebox.showwarning(
                    "Falha ao Verificar",
                    f"Não foi possível consultar atualizações:\n{str(e)[:60]}",
                    parent=self.master
                ))

    def _prompt_update(self, tag_remota: str, download_url: str):
        msg = (
            f"🎉 Uma nova versão do Dofus Craft Analyzer está disponível!\n\n"
            f"• Sua Versão: v{APP_VERSION}\n"
            f"• Nova Versão: {tag_remota}\n\n"
            f"Deseja atualizar agora automaticamente?"
        )
        resp = messagebox.askyesno("Atualização Disponível", msg, parent=self.master)
        if resp:
            self._start_download_and_replace(download_url, tag_remota)

    def _start_download_and_replace(self, download_url: str, tag_remota: str):
        if not download_url.endswith(".exe"):
            import webbrowser
            webbrowser.open(download_url)
            messagebox.showinfo(
                "Página de Download",
                "A página oficial com a nova versão foi aberta no seu navegador!",
                parent=self.master
            )
            return

        prog_win = tk.Toplevel(self.master)
        prog_win.title("Baixando Atualização...")
        prog_win.geometry("380x130")
        prog_win.configure(bg="#11111B")
        prog_win.attributes("-topmost", True)
        prog_win.resizable(False, False)

        lbl = tk.Label(
            prog_win,
            text=f"Baixando versão {tag_remota}...",
            font=("Segoe UI", 10, "bold"),
            fg="#F8F8F2",
            bg="#11111B"
        )
        lbl.pack(pady=(16, 8))

        prog_bar = ttk.Progressbar(prog_win, mode="determinate", length=320)
        prog_bar.pack(pady=6)

        def download_thread():
            try:
                exe_atual = sys.executable if getattr(sys, "frozen", False) else os.path.join(ROOT_DIR, "DofusCraftAnalyzer.exe")
                pasta_exe = os.path.dirname(os.path.abspath(exe_atual))
                arquivo_novo = os.path.join(pasta_exe, "DofusCraftAnalyzer.new")

                req = urllib.request.Request(download_url, headers={"User-Agent": "Dofus-Craft-Analyzer-Updater"})
                with urllib.request.urlopen(req, timeout=50) as resp:
                    total = int(resp.headers.get("content-length", 0))
                    baixado = 0
                    with open(arquivo_novo, "wb") as f_out:
                        while True:
                            bloco = resp.read(65536)
                            if not bloco:
                                break
                            f_out.write(bloco)
                            baixado += len(bloco)
                            if total > 0:
                                pct = int((baixado / total) * 100)
                                self.master.after(0, lambda p=pct: prog_bar.configure(value=p))

                # Substituição atômica no Windows
                def apply_restart():
                    try:
                        prog_win.destroy()
                    except Exception:
                        pass

                    clean_env = {k: v for k, v in os.environ.items() if not k.startswith("_PYI") and not k.startswith("_MEI")}
                    substituido = False

                    try:
                        old_exe = os.path.join(pasta_exe, "DofusCraftAnalyzer.old")
                        if os.path.exists(old_exe):
                            try:
                                os.remove(old_exe)
                            except Exception:
                                pass
                        os.rename(exe_atual, old_exe)
                        os.rename(arquivo_novo, exe_atual)
                        substituido = True
                    except Exception:
                        substituido = False

                    if substituido:
                        try:
                            subprocess.Popen([exe_atual], cwd=pasta_exe, env=clean_env)
                        except Exception:
                            try:
                                os.startfile(exe_atual)
                            except Exception:
                                pass
                        try:
                            self.master.destroy()
                        except Exception:
                            pass
                        sys.exit(0)
                    else:
                        messagebox.showwarning(
                            "Aviso",
                            "O arquivo novo foi baixado, mas não pôde substituir o executável em execução.\n"
                            "Ele foi salvo como 'DofusCraftAnalyzer.new'. Renomeie-o manualmente.",
                            parent=self.master
                        )

                self.master.after(0, apply_restart)

            except Exception as ex:
                self.master.after(0, lambda: messagebox.showerror(
                    "Erro no Download",
                    f"Falha ao baixar nova versão:\n{str(ex)}",
                    parent=prog_win
                ))

        threading.Thread(target=download_thread, daemon=True).start()
