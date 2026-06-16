# VRAMatch

**Match the right local LLM to your hardware.**

> **Created by Abhirup Guha** · Info Security Solution

VRAMatch is a Windows desktop tool that scans your system — GPU, VRAM, RAM, CPU, and disk — then recommends the best local LLM models to host for coding, security audit, daily chat, reasoning, vision, and RAG workloads.

No cloud. No guesswork. Just hardware-aware model picks with quantization guidance.

---

## Features

- **Hardware scan** — GPU name, VRAM (Windows registry + `nvidia-smi` fallback), RAM, CPU, and free disk space
- **Fit analysis** — Full GPU, hybrid offload, or CPU-only classification per model
- **Quantization guidance** — Suggests Q3 / Q4 / Q5 / Q8 levels based on available VRAM
- **Category recommendations** — Top 3 models per use case, ranked by quality and hardware fit

## Requirements

- Windows 10 or later
- Python 3.11+

## Quick start

```powershell
git clone https://github.com/fir3storm/vramatch.git
cd vramatch
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

Click **Rescan** to refresh hardware detection after driver or hardware changes.

## Run tests

```powershell
pip install pytest
pytest tests/ -v
```

## Hardware tiers

| Tier | VRAM | Typical capability |
|------|------|--------------------|
| Entry | ≤ 8 GB | 7B models at Q4, lightweight chat |
| Hobbyist | 12–16 GB | 14B models at Q4, vision 7B |
| Power | 24 GB | 32B models at Q4 |
| Workstation | 48 GB+ | 70B-class models, large MoE |
| CPU Only | No dedicated GPU | Small models only; slow inference |

## Use case categories

| Category | Purpose |
|----------|---------|
| Coding | Code generation, debugging, repo-aware tasks |
| Security Audit | Vulnerability triage, threat modeling, code review |
| Daily Chat | General assistant and conversational use |
| Reasoning | Math, planning, multi-step problem solving |
| Vision | Image understanding, OCR, screenshot analysis |
| RAG / Long Context | Document Q&A and knowledge-base pipelines |

## How recommendations work

1. VRAMatch scans your hardware and computes usable VRAM (85% of reported VRAM) and usable RAM (75% of total).
2. For each model in the catalog, it estimates VRAM needed at different quantization levels, including KV cache and runtime overhead.
3. Models are classified as **Full GPU**, **Hybrid** (GPU + RAM offload), **CPU Only**, or **No Fit**.
4. The top 3 models per category are ranked by quality tier, fit headroom, and inference mode.

## Project structure

```
main.py                 # Entry point
data/models.json        # Model catalog
src/
  hardware/             # System scanning (GPU, CPU, RAM, disk)
  engine/               # Fit math and recommendation logic
  ui/                   # CustomTkinter GUI
tests/                  # Unit tests
```

## Limitations (v1)

- Static model catalog (no online updates)
- No Ollama / LM Studio install commands or runner detection
- No export to PDF / JSON
- VRAM estimates are approximate; actual usage varies by runner and context length

## Roadmap

- Ollama / LM Studio pull commands and runner detection
- Export report (JSON / PDF)
- Online catalog refresh
- PyInstaller single-exe packaging
- Context-length slider for KV cache estimates

## License

MIT

---

**VRAMatch** · Created by **Abhirup Guha**, Info Security Solution
