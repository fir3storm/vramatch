from __future__ import annotations

from src.models import (
    FitResult,
    FitType,
    HardwareProfile,
    HeadroomTier,
    ModelEntry,
)

QUANT_BITS: dict[str, float] = {
    "Q3_K_M": 3.5,
    "Q4_K_M": 4.5,
    "Q5_K_M": 5.5,
    "Q6_K": 6.5,
    "Q8_0": 8.0,
}

QUALITY_SENSITIVE_CATEGORIES = {"coding", "security"}

KV_OVERHEAD_GB = 0.75
RUNTIME_OVERHEAD_GB = 1.0
DEFAULT_CONTEXT = 4096


def estimate_weight_vram_gb(params_b: float, quant: str) -> float:
    bits = QUANT_BITS.get(quant, 4.5)
    return params_b * bits / 8 * 1.08


def estimate_vram_from_q4(model: ModelEntry, quant: str) -> float:
    if quant == "Q4_K_M":
        base = model.vram_q4_gb
    elif quant == "Q8_0":
        base = model.vram_q8_gb
    else:
        q4_bits = QUANT_BITS["Q4_K_M"]
        bits = QUANT_BITS.get(quant, 4.5)
        base = model.vram_q4_gb * (bits / q4_bits)
    if model.supports_vision:
        base += model.vision_overhead_gb
    return base


def total_vram_needed(model: ModelEntry, quant: str) -> float:
    return estimate_vram_from_q4(model, quant) + KV_OVERHEAD_GB + RUNTIME_OVERHEAD_GB


def _headroom_tier(headroom_ratio: float) -> HeadroomTier:
    if headroom_ratio >= 0.20:
        return HeadroomTier.PERFECT
    if headroom_ratio >= 0.10:
        return HeadroomTier.GOOD
    if headroom_ratio > 0:
        return HeadroomTier.MARGINAL
    return HeadroomTier.NONE


def _quality_label(headroom: HeadroomTier, fit_type: FitType) -> str:
    if fit_type == FitType.TOO_TIGHT:
        return "N/A"
    if fit_type == FitType.CPU_ONLY:
        return "Usable"
    if headroom == HeadroomTier.PERFECT:
        return "Excellent"
    if headroom == HeadroomTier.GOOD:
        return "Good"
    if headroom == HeadroomTier.MARGINAL:
        return "Marginal"
    return "Tight"


def classify_fit(
    profile: HardwareProfile,
    model: ModelEntry,
    quant: str,
) -> FitResult:
    needed = total_vram_needed(model, quant)
    usable_vram = profile.usable_vram_gb
    usable_ram = profile.usable_ram_gb
    has_gpu = profile.gpu is not None and profile.vram_gb >= 1 and not (
        profile.gpu and profile.gpu.shared_memory and profile.vram_gb < 4
    )

    if profile.ram_total_gb < model.min_ram_gb:
        return FitResult(
            fit_type=FitType.TOO_TIGHT,
            quantization=quant,
            vram_required_gb=needed,
            vram_headroom_gb=0,
            headroom_tier=HeadroomTier.NONE,
            quality_label="N/A",
        )

    if has_gpu and needed <= usable_vram:
        headroom = usable_vram - needed
        ratio = headroom / usable_vram if usable_vram > 0 else 0
        tier = _headroom_tier(ratio)
        return FitResult(
            fit_type=FitType.FULL_GPU,
            quantization=quant,
            vram_required_gb=needed,
            vram_headroom_gb=max(headroom, 0),
            headroom_tier=tier,
            quality_label=_quality_label(tier, FitType.FULL_GPU),
        )

    if has_gpu and needed <= usable_vram + usable_ram:
        return FitResult(
            fit_type=FitType.HYBRID,
            quantization=quant,
            vram_required_gb=needed,
            vram_headroom_gb=0,
            headroom_tier=HeadroomTier.MARGINAL,
            quality_label="Hybrid",
        )

    weight_only = estimate_vram_from_q4(model, quant)
    if not has_gpu and weight_only + RUNTIME_OVERHEAD_GB <= usable_ram:
        return FitResult(
            fit_type=FitType.CPU_ONLY,
            quantization=quant,
            vram_required_gb=weight_only + RUNTIME_OVERHEAD_GB,
            vram_headroom_gb=0,
            headroom_tier=HeadroomTier.MARGINAL,
            quality_label=_quality_label(HeadroomTier.MARGINAL, FitType.CPU_ONLY),
        )

    return FitResult(
        fit_type=FitType.TOO_TIGHT,
        quantization=quant,
        vram_required_gb=needed,
        vram_headroom_gb=0,
        headroom_tier=HeadroomTier.NONE,
        quality_label="N/A",
    )


def pick_best_quantization(
    profile: HardwareProfile,
    model: ModelEntry,
    category: str,
) -> FitResult | None:
    order = ["Q4_K_M", "Q5_K_M", "Q3_K_M", "Q8_0", "Q6_K"]
    if category in QUALITY_SENSITIVE_CATEGORIES:
        order = ["Q4_K_M", "Q5_K_M", "Q8_0", "Q6_K", "Q3_K_M"]

    best: FitResult | None = None
    for quant in order:
        result = classify_fit(profile, model, quant)
        if result.fit_type == FitType.TOO_TIGHT:
            continue
        if best is None:
            best = result
            continue
        if result.fit_type == FitType.FULL_GPU and best.fit_type != FitType.FULL_GPU:
            best = result
            continue
        if result.fit_type == best.fit_type:
            if category in QUALITY_SENSITIVE_CATEGORIES:
                if QUANT_BITS.get(result.quantization, 0) > QUANT_BITS.get(best.quantization, 0):
                    if result.headroom_tier != HeadroomTier.NONE:
                        best = result
            else:
                if result.vram_headroom_gb > best.vram_headroom_gb:
                    best = result
    return best


def score_fit(result: FitResult, model: ModelEntry) -> float:
    if result.fit_type == FitType.TOO_TIGHT:
        return -1.0

    score = float(model.quality_tier) * 10.0

    headroom_bonus = {
        HeadroomTier.PERFECT: 15,
        HeadroomTier.GOOD: 10,
        HeadroomTier.MARGINAL: 3,
        HeadroomTier.NONE: 0,
    }
    score += headroom_bonus.get(result.headroom_tier, 0)

    if result.fit_type == FitType.FULL_GPU:
        score += 8
    elif result.fit_type == FitType.HYBRID:
        score -= 5
    elif result.fit_type == FitType.CPU_ONLY:
        score -= 10

    quant_penalty = {
        "Q3_K_M": 3,
        "Q4_K_M": 0,
        "Q5_K_M": 0,
        "Q6_K": 0,
        "Q8_0": 1,
    }
    score -= quant_penalty.get(result.quantization, 0)

    return score
