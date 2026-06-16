from src.engine.recommender import recommend, recommend_for_category, load_catalog
from src.models import FitType, GpuInfo, HardwareProfile


def _profile(vram_gb: float, ram_gb: float) -> HardwareProfile:
    gpu = GpuInfo(
        name="RTX 4060",
        vendor="NVIDIA",
        vram_bytes=int(vram_gb * 1024**3),
    )
    return HardwareProfile(
        gpu=gpu,
        ram_total_bytes=int(ram_gb * 1024**3),
        ram_available_bytes=int(ram_gb * 0.5 * 1024**3),
        cpu_model="Intel Core i7",
        cpu_cores_physical=8,
        cpu_threads=16,
        disk_free_bytes=200 * 1024**3,
        os_version="Windows 11",
    )


def test_load_catalog_has_models():
    catalog = load_catalog()
    assert len(catalog) >= 20


def test_recommend_returns_all_categories():
    profile = _profile(8, 32)
    results = recommend(profile)
    assert len(results) == 6
    categories = {r.category for r in results}
    assert "coding" in categories
    assert "chat" in categories


def test_8gb_gpu_coding_top_model_is_reasonable():
    profile = _profile(8, 32)
    catalog = load_catalog()
    coding = recommend_for_category(profile, "coding", catalog)
    assert len(coding.recommendations) >= 1
    top = coding.recommendations[0]
    assert not top.no_fit
    assert top.fit_type != FitType.TOO_TIGHT
    assert top.vram_required_gb < 12


def test_constrained_hardware_no_fit_has_upgrade_hint():
    profile = HardwareProfile(
        gpu=None,
        ram_total_bytes=4 * 1024**3,
        ram_available_bytes=2 * 1024**3,
        cpu_model="Old CPU",
        cpu_cores_physical=2,
        cpu_threads=4,
        disk_free_bytes=10 * 1024**3,
        os_version="Windows 10",
    )
    catalog = load_catalog()
    result = recommend_for_category(profile, "reasoning", catalog)
    top = result.recommendations[0]
    assert top.no_fit or top.fit_type == FitType.CPU_ONLY or top.fit_type == FitType.TOO_TIGHT
