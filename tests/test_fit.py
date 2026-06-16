from src.engine.fit import classify_fit, pick_best_quantization
from src.models import FitType, GpuInfo, HardwareProfile, HeadroomTier, ModelEntry


def _profile(vram_gb: float, ram_gb: float, has_gpu: bool = True) -> HardwareProfile:
    gpu = None
    if has_gpu and vram_gb > 0:
        gpu = GpuInfo(
            name="Test GPU",
            vendor="NVIDIA",
            vram_bytes=int(vram_gb * 1024**3),
        )
    return HardwareProfile(
        gpu=gpu,
        ram_total_bytes=int(ram_gb * 1024**3),
        ram_available_bytes=int(ram_gb * 0.5 * 1024**3),
        cpu_model="Test CPU",
        cpu_cores_physical=8,
        cpu_threads=16,
        disk_free_bytes=100 * 1024**3,
        os_version="Windows 11",
    )


def _model(params_b: float, vram_q4: float | None = None) -> ModelEntry:
    vram_q4 = vram_q4 or params_b * 0.7
    return ModelEntry(
        id=f"test-{params_b}b",
        display_name=f"Test {params_b}B",
        params_b=params_b,
        use_cases=["coding"],
        quality_tier=4,
        vram_q4_gb=vram_q4,
        vram_q8_gb=vram_q4 * 1.7,
        min_ram_gb=16,
    )


def test_8gb_vram_7b_q4_full_gpu_perfect():
    profile = _profile(vram_gb=8, ram_gb=32)
    model = _model(7, vram_q4=5.0)
    result = classify_fit(profile, model, "Q4_K_M")
    assert result.fit_type == FitType.FULL_GPU
    assert result.headroom_tier in (
        HeadroomTier.PERFECT,
        HeadroomTier.GOOD,
        HeadroomTier.MARGINAL,
    )


def test_8gb_vram_32b_q4_too_tight():
    profile = _profile(vram_gb=8, ram_gb=16)
    model = _model(32, vram_q4=19.0)
    result = classify_fit(profile, model, "Q4_K_M")
    assert result.fit_type == FitType.TOO_TIGHT


def test_24gb_vram_32b_q4_full_gpu():
    profile = _profile(vram_gb=24, ram_gb=64)
    model = _model(32, vram_q4=19.0)
    result = classify_fit(profile, model, "Q4_K_M")
    assert result.fit_type in (FitType.FULL_GPU, FitType.HYBRID)


def test_no_gpu_32gb_ram_7b_cpu_only():
    profile = _profile(vram_gb=0, ram_gb=32, has_gpu=False)
    model = _model(7, vram_q4=5.0)
    result = classify_fit(profile, model, "Q4_K_M")
    assert result.fit_type == FitType.CPU_ONLY


def test_pick_best_quantization_returns_fitting_quant():
    profile = _profile(vram_gb=12, ram_gb=32)
    model = _model(14, vram_q4=9.0)
    result = pick_best_quantization(profile, model, "coding")
    assert result is not None
    assert result.fit_type != FitType.TOO_TIGHT
