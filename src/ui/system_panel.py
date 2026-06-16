import customtkinter as ctk

from src.models import CategoryResults, HardwareProfile, HardwareTier


TIER_LABELS = {
    HardwareTier.ENTRY: "Entry",
    HardwareTier.HOBBYIST: "Hobbyist",
    HardwareTier.POWER: "Power User",
    HardwareTier.WORKSTATION: "Workstation",
    HardwareTier.CPU_ONLY: "CPU Only",
}

FIT_MODE_LABELS = {
    "full_gpu": "Full GPU",
    "hybrid": "Hybrid Offload",
    "cpu_only": "CPU Only",
}


def _format_gb(value: float) -> str:
    if value >= 1:
        return f"{value:.1f} GB"
    return f"{value * 1024:.0f} MB"


class SystemPanel(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.grid_columnconfigure((0, 1, 2, 3), weight=1)

        title = ctk.CTkLabel(self, text="System Overview", font=ctk.CTkFont(size=18, weight="bold"))
        title.grid(row=0, column=0, columnspan=4, sticky="w", padx=16, pady=(12, 8))

        self._cards: dict[str, ctk.CTkFrame] = {}
        labels = ["GPU", "VRAM", "RAM", "CPU"]
        for i, label in enumerate(labels):
            card = self._make_card(label)
            card.grid(row=1, column=i, padx=8, pady=8, sticky="nsew")
            self._cards[label.lower()] = card

        self.tier_label = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=13))
        self.tier_label.grid(row=2, column=0, columnspan=4, sticky="w", padx=16, pady=(0, 12))

    def _make_card(self, title: str) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self, corner_radius=10)
        frame.grid_columnconfigure(0, weight=1)
        heading = ctk.CTkLabel(frame, text=title, font=ctk.CTkFont(size=12), text_color="gray70")
        heading.grid(row=0, column=0, padx=12, pady=(10, 2), sticky="w")
        value = ctk.CTkLabel(frame, text="—", font=ctk.CTkFont(size=15, weight="bold"), wraplength=160)
        value.grid(row=1, column=0, padx=12, pady=(0, 10), sticky="w")
        frame.value_label = value
        return frame

    def update_profile(self, profile: HardwareProfile) -> None:
        gpu_name = profile.gpu.name if profile.gpu else "No dedicated GPU"
        if len(gpu_name) > 28:
            gpu_name = gpu_name[:25] + "..."

        self._cards["gpu"].value_label.configure(text=gpu_name)
        self._cards["vram"].value_label.configure(
            text=_format_gb(profile.vram_gb) if profile.gpu else "N/A"
        )
        self._cards["ram"].value_label.configure(text=_format_gb(profile.ram_total_gb))
        cpu_short = profile.cpu_model
        if len(cpu_short) > 20:
            cpu_short = cpu_short[:17] + "..."
        self._cards["cpu"].value_label.configure(
            text=f"{cpu_short}\n{profile.cpu_cores_physical}c / {profile.cpu_threads}t"
        )

        tier = TIER_LABELS.get(profile.hardware_tier, str(profile.hardware_tier))
        mode = FIT_MODE_LABELS.get(profile.fit_mode.value, profile.fit_mode.value)
        self.tier_label.configure(
            text=f"Hardware tier: {tier}  |  Inference mode: {mode}  |  Free disk: {_format_gb(profile.disk_free_gb)}"
        )
