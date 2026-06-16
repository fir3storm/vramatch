import threading

import customtkinter as ctk

from src.engine.recommender import recommend
from src.hardware.scanner import scan_hardware
from src.models import CategoryResults, HardwareProfile
from src.ui.results_view import ResultsView
from src.ui.system_panel import SystemPanel


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("VRAMatch")
        self.geometry("900x700")
        self.minsize(760, 600)

        ctk.set_appearance_mode("system")
        ctk.set_default_color_theme("blue")

        self.grid_rowconfigure(3, weight=1)
        self.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 4))
        header.grid_columnconfigure(0, weight=1)

        title = ctk.CTkLabel(
            header,
            text="VRAMatch",
            font=ctk.CTkFont(size=22, weight="bold"),
        )
        title.grid(row=0, column=0, sticky="w")

        self.rescan_btn = ctk.CTkButton(header, text="Rescan", width=100, command=self._on_rescan)
        self.rescan_btn.grid(row=0, column=1, sticky="e")

        self.status_label = ctk.CTkLabel(
            self,
            text="Scanning hardware...",
            font=ctk.CTkFont(size=12),
            text_color="gray60",
        )
        self.status_label.grid(row=1, column=0, sticky="w", padx=16, pady=(0, 4))

        self.system_panel = SystemPanel(self)
        self.system_panel.grid(row=2, column=0, sticky="ew", padx=8, pady=(4, 0))

        self.results_view = ResultsView(self)
        self.results_view.grid(row=3, column=0, sticky="nsew", padx=4, pady=4)

        self._profile: HardwareProfile | None = None
        self.after(100, self._run_scan)

    def _on_rescan(self) -> None:
        self.rescan_btn.configure(state="disabled")
        self.status_label.configure(text="Scanning hardware...")
        threading.Thread(target=self._scan_thread, daemon=True).start()

    def _run_scan(self) -> None:
        threading.Thread(target=self._scan_thread, daemon=True).start()

    def _scan_thread(self) -> None:
        try:
            profile = scan_hardware()
            results = recommend(profile)
            self.after(0, lambda: self._apply_results(profile, results))
        except Exception as exc:
            self.after(0, lambda: self._show_error(str(exc)))

    def _apply_results(self, profile: HardwareProfile, results: list[CategoryResults]) -> None:
        self._profile = profile
        self.system_panel.update_profile(profile)
        self.results_view.update_results(results)
        self.status_label.configure(text="Scan complete.")
        self.rescan_btn.configure(state="normal")

    def _show_error(self, message: str) -> None:
        self.status_label.configure(text=f"Error: {message}")
        self.rescan_btn.configure(state="normal")


def run() -> None:
    app = App()
    app.mainloop()
