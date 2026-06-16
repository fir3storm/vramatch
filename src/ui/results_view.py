import customtkinter as ctk

from src.models import CategoryResults, Recommendation


FIT_COLORS = {
    "full_gpu": "#2d8a4e",
    "hybrid": "#b8860b",
    "cpu_only": "#6b7280",
    "too_tight": "#9b2c2c",
}

FIT_LABELS = {
    "full_gpu": "Full GPU",
    "hybrid": "Hybrid",
    "cpu_only": "CPU Only",
    "too_tight": "No Fit",
}


class RecommendationCard(ctk.CTkFrame):
    def __init__(self, master, rec: Recommendation, **kwargs):
        super().__init__(master, corner_radius=10, **kwargs)
        self.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 4))
        header.grid_columnconfigure(1, weight=1)

        rank_lbl = ctk.CTkLabel(
            header,
            text=f"#{rec.rank}",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=28,
        )
        rank_lbl.grid(row=0, column=0, sticky="w")

        name_lbl = ctk.CTkLabel(
            header,
            text=rec.display_name,
            font=ctk.CTkFont(size=15, weight="bold"),
            anchor="w",
        )
        name_lbl.grid(row=0, column=1, sticky="w", padx=(4, 8))

        quality_lbl = ctk.CTkLabel(
            header,
            text=rec.quality_label,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#4ade80" if rec.quality_label == "Excellent" else "gray80",
        )
        quality_lbl.grid(row=0, column=2, sticky="e")

        if rec.no_fit:
            hint = ctk.CTkLabel(
                self,
                text=rec.upgrade_hint,
                font=ctk.CTkFont(size=12),
                text_color="#fbbf24",
                wraplength=520,
                justify="left",
            )
            hint.grid(row=1, column=0, sticky="w", padx=14, pady=(0, 12))
            return

        fit_type = rec.fit_type.value if hasattr(rec.fit_type, "value") else str(rec.fit_type)
        badge_color = FIT_COLORS.get(fit_type, "gray50")
        badge_text = FIT_LABELS.get(fit_type, fit_type)

        meta = ctk.CTkFrame(self, fg_color="transparent")
        meta.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 4))

        quant_lbl = ctk.CTkLabel(meta, text=rec.quantization, font=ctk.CTkFont(size=12))
        quant_lbl.pack(side="left", padx=(0, 12))

        fit_lbl = ctk.CTkLabel(
            meta,
            text=badge_text,
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=badge_color,
        )
        fit_lbl.pack(side="left", padx=(0, 12))

        vram_text = f"~{rec.vram_required_gb} GB required"
        if rec.vram_headroom_gb > 0:
            vram_text += f"  |  {rec.vram_headroom_gb} GB headroom"
        vram_lbl = ctk.CTkLabel(meta, text=vram_text, font=ctk.CTkFont(size=12), text_color="gray70")
        vram_lbl.pack(side="left")

        for i, note in enumerate(rec.notes):
            note_lbl = ctk.CTkLabel(
                self,
                text=f"• {note}",
                font=ctk.CTkFont(size=12),
                text_color="gray80",
                wraplength=560,
                justify="left",
                anchor="w",
            )
            note_lbl.grid(row=2 + i, column=0, sticky="w", padx=14, pady=(0, 2))

        spacer = ctk.CTkLabel(self, text="")
        spacer.grid(row=10, column=0, pady=(0, 8))


class ResultsView(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.tabview = ctk.CTkTabview(self)
        self.tabview.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)
        self.grid_rowconfigure(0, weight=1)

        self._tab_frames: dict[str, ctk.CTkScrollableFrame] = {}

    def update_results(self, results: list[CategoryResults]) -> None:
        self.tabview.destroy()
        self.tabview = ctk.CTkTabview(self)
        self.tabview.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)

        self._tab_frames.clear()

        for cat_result in results:
            tab = self.tabview.add(cat_result.label)
            tab.grid_columnconfigure(0, weight=1)
            scroll = ctk.CTkScrollableFrame(tab, fg_color="transparent")
            scroll.grid(row=0, column=0, sticky="nsew")
            scroll.grid_columnconfigure(0, weight=1)
            tab.grid_rowconfigure(0, weight=1)
            tab.grid_columnconfigure(0, weight=1)

            for i, rec in enumerate(cat_result.recommendations):
                card = RecommendationCard(scroll, rec)
                card.grid(row=i, column=0, sticky="ew", pady=6, padx=4)

            self._tab_frames[cat_result.category] = scroll
