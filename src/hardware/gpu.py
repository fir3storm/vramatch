"""GPU detection with reliable VRAM via registry qwMemorySize."""

from __future__ import annotations

import re

from src.models import GpuInfo

DISPLAY_CLASS_GUID = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"

SKIP_ADAPTERS = (
    "microsoft basic display",
    "microsoft remote display",
    "virtual display",
    "parsec virtual",
)


def _vendor_from_name(name: str) -> str:
    lower = name.lower()
    if "nvidia" in lower or "geforce" in lower or "quadro" in lower or "rtx" in lower:
        return "NVIDIA"
    if "amd" in lower or "radeon" in lower:
        return "AMD"
    if "intel" in lower:
        return "Intel"
    return "Unknown"


def _should_skip(name: str) -> bool:
    lower = name.lower()
    return any(skip in lower for skip in SKIP_ADAPTERS)


def _read_vram_from_registry() -> dict[str, int]:
    """Map adapter description -> VRAM bytes from registry qwMemorySize."""
    import winreg

    vram_map: dict[str, int] = {}
    try:
        base = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, DISPLAY_CLASS_GUID)
    except OSError:
        return vram_map

    index = 0
    while True:
        try:
            subkey_name = winreg.EnumKey(base, index)
            index += 1
            if not re.match(r"^\d{4}$", subkey_name):
                continue
            with winreg.OpenKey(base, subkey_name) as key:
                try:
                    desc, _ = winreg.QueryValueEx(key, "DriverDesc")
                except OSError:
                    continue
                try:
                    vram, _ = winreg.QueryValueEx(key, "HardwareInformation.qwMemorySize")
                    if isinstance(vram, int) and vram > 0:
                        vram_map[desc.strip()] = vram
                except OSError:
                    pass
        except OSError:
            break

    winreg.CloseKey(base)
    return vram_map


def _read_vram_nvidia_smi() -> dict[str, int]:
    """Return GPU name -> VRAM bytes from nvidia-smi when available."""
    import subprocess

    result_map: dict[str, int] = {}
    try:
        proc = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if proc.returncode != 0:
            return result_map
        for line in proc.stdout.strip().splitlines():
            if "," not in line:
                continue
            name, mem_mb = line.rsplit(",", 1)
            name = name.strip().strip('"')
            mem_mb = mem_mb.strip().strip('"')
            try:
                result_map[name] = int(float(mem_mb)) * 1024 * 1024
            except ValueError:
                continue
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        pass
    return result_map


def _merge_vram(
    name: str,
    registry_vram: int,
    nvidia_vram: dict[str, int],
) -> int:
    vram = registry_vram
    if vram == 4294967296:
        for smi_name, smi_vram in nvidia_vram.items():
            if smi_name in name or name in smi_name:
                if smi_vram > vram:
                    vram = smi_vram
                break
    if vram == 0:
        for smi_name, smi_vram in nvidia_vram.items():
            if smi_name in name or name in smi_name:
                vram = smi_vram
                break
    return vram


def _read_vram_wmi_fallback(name: str) -> int:
    try:
        import wmi

        w = wmi.WMI()
        for ctrl in w.Win32_VideoController():
            ctrl_name = (ctrl.Name or "").strip()
            if ctrl_name == name or name in ctrl_name or ctrl_name in name:
                ram = int(ctrl.AdapterRAM or 0)
                if ram > 0 and ram < 2**32:
                    return ram
    except Exception:
        pass
    return 0


def scan_gpu() -> GpuInfo | None:
    registry_vram = _read_vram_from_registry()
    nvidia_vram = _read_vram_nvidia_smi()
    candidates: list[GpuInfo] = []

    try:
        import wmi

        w = wmi.WMI()
        for ctrl in w.Win32_VideoController():
            name = (ctrl.Name or "").strip()
            if not name or _should_skip(name):
                continue

            vram = registry_vram.get(name, 0)
            if vram == 0:
                for reg_name, reg_vram in registry_vram.items():
                    if reg_name in name or name in reg_name:
                        vram = reg_vram
                        break
            vram = _merge_vram(name, vram, nvidia_vram)
            if vram == 0:
                vram = _read_vram_wmi_fallback(name)

            shared = "intel" in name.lower() and vram < 512 * 1024 * 1024
            if vram == 0 and "intel" in name.lower():
                shared = True

            candidates.append(
                GpuInfo(
                    name=name,
                    vendor=_vendor_from_name(name),
                    vram_bytes=max(vram, 0),
                    shared_memory=shared,
                )
            )
    except Exception:
        for reg_name, reg_vram in registry_vram.items():
            if _should_skip(reg_name):
                continue
            candidates.append(
                GpuInfo(
                    name=reg_name,
                    vendor=_vendor_from_name(reg_name),
                    vram_bytes=reg_vram,
                    shared_memory=False,
                )
            )

    if not candidates:
        return None

    dedicated = [g for g in candidates if not g.shared_memory and g.vram_bytes > 0]
    pool = dedicated if dedicated else candidates
    return max(pool, key=lambda g: g.vram_bytes)
