# Programming Frameworks · PXL AI Technology Architect 2026-27

Lab materials for module 2, lesson 2 *Programming Frameworks* (Monday 7 December 2026, 18:00–22:00).

Tonight your assistant writes the code. You brief it, check what comes back, choose between frameworks and ship the result. Every lab ends in a short written decision in [`verdicts/`](verdicts/), not in a finished notebook.

## House rules

1. **AI on, openly.** Use any assistant. Note which one and what you asked it.
2. **A decision is the deliverable.** A verdict, the number behind it, what would change it.
3. **Explain on request.** The lecturer picks one chart or cell per team and asks someone to explain it.
4. **Teams of two or three.**

## Before class

Read [PRECLASS.md](PRECLASS.md): Docker installed, and the Lab 4 image downloaded.

## Setup for Labs 1–3

Python 3.12. Either with [uv](https://docs.astral.sh/uv/):

```bash
uv sync
uv run python check_env.py      # must end with READY
```

or with pip, using the file for your platform:

| Platform | File |
|---|---|
| Windows, Linux | `requirements-win-linux.txt` |
| macOS, Apple Silicon | `requirements-mac.txt`, and first `brew install libomp` |

```bash
python -m venv .venv
.venv/bin/pip install -r requirements-mac.txt      # Windows: .venv\Scripts\pip install -r requirements-win-linux.txt
.venv/bin/python check_env.py                      # must end with READY
```

## Labs

| Lab | Folder |
|---|---|
| 4 · Ship it, hand it over | [`lab4-ship/`](lab4-ship/) |

Data and licences: [`data/README.md`](data/README.md).
