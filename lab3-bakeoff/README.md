# Lab 3 · Framework bake-off

**The same fraud data, three contenders, one harness.** Your assistant writes the models. The harness judges them all the same way.

[**Open the notebook in Google Colab**](https://colab.research.google.com/github/Dibemas/pxl-frameworks-2627/blob/main/lab3-bakeoff/lab3_bakeoff.ipynb)

In Colab, keep the runtime on **CPU** (*Runtime → Change runtime type*), and save your work with *File → Save a copy in Drive*. The notebook's first cell downloads this repository into Colab.

| Contender | Framework | Idea |
|---|---|---|
| Autoencoder | PyTorch | Kristof's `03-autoencoders` network: learns what normal looks like, never sees a fraud label |
| scikit-learn | scikit-learn | Logistic regression or random forest, learns from the labels |
| XGBoost | xgboost | Boosted trees, learns from the labels |

## Steps (40 minutes)

1. Run the setup cell and the floor (`Dummy`, random scores).
2. Let your assistant fill in the three contender cells. Run the bake-off.
3. Explain one flagged transaction with SHAP.
4. Fill in the five-line decision record in the notebook.
5. Save the winner for Lab 4 with `harness.export_for_lab4(...)`: you get `lab4_model_<name>.zip`. **Keep it.**
6. Hand in: download the notebook (*File → Download → Download .ipynb*) and upload it in the [hand-in form](https://forms.gle/yKAiV4Jyj6nD7i5r6).

## The scorecard

| Row | How the harness measures it |
|---|---|
| PR-AUC, cross-validated | `average_precision_score` on the held-out part of each of 5 stratified folds; mean ± sd |
| Recall at 50 false alarms per 10,000 | per fold: the score threshold at which 0.5% of the legitimate held-out transactions are flagged, and the share of frauds above it |
| Training time | wall-clock seconds of `fit`, mean over the folds |
| Prediction time per 1,000 rows | median of 5 calls of `score` on 1,000 held-out rows |
| Saved model size | the files `save` writes, for the last fold's model |
| Install size of the dependencies | disk size of the contender's `PACKAGES` and everything they need, as installed on this machine |

Times only compare on the same kind of machine: the harness prints the machine under every scorecard. `quick=True` uses 3 folds on half of the data: about a quarter of the time. In Colab the full run of three typical contenders takes about 5 minutes; do it once, for the numbers you hand in.

## Running it on your laptop instead

Possible, but harder for us to support. Set up the environment from the [repository README](../README.md#alternative-on-your-laptop), then in this folder:

```bash
jupyter lab lab3_bakeoff.ipynb                 # the notebook, same as in Colab
python harness.py dummy xgboost_model --quick  # or contenders from contenders/*.py, from the terminal
```

On a Mac, keep `import harness` as the first import of the notebook. XGBoost and PyTorch each bring their own OpenMP runtime; on macOS they crash (`OMP: Error #179`) or hang when PyTorch is loaded first. The harness loads XGBoost first and runs PyTorch on one thread.

## Files

| File | What |
|---|---|
| `lab3_bakeoff.ipynb` | The notebook |
| `harness.py` | Runs the bake-off; you do not need to change it |
| `contenders/` | `dummy.py` (works) and three empty contenders, if you prefer files over notebook cells |
| `scorecard.md` | Empty scorecard, to fill in by hand |
| `results/` | The harness writes the scorecards and the Lab 4 export here |
