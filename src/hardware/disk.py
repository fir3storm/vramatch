import os

import psutil


def scan_disk() -> int:
    system_drive = os.environ.get("SystemDrive", "C:") + os.sep
    usage = psutil.disk_usage(system_drive)
    return usage.free
