# Lab 4 · Ship it, hand it over

Model file → FastAPI `/predict` → Streamlit page, packaged with Docker. Then another team gets your folder, five minutes and your README, and tries to get one prediction on their own laptop. It works or it does not.

Everything runs in Docker. Any engine works: Docker Desktop, Rancher Desktop (dockerd/moby) or Podman Desktop with compose. Make sure it is **started** before you type `docker` commands. On Windows, use PowerShell (not *Command Prompt*): the commands below then work as written.

## 1 · At 18:00: download the image (5 minutes of attention, then it runs in the background)

First get the repository on your laptop: see [Get the repository](../README.md#get-the-repository-on-your-laptop) (git clone, or Download ZIP). Then, in a terminal, from the `pxl-frameworks-2627` folder (`pxl-frameworks-2627-main` if you downloaded the ZIP):

```bash
cd lab4-ship
cp .env.example .env
docker compose pull preflight          # one download of about 300 MB
docker compose run --rm preflight      # must end with READY
```

If it does not say READY, tell the lecturer **at the break**, not at 21:20.

<details>
<summary>The download fails? Build the image yourself (5–10 minutes)</summary>

```bash
docker build -f Dockerfile.base -t pxl-lab4-base:2627 .
```

Then set `BASE_IMAGE=pxl-lab4-base:2627` in your `.env` and run `docker compose run --rm preflight` again.
</details>

The image holds Python 3.12 and every package you need: FastAPI, Streamlit, scikit-learn, XGBoost, onnxruntime, pandas. Its scikit-learn and XGBoost versions are the same as in the Labs 1–3 environment.

## 2 · Lab 4, build (20 minutes)

1. **Save your Lab 3 model into `model/`** and describe it in `model/model_card.json`. The format table and the card fields are in [CONTRACT.md](CONTRACT.md).
   - scikit-learn → `joblib.dump(model, "model/model.joblib")`
   - XGBoost → `model.save_model("model/model.json")`
   - PyTorch autoencoder → export to ONNX (`model/model.onnx`). The image has no PyTorch.

   Did Lab 3? Unzip the `lab4_model_<name>.zip` from Lab 3's last step into `lab4-ship/model/`: it holds the model file and a ready `model_card.json`.

   No Lab 3 model? Use the ready one: `cp model/fallback_model_card.json model/model_card.json`

2. **Ask your assistant for `/predict` in `app/api.py` and a page in `app/ui.py`**, following [CONTRACT.md](CONTRACT.md).

3. **Run it and test it until PASS:**

   ```bash
   docker compose up --build        # API on http://localhost:8000/docs, page on http://localhost:8501
   docker compose run --rm check    # in a second terminal: PASS or FAIL
   ```

   The API reloads when you save `app/api.py` or change `model/`. Stop everything with `Ctrl-C`, then `docker compose down`.

4. **Write your `README.md`** from [TEAM_README_TEMPLATE.md](TEAM_README_TEMPLATE.md): how to run it, five lines at most.

Need an extra package? Add it to a `requirements-team.txt` and to the `Dockerfile` (`RUN pip install -r requirements-team.txt`). The next team then has to download and install it too: write that in your README.

`docker compose up --build` only rebuilds the last, small layer (your `app/` and `model/`), so it takes seconds once the image from step 1 is there.

## 3 · Swap test (10 minutes)

**Give:** zip your `lab4-ship` folder (without `.env`, `.venv` or `__pycache__`) and pass it to the next team, or share a git URL. Model files are ignored by this repo's `.gitignore`; if you share through git, add yours with `git add -f model/…`.

**Receive:** you get five minutes and only their README. Unzip, then:

```bash
cp .env.example .env
docker compose up --build
docker compose run --rm check
```

Fill in [`../verdicts/lab4_handover.md`](../verdicts/lab4_handover.md): did it work, how many minutes, what was missing in the README. Then upload that file in the hand-in form (link in Teams) and choose **Lab 4**.

## When something does not work

| Symptom | Try |
|---|---|
| `port is already allocated` or the page shows another app | Another program uses 8000 or 8501. Change `API_PORT` / `UI_PORT` in `.env`, then use those ports in your browser and with `python check.py --url http://localhost:<API_PORT>` |
| `pull access denied` / `403` on `ghcr.io` | Build the image yourself (step 1, the fold-out) |
| The API does not reload after you save | Stop with `Ctrl-C` and run `docker compose up --build` again |
| `check` cannot reach the API | Is `docker compose up` still running in the other terminal? `check` waits 30 s |

You can also run the check from your laptop without Docker (Python 3, standard library only): `python check.py --url http://localhost:8000`
