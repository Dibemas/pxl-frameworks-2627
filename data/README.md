# Data

Copies only: never edit these files in place. Each lab loads them from this folder.

## `creditcard_sample.csv` (Lab 2)

| | |
|---|---|
| Rows | 20,000 card transactions, 85 of them fraud (0.43%) |
| Columns | `Time` (seconds since the first transaction, 0–30,717), `V1` … `V28`, `Amount`, `Class` (1 = fraud) |
| Size | 10.6 MB |
| SHA-256 | `a8038b3619a2334af28d66deb5b6330485401c87a02261ae6f233cac84eb12ef` |

A sample of the same Kaggle dataset (see below), in its original order, used in last year's course.

## `creditcard-subset.parquet` (Lab 3, Lab 4)

| | |
|---|---|
| Rows | 60,492 card transactions: all 492 frauds and 60,000 legitimate transactions |
| Fraud rate | 0.81% |
| Columns | `V1` … `V28`, `Amount`, `Class` (1 = fraud). No `Time` column in this version |
| Size | 17 MB |
| SHA-256 | `ea9edc7a248ff7d64bc1006156b9b32a43eb773c44204358b5270b43a84c2884` |

The same subset as in Kristof Slechten's `03-autoencoders` notebook
([github.com/kristofsl/pxl-demo](https://github.com/kristofsl/pxl-demo)): the OpenML dataset
`creditcard` (id 1597, version 1), all fraud rows plus 60,000 legitimate rows sampled with
`random_state=42`, shuffled with the same seed.

**Source.** *Credit Card Fraud Detection*, collected and analysed by Worldline and the Machine
Learning Group of the Université Libre de Bruxelles (ULB): transactions by European cardholders
in September 2013. `V1`–`V28` are anonymised principal components; `Amount` is the transaction
amount. Published on [Kaggle](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud) and
[OpenML](https://www.openml.org/d/1597).

**Licence.** The database is made available under the
[Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/); its contents
under the [Database Contents License (DbCL) 1.0](https://opendatacommons.org/licenses/dbcl/1-0/).
This subset is a derived database and is shared under the same ODbL 1.0 terms.

**Please cite.** Andrea Dal Pozzolo, Olivier Caelen, Reid A. Johnson and Gianluca Bontempi.
*Calibrating Probability with Undersampling for Unbalanced Classification.* Symposium on
Computational Intelligence and Data Mining (CIDM), IEEE, 2015.
