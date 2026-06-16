"""Scan system hardware and return a HardwareProfile."""

from src.models import HardwareProfile
from src.hardware.cpu import scan_cpu
from src.hardware.disk import scan_disk
from src.hardware.gpu import scan_gpu
from src.hardware.memory import scan_memory


def scan_hardware() -> HardwareProfile:
    gpu = scan_gpu()
    ram_total, ram_available = scan_memory()
    cpu_model, cores_physical, threads = scan_cpu()
    disk_free = scan_disk()

    import platform

    os_version = f"{platform.system()} {platform.release()} ({platform.version()})"

    return HardwareProfile(
        gpu=gpu,
        ram_total_bytes=ram_total,
        ram_available_bytes=ram_available,
        cpu_model=cpu_model,
        cpu_cores_physical=cores_physical,
        cpu_threads=threads,
        disk_free_bytes=disk_free,
        os_version=os_version,
    )
