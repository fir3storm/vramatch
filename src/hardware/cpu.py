import platform

import psutil


def scan_cpu() -> tuple[str, int, int]:
    cores_physical = psutil.cpu_count(logical=False) or 1
    threads = psutil.cpu_count(logical=True) or cores_physical

    cpu_model = platform.processor() or "Unknown CPU"
    if not cpu_model or cpu_model.strip() == "":
        try:
            import wmi

            w = wmi.WMI()
            for proc in w.Win32_Processor():
                cpu_model = proc.Name.strip()
                break
        except Exception:
            cpu_model = "Unknown CPU"

    return cpu_model, cores_physical, threads
