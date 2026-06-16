import psutil


def scan_memory() -> tuple[int, int]:
    mem = psutil.virtual_memory()
    return mem.total, mem.available
