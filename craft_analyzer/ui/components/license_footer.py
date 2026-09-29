"""
craft_analyzer/ui/components/license_footer.py
Rodapé da Janela Principal com Entrada de Chave de Licença,
Exibição do Tempo de Assinatura Restante, HWID e Cópia Rápida para Área de Transferência.
"""

import threading
from typing import Callable, Optional
import customtkinter as ctk
from tkinter import messagebox, simpledialog

from craft_analyzer.licensing.client import LicenseClient
from craft_analyzer.licensing.models import LicenseInfo, LicenseStatus


class LicenseFooter(ctk.CTkFrame):
    """Barra de rodapé com gerenciamento visual de licença e tempo de assinatura."""

    def __init__(self, parent, license_client: LicenseClient, on_license_updated: Optional[Callable[[LicenseInfo], None]] = None, **kwargs):
        super().__init__(parent, height=44, corner_radius=0, fg_color=("#E5E7EB", "#11111B"), **kwargs)
        self.client = license_client
        self.on_license_updated = on_license_updated

        self.pack_propagate(False)
        self._current_info: Optional[LicenseInfo] = None
        self._build_ui()
        # Verificação inicial em segundo plano e agendamento de atualização ao vivo
        self.after(500, self._initial_check_async)
        self.after(30000, self._tick_countdown)

    def _build_ui(self):
        # 1. Lado Esquerdo: Campo de Chave e Botão Ativar
        left_box = ctk.CTkFrame(self, fg_color="transparent")
        left_box.pack(side="left", padx=15, pady=6)

        lbl_key = ctk.CTkLabel(
            left_box,
            text="🔑 Licença:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=("#374151", "#D1D5DB")
        )
        lbl_key.pack(side="left", padx=(0, 6))

        self.entry_key = ctk.CTkEntry(
            left_box,
            placeholder_text="DOFT-XXXX-XXXX-XXXX",
            width=210,
            height=28,
            font=ctk.CTkFont(family="Consolas", size=11, weight="bold")
        )
        self.entry_key.pack(side="left", padx=(0, 6))
        self.entry_key.bind("<Return>", lambda e: self.handle_activate())

        self.btn_activate = ctk.CTkButton(
            left_box,
            text="Ativar / Renovar",
            width=110,
            height=28,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            command=self.handle_activate
        )
        self.btn_activate.pack(side="left", padx=(0, 6))

        self.btn_buy = ctk.CTkButton(
            left_box,
            text="🛒 Adquirir Chave",
            width=115,
            height=28,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#059669",
            hover_color="#047857",
            command=self._handle_buy_click
        )
        self.btn_buy.pack(side="left", padx=(0, 10))

        # 2. Lado Direito: HWID e Configurações de API
        right_box = ctk.CTkFrame(self, fg_color="transparent")
        right_box.pack(side="right", padx=15, pady=6)

        hwid_short = self.client.hwid
        self.btn_copy_hwid = ctk.CTkButton(
            right_box,
            text=f"💻 HWID: {hwid_short[:16]}... [Copiar]",
            width=160,
            height=28,
            font=ctk.CTkFont(family="Consolas", size=10),
            fg_color=("#D1D5DB", "#1E1E2E"),
            hover_color=("#9CA3AF", "#313244"),
            text_color=("#111827", "#CDD6F4"),
            command=self._copy_hwid_to_clipboard
        )
        self.btn_copy_hwid.pack(side="right", padx=(8, 0))

        # Botão discreto para configurar URL da API / Planilha
        self.btn_config_api = ctk.CTkButton(
            right_box,
            text="⚙️",
            width=28,
            height=28,
            font=ctk.CTkFont(size=12),
            fg_color="transparent",
            hover_color=("#D1D5DB", "#313244"),
            command=self._configure_api_url
        )
        self.btn_config_api.pack(side="right", padx=(4, 0))

        # 3. Centro: Badge de Status da Assinatura
        self.badge_frame = ctk.CTkFrame(
            self,
            height=28,
            corner_radius=6,
            fg_color=("#F3F4F6", "#181825")
        )
        self.badge_frame.pack(side="right", padx=(10, 10), pady=6)

        self.lbl_status = ctk.CTkLabel(
            self.badge_frame,
            text="Verificando licença...",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#9CA3AF",
            padx=10
        )
        self.lbl_status.pack(fill="both", expand=True)

    def _initial_check_async(self):
        """Verifica a licença em background ao iniciar a aplicação."""
        def worker():
            info = self.client.check_license()
            self.after(0, lambda: self._update_ui_state(info))

        threading.Thread(target=worker, daemon=True).start()

    def handle_activate(self):
        """Dispara a ativação de uma nova chave."""
        raw_key = self.entry_key.get().strip().upper()
        if not raw_key:
            messagebox.showwarning("Aviso", "Por favor, digite ou cole a chave de licença.", parent=self)
            return

        self.btn_activate.configure(text="Ativando...", state="disabled")
        self.entry_key.configure(state="disabled")

        def worker():
            info = self.client.activate_key(raw_key)
            self.after(0, lambda: self._on_activation_finished(info))

        threading.Thread(target=worker, daemon=True).start()

    def _on_activation_finished(self, info: LicenseInfo):
        self.btn_activate.configure(text="Ativar / Renovar", state="normal")
        self.entry_key.configure(state="normal")
        self._update_ui_state(info)

        if info.is_valid:
            messagebox.showinfo("Assinatura Ativada", f"✅ {info.message}\n\nTempo restante: {info.time_remaining_formatted}.", parent=self)
        else:
            messagebox.showerror("Erro de Ativação", f"❌ {info.message}", parent=self)

    def _tick_countdown(self):
        """Atualiza periodicamente o tempo restante no formato DD/HH/MM sem bater na rede."""
        if hasattr(self, "_current_info") and self._current_info and self._current_info.is_valid:
            if self._current_info.status == LicenseStatus.ACTIVE:
                self.lbl_status.configure(text=f"🟢 Assinatura Ativa: {self._current_info.time_remaining_formatted} restantes")
            elif self._current_info.status == LicenseStatus.EXPIRING_SOON:
                self.lbl_status.configure(text=f"🟡 Assinatura Expirando: {self._current_info.time_remaining_formatted} restantes")
            else:
                self._update_ui_state(self._current_info)
        self.after(30000, self._tick_countdown)

    def _update_ui_state(self, info: LicenseInfo):
        """Atualiza o badge e o campo da chave de acordo com o status."""
        self._current_info = info
        if info.key and not self.entry_key.get():
            self.entry_key.delete(0, "end")
            self.entry_key.insert(0, info.key)

        status = info.status

        if status == LicenseStatus.ACTIVE:
            txt = f"🟢 Assinatura Ativa: {info.time_remaining_formatted} restantes"
            bg_color = ("#D1FAE5", "#064E3B")
            fg_color = ("#065F46", "#34D399")
        elif status == LicenseStatus.EXPIRING_SOON:
            txt = f"🟡 Assinatura Expirando: {info.time_remaining_formatted} restantes"
            bg_color = ("#FEF3C7", "#78350F")
            fg_color = ("#92400E", "#FBBF24")
        elif status == LicenseStatus.EXPIRED:
            txt = "🔴 Assinatura Expirada - Renove sua Chave"
            bg_color = ("#FEE2E2", "#7F1D1D")
            fg_color = ("#991B1B", "#F87171")
        elif status == LicenseStatus.HWID_MISMATCH:
            txt = "⚠️ Chave Vinculada a Outro Computador"
            bg_color = ("#FEE2E2", "#7F1D1D")
            fg_color = ("#991B1B", "#F87171")
        elif status == LicenseStatus.REVOKED:
            txt = "⛔ Licença Bloqueada pelo Administrador"
            bg_color = ("#FEE2E2", "#7F1D1D")
            fg_color = ("#991B1B", "#F87171")
        elif status == LicenseStatus.NETWORK_ERROR:
            txt = "⚠️ Servidor de Autenticação Offline"
            bg_color = ("#F3F4F6", "#313244")
            fg_color = ("#4B5563", "#BAC2DE")
        else:
            txt = "⚪ Sem Licença Ativa (Insira sua chave)"
            bg_color = ("#F3F4F6", "#1E1E2E")
            fg_color = ("#6B7280", "#A6ADC8")

        self.badge_frame.configure(fg_color=bg_color)
        self.lbl_status.configure(text=txt, text_color=fg_color)

        if self.on_license_updated:
            self.on_license_updated(info)

    def _copy_hwid_to_clipboard(self):
        """Copia o HWID completo da máquina para a área de transferência."""
        self.clipboard_clear()
        self.clipboard_append(self.client.hwid)
        original_text = self.btn_copy_hwid.cget("text")
        self.btn_copy_hwid.configure(text="✅ HWID Copiado!", fg_color="#059669")
        self.after(2000, lambda: self.btn_copy_hwid.configure(text=original_text, fg_color=("#D1D5DB", "#1E1E2E")))

    def _configure_api_url(self):
        """Permite ao administrador ou desenvolvedor atualizar a URL do Google Apps Script."""
        current_url = self.client.api_url or ""
        new_url = simpledialog.askstring(
            "Configuração do Servidor de Licenças",
            "URL da API do Google Apps Script (termina em /exec):\n(Deixe em branco para usar chave de teste local)",
            initialvalue=current_url,
            parent=self
        )
        if new_url is not None:
            self.client.set_api_url(new_url)
            self._initial_check_async()

    def _handle_buy_click(self):
        """Abre o link de compra/suporte para o cliente adquirir ou renovar a assinatura."""
        buy_url = self.client.get_buy_url()
        if buy_url and buy_url.startswith("http"):
            import webbrowser
            webbrowser.open(buy_url)
        else:
            messagebox.showinfo(
                "Adquirir Licença",
                "Para adquirir ou renovar sua chave de assinatura:\n\n"
                "1. Entre em contato com o administrador ou suporte no Discord/WhatsApp.\n"
                "2. Envie o seu HWID exibido no rodapé.\n"
                "3. Você receberá sua chave no formato DOFT-XXXX-XXXX-XXXX para ativar!",
                parent=self
            )
