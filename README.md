# Programming Frameworks · PXL AI Technology Architect 2026-27

Lab materials for module 2, lesson 2 *Programming Frameworks* (Monday 7 December 2026, 18:00–22:00).

Tonight your assistant writes the code. You brief it, check what comes back, choose between frameworks and ship the result. Every lab ends in a short written decision, not in a finished notebook. One upload per team per lab in the hand-in form (link in Teams): your notebook for Labs 1–3, the handover file for Lab 4.

## House rules

1. **AI on, openly.** Use any assistant. Note which one and what you asked it.
2. **A decision is the deliverable.** A verdict, the number behind it, what would change it.
3. **Explain on request.** The lecturer picks one chart or cell per team and asks someone to explain it.
4. **Teams of two or three.**

## Before class

Docker installed and tested: see [PRECLASS.md](PRECLASS.md).

## Get the repository on your laptop

Needed for Lab 4 (and for Labs 1–3 if you run them locally instead of on Colab).

Every command below is typed in a **terminal**:

| | Open a terminal |
|---|---|
| Windows | Start menu → type `PowerShell` → *Windows PowerShell*. Use PowerShell, not *Command Prompt*: then every command in this repo works as written. |
| Mac | `Cmd`+`Space` → type `Terminal` → Enter |
| Linux | Your terminal app (often `Ctrl`+`Alt`+`T`) |

### 1. Is git installed?

```bash
git --version
```

If you see a version number (for example `git version 2.47.1`), go to step 2. If you get *command not found* or *not recognized*, install git:

| | Install git |
|---|---|
| Windows | `winget install --id Git.Git -e --source winget`, or download the installer from [git-scm.com/download/win](https://git-scm.com/download/win) and accept the defaults. **Then close PowerShell and open a new one**, otherwise it does not find `git`. |
| Mac | Run `xcode-select --install` and click *Install* in the window that appears (about 5 minutes). With Homebrew, `brew install git` also works. |
| Linux | Ubuntu or Debian: `sudo apt install git`. Fedora: `sudo dnf install git` |

Run `git --version` again to check.

### 2. Download (clone) the repository

Clone the repository into your home folder:

```bash
cd ~
git clone https://github.com/Dibemas/pxl-frameworks-2627.git
cd pxl-frameworks-2627
```

The same commands work in PowerShell. Your files are now in `C:\Users\<you>\pxl-frameworks-2627` (Windows), `/Users/<you>/pxl-frameworks-2627` (Mac) or `/home/<you>/pxl-frameworks-2627` (Linux).

Avoid a folder that OneDrive, iCloud or Dropbox syncs (on Windows, *Documents* often is): syncing can lock files while Docker uses them.

Does the lecturer announce a change during class? Get it with `git pull`, run inside the `pxl-frameworks-2627` folder.

### No git, and no time to install it?

On the [repository page](https://github.com/Dibemas/pxl-frameworks-2627), click the green **Code** button → **Download ZIP**. Unzip it (Windows: right-click → *Extract All*; do not work inside the zip). Find the folder `pxl-frameworks-2627-main` that holds `README.md` and the `lab4-ship` folder (Windows sometimes puts it inside a second folder with the same name), and open a terminal there:

- Windows 11: right-click the folder → *Open in Terminal*.
- Mac: type `cd ` (with a space) in Terminal, drag the folder onto the Terminal window, press Enter.

Everything works the same, except `git pull`: for a change you download the ZIP again.

### Where am I?

Most "file not found" errors tonight come from running a command in the wrong folder. `pwd` shows the folder you are in, `ls` shows what is in it, `cd ..` goes one folder up. The Lab 4 commands are run inside `pxl-frameworks-2627/lab4-ship`.

## Setup for Labs 1–3

### Recommended: Google Colab

Colab runs in your browser, so nothing to install, and it is what we support during class. You need a Google account.

1. Go to [colab.research.google.com](https://colab.research.google.com) and sign in. *File → New notebook*.
2. Paste this into the first cell and run it (`Shift`+`Enter`):

   ```python
   !git clone https://github.com/Dibemas/pxl-frameworks-2627.git
   %cd pxl-frameworks-2627
   !pip install -q -r requirements-colab.txt
   !python check_env.py      # must end with READY
   ```

3. The repository's files, including `data/creditcard-subset.parquet`, are now in the *Files* pane on the left (folder icon).

A notebook from the repository can also be opened directly: *File → Open notebook → GitHub*, paste `https://github.com/Dibemas/pxl-frameworks-2627`, pick the notebook. Run the cell from step 2 first in that notebook too.

**Colab forgets everything when the session ends.** Download what you want to keep (*Files* pane → right-click → *Download*), in particular your Lab 3 model file: Lab 4 runs on your laptop and needs it there. Saving your notebook: *File → Save a copy in Drive*.

Colab brings its own versions of scikit-learn, XGBoost and PyTorch; `check_env.py` prints them. Write them in your model card in Lab 4: that is exactly what the card is for.

### Alternative: on your laptop

Possible, with a local AI code assistant, but harder for us to support during class. Python 3.12. Either with [uv](https://docs.astral.sh/uv/):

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
| 1 · Brief, don't type | [`lab1-wine/`](lab1-wine/) · [open in Colab](https://colab.research.google.com/github/Dibemas/pxl-frameworks-2627/blob/main/lab1-wine/AITA_2627_WINE_START.ipynb) |
| 2 · Would you sign this? | [`lab2-review/`](lab2-review/) · [open in Colab](https://colab.research.google.com/github/Dibemas/pxl-frameworks-2627/blob/main/lab2-review/fraud_model_v1.ipynb) |
| 3 · Framework bake-off | [`lab3-bakeoff/`](lab3-bakeoff/) · [open in Colab](https://colab.research.google.com/github/Dibemas/pxl-frameworks-2627/blob/main/lab3-bakeoff/lab3_bakeoff.ipynb) |
| 4 · Ship it, hand it over | [`lab4-ship/`](lab4-ship/) |

Data and licences: [`data/README.md`](data/README.md).
