# Example Data — Wafer Yield Dataset

Synthetic GaAs HEMT wafer-test data used by the example dashboard and
referenced by the prompt in `../prompt.txt`.

## What is here

| Path | What it is |
|------|-----------|
| `wafer_data.csv` | The sample dataset — what the dashboard reads from |
| `generator.py` | Generates `wafer_data.csv` from synthetic distributions |
| `requirements.txt` | Dependencies for `generator.py` and the tests |
| `tests/` | pytest suite for `generator.py` (shape, ranges, schema) |
| `logos/` | Logo assets used in the talk slides |

## Regenerating the dataset

```
pip install -r requirements.txt
python generator.py
```

This rewrites `wafer_data.csv` in place. The output is deterministic —
running it again produces the same file.

## Running the tests

```
pytest tests/
```
