from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, computed_field


class FitType(str, Enum):
    FULL_GPU = "full_gpu"
    HYBRID = "hybrid"
    CPU_ONLY = "cpu_only"
    TOO_TIGHT = "too_tight"


class HeadroomTier(str, Enum):
    PERFECT = "perfect"
    GOOD = "good"
    MARGINAL = "marginal"
    NONE = "none"


class HardwareTier(str, Enum):
    ENTRY = "entry"
    HOBBYIST = "hobbyist"
    POWER = "power"
    WORKSTATION = "workstation"
    CPU_ONLY = "cpu_only"


class FitMode(str, Enum):
    FULL_GPU = "full_gpu"
    HYBRID = "hybrid"
    CPU_ONLY = "cpu_only"


UseCase = Literal[
    "coding",
    "security",
    "chat",
    "reasoning",
    "vision",
    "rag",
]

USE_CASE_LABELS: dict[str, str] = {
    "coding": "Coding",
    "security": "Security Audit",
    "chat": "Daily Chat",
    "reasoning": "Reasoning",
    "vision": "Vision",
    "rag": "RAG / Long Context",
}

ALL_USE_CASES: list[str] = list(USE_CASE_LABELS.keys())


class GpuInfo(BaseModel):
    name: str
    vendor: str
    vram_bytes: int
    shared_memory: bool = False


class HardwareProfile(BaseModel):
    gpu: GpuInfo | None = None
    ram_total_bytes: int
    ram_available_bytes: int
    cpu_model: str
    cpu_cores_physical: int
    cpu_threads: int
    disk_free_bytes: int
    os_version: str

    @computed_field
    @property
    def vram_gb(self) -> float:
        if self.gpu is None:
            return 0.0
        return self.gpu.vram_bytes / (1024**3)

    @computed_field
    @property
    def ram_total_gb(self) -> float:
        return self.ram_total_bytes / (1024**3)

    @computed_field
    @property
    def ram_available_gb(self) -> float:
        return self.ram_available_bytes / (1024**3)

    @computed_field
    @property
    def disk_free_gb(self) -> float:
        return self.disk_free_bytes / (1024**3)

    @computed_field
    @property
    def usable_vram_gb(self) -> float:
        return self.vram_gb * 0.85

    @computed_field
    @property
    def usable_ram_gb(self) -> float:
        return self.ram_total_gb * 0.75

    @computed_field
    @property
    def hardware_tier(self) -> HardwareTier:
        if self.gpu is None or self.vram_gb < 1:
            return HardwareTier.CPU_ONLY
        if self.vram_gb <= 8:
            return HardwareTier.ENTRY
        if self.vram_gb <= 16:
            return HardwareTier.HOBBYIST
        if self.vram_gb <= 32:
            return HardwareTier.POWER
        return HardwareTier.WORKSTATION

    @computed_field
    @property
    def fit_mode(self) -> FitMode:
        if self.gpu is None or self.vram_gb < 1:
            return FitMode.CPU_ONLY
        if self.vram_gb >= 4:
            return FitMode.FULL_GPU
        return FitMode.HYBRID


class ModelEntry(BaseModel):
    id: str
    display_name: str
    params_b: float
    use_cases: list[str]
    quality_tier: int = Field(ge=1, le=5)
    vram_q4_gb: float
    vram_q8_gb: float
    min_ram_gb: int = 8
    supports_vision: bool = False
    vision_overhead_gb: float = 0.0
    notes: str = ""


class FitResult(BaseModel):
    fit_type: FitType
    quantization: str
    vram_required_gb: float
    vram_headroom_gb: float
    headroom_tier: HeadroomTier
    quality_label: str


class Recommendation(BaseModel):
    category: str
    rank: int
    model_id: str
    display_name: str
    quantization: str
    fit_type: FitType
    vram_required_gb: float
    vram_headroom_gb: float
    quality_label: str
    notes: list[str]
    score: float = 0.0
    no_fit: bool = False
    upgrade_hint: str = ""


class CategoryResults(BaseModel):
    category: str
    label: str
    recommendations: list[Recommendation]
