# LLM Monitor

A local LLM-model monitor for the Linux desktop (Ubuntu, GNOME/Wayland).
It lives in the system tray and shows the machine state and running local models.

This is my pet project for getting familiar with how local LLMs work — and, along
the way, with Python. I tried to build it using local LLMs. My graphics card
can't run powerful enough models (Qwen3 14B in agent mode is my maximum), so in
places I had to switch to cloud LLMs or write code by hand where the local
models struggled.

> ⚠️ The project is under active development. The GPU resource part is partially
> implemented; the full MVP (tray, model list, Ollama) is still in progress.
> Current status: [`docs/plan.md`](docs/plan.md).

## Features

- **System tray** — the icon shows: RAM usage %, GPU temperature, and the number of
  running models; the full metrics line is shown in the tooltip.
- **Main window** — a resource panel at the top (CPU, RAM, GPU) and, below it, a list
  of all installed local models with their **source** (Ollama, llama.cpp, etc.).
- **Model control** — each model row has a **Start/Stop** button and shows how much
  memory/resources the model is using.

## Tech stack

| Component | Purpose |
|---|---|
| Python 3.14+ | language |
| PySide6 (Qt6) 6.10+ | UI + `QSystemTrayIcon` |
| psutil | CPU/RAM and process memory |
| nvidia-ml-py (`pynvml`) | NVIDIA GPU (fallback — `nvidia-smi` subprocess) |
| httpx | HTTP to the Ollama API and llama.cpp |
| uv | dependency management and running |
| ruff / pytest | linting, formatting, and tests |

## Requirements

- Ubuntu (tested on 26.04 LTS), GNOME on Wayland.
- The `ubuntu-appindicators@ubuntu.com` tray extension (on GNOME/Wayland, AppIndicator
  provides only an icon + menu — so the metrics are painted on the icon).
- NVIDIA GPU — optional; when `pynvml`/`nvidia-smi` are unavailable, GPU metrics are
  shown as «—» and the app does not crash.
- Ollama — optional (the first supported model source).

## Installation

```bash
uv sync
```

Creates a virtual environment (`.venv`) and installs the dependencies.

## Usage

```bash
uv run llmmon
```

## Localization

The UI is localized: **English** is the default, and **Russian** is available.

## Development

```bash
uv run ruff check .      # lint
uv run ruff format .     # formatting (line length 88)
uv run pytest            # tests
```

## License

[MIT](LICENSE)
