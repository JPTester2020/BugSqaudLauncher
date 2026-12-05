<p align="center">
  <img src="assets/icons/bugsquadicon.png" alt="BugSqaudLauncher PFP" width="200" height="200">
</p>

<h1 align="center">BugSqaudLauncher</h1>

<p align="center">
  A debugging tool for testing games<br>
  Built with <code>PySide6</code> and managed with <code>uv</code>.
</p>

<p align="center">
  <a href="#installation"><img src="https://img.shields.io/badge/Python-3.13%2B-3776AB?style=for-the-badge&amp;logo=python&amp;logoColor=white" alt="Python 3.13 or newer"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-3176A6?style=for-the-badge" alt="MIT license"></a>
  <a href="https://docs.astral.sh/uv/"><img src="https://img.shields.io/badge/uv-DE5FE9?style=for-the-badge&amp;logo=uv&amp;logoColor=white" alt="Managed with uv"></a>
</p>

<p align="center">
  <a href="https://github.com/unclemelo/BugSqaudLauncher/actions/workflows/lint.yml"><img src="https://img.shields.io/badge/Lint-Ruff-D7FF64?style=for-the-badge&amp;logo=ruff&amp;logoColor=white" alt="Lint and format with Ruff"></a>
</p>

<p align="center">
  <a href="#installation">Installation</a> &middot;
  <a href="#configuration">Configuration</a>
</p>

---

## Installation

Python 3.10 or newer and [uv](https://docs.astral.sh/uv/getting-started/installation/) are required, along with a Discord Bot Application and token.

Clone the repository and install dependencies:

```bash
git clone https://github.com/unclemelo/BugSqaudLauncher
cd BugSqaudLauncher
uv sync
```

If you are setting up dependencies manually:

```bash
uv add pyside6 psutil httpx nvidia-ml-py pythonnet markdown loguru pillow platformdirs watchdog pyinstaller pytest
uv add --dev ruff
```

---

## Configuration

Make sure your `.gitignore` excludes local environment files and build/cache artifacts:

```gitignore
.env
.venv/
__pycache__/
*.pyc
.ruff_cache/
```

---

## Running BugSqaudLauncher

Start the bot from the project root:

```bash
uv run python main.py
```

On startup and shutdown, the console reports:

- Bot startup and Discord connection status
- Successfully loaded Cogs and any failed extensions
- Clean shutdown status

---

## Development & Quality Checks

BugSqaudLauncher uses [Ruff](https://docs.astral.sh/ruff/) for linting and formatting:

```bash
uv run ruff check .
uv run ruff check . --fix
uv run ruff format .
uv run ruff format --check .
```

Run both checks together before opening a pull request:

```bash
uv run ruff check . && uv run ruff format --check .
```

---

## Contributing

Contributions, bug reports, and feature suggestions are welcome.

1. Keep new features modular and aligned with the existing Cog layout.
2. Run Ruff lint and format checks before submitting.
3. Test your changes before opening a pull request.

---

## License

This project is licensed under the [MIT License](LICENSE).

---

<p align="center">
  <strong>BugSquadLauncher</strong> &mdash; Debugging Tool.
</p>