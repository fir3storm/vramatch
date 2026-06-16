from __future__ import annotations

import json
from pathlib import Path

from src.engine.fit import pick_best_quantization, score_fit
from src.models import (
    ALL_USE_CASES,
    CategoryResults,
    HardwareProfile,
    ModelEntry,
    Recommendation,
    USE_CASE_LABELS,
)

CATALOG_PATH = Path(__file__).resolve().parents[2] / "data" / "models.json"


def load_catalog() -> list[ModelEntry]:
    with open(CATALOG_PATH, encoding="utf-8") as f:
        raw = json.load(f)
    return [ModelEntry.model_validate(item) for item in raw]


def _upgrade_hint(category: str, profile: HardwareProfile) -> str:
    if profile.hardware_tier.value == "cpu_only":
        return "Add a dedicated GPU with at least 8 GB VRAM for practical local LLM hosting."
    if profile.vram_gb < 8:
        return "Upgrade to 12–16 GB VRAM to run 14B models comfortably."
    if profile.vram_gb < 16:
        return "Upgrade to 24 GB VRAM for 32B-class models in this category."
    return "Consider 48 GB+ VRAM or 64 GB RAM for 70B-class models."


def recommend_for_category(
    profile: HardwareProfile,
    category: str,
    catalog: list[ModelEntry],
    top_n: int = 3,
) -> CategoryResults:
    label = USE_CASE_LABELS.get(category, category.title())
    candidates: list[Recommendation] = []

    for model in catalog:
        if category not in model.use_cases:
            continue
        fit = pick_best_quantization(profile, model, category)
        if fit is None:
            continue
        score = score_fit(fit, model)
        notes = [model.notes] if model.notes else []
        if fit.fit_type.value == "hybrid":
            notes.append("Uses GPU + system RAM offload; expect slower inference.")
        if fit.fit_type.value == "cpu_only":
            notes.append("CPU-only inference; expect low tokens per second.")

        candidates.append(
            Recommendation(
                category=category,
                rank=0,
                model_id=model.id,
                display_name=model.display_name,
                quantization=fit.quantization,
                fit_type=fit.fit_type,
                vram_required_gb=round(fit.vram_required_gb, 1),
                vram_headroom_gb=round(fit.vram_headroom_gb, 1),
                quality_label=fit.quality_label,
                notes=notes,
                score=score,
            )
        )

    candidates.sort(key=lambda r: r.score, reverse=True)
    top = candidates[:top_n]
    for i, rec in enumerate(top, start=1):
        rec.rank = i

    if not top:
        from src.models import FitType

        top = [
            Recommendation(
                category=category,
                rank=1,
                model_id="",
                display_name="No suitable model found",
                quantization="—",
                fit_type=FitType.TOO_TIGHT,
                vram_required_gb=0,
                vram_headroom_gb=0,
                quality_label="N/A",
                notes=["Your hardware is too constrained for models in this category."],
                no_fit=True,
                upgrade_hint=_upgrade_hint(category, profile),
            )
        ]

    return CategoryResults(category=category, label=label, recommendations=top)


def recommend(profile: HardwareProfile) -> list[CategoryResults]:
    catalog = load_catalog()
    return [recommend_for_category(profile, cat, catalog) for cat in ALL_USE_CASES]
