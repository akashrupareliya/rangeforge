# Historical engine installation and verification (0.2)

For the current 0.3 desktop app, use the double-click instructions in [README.md](README.md) and current evidence in [DESKTOP-VALIDATION.md](DESKTOP-VALIDATION.md). The commands and measurements below are preserved historical engine evidence.

Use a real Python 3.11+ installation. On the build machine, the ordinary `python` command resolved to an unusable Windows Store alias; validation used the app's bundled CPython 3.12 executable to create a normal virtual environment. That machine-specific executable path is not a portable installation requirement.

From the extracted `rangeforge` folder, use `py -3.12` or the absolute path to your installed Python:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -c requirements-tested.txt ".[benchmark]"
.\.venv\Scripts\python.exe -I -m pytest tests -o pythonpath= -q
.\.venv\Scripts\rangeforge.exe --help
```

Calling the virtual-environment executable directly avoids PowerShell activation-policy issues. No administrator install or global package changes are required. A first install requires internet access for Python packages. Pinning `requirements-tested.txt` holds the main runtime versions; the measured run's complete transitive versions are recorded in `benchmarks/results/environment-freeze.txt`.

For runtime-only installation, omit `[benchmark]`. TA-Lib/tiktoken are evaluation dependencies. Their absence must not be mistaken for completed independent accuracy verification.

Create the fixed synthetic dataset and run research:

```powershell
.\.venv\Scripts\python.exe benchmarks/dataset.py --output work/fixture
.\.venv\Scripts\rangeforge.exe --data work/fixture --symbol AAPL --as-of 2025-09-01T00:00:00Z --modules range,weekly --vault work/vault --output sample.json --compact
.\.venv\Scripts\python.exe benchmarks/run_benchmark.py --work work/benchmark --output benchmarks/results --repeats 7
```

The tokenizer needs a one-time public vocabulary download. Set `$env:TIKTOKEN_CACHE_DIR` to a persistent local folder to reuse it. This is not an AI model call. Normal research and the tests can run without AI API keys; the offline guard test also blocks Python socket connections.

The clean-environment test uses `-I` and overrides pytest's source-path setting to exercise the installed wheel. It is a fresh virtual environment on an existing Windows host, **not a fresh Windows VM**, and the host's pip download cache may be reused. Compiler/source-build paths and macOS/Linux installs were not verified in this run.

Verified result: CPython 3.12.14 on Windows, isolated imports from the virtual environment, no system site-packages, **46 tests passed**. The installed console command also generated complete synthetic AAPL/NVDA reports. See `benchmarks/results/install.json` and `VALIDATION.md`.

Agent installation: copy the complete extracted `rangeforge` folder to a compatible host's skill directory (for example `~/.codex/skills/rangeforge`), then configure that host to use the Python environment where the package is installed. The Python wheel alone contains the engine; the portable ZIP also contains SKILL.md, references, tests and benchmarks.
