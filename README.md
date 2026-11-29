# DocMeta-ID

Research code and documentation for OCR-free metadata extraction from images
of Indonesian official documents.

## Research objective

This project investigates how visual encoder architecture affects document
metadata extraction in a Donut-inspired encoder-decoder setup. The planned
comparison uses a shared decoder and a consistent target format across:

| Experiment | Visual encoder | Decoder |
|---|---|---|
| Donut-Swin | Swin Transformer | BART |
| Donut-ResNet50 | ResNet50 | BART |
| Donut-SigLIP | SigLIP vision encoder | BART |

## Model target fields

The current extraction target consists of only:

- `document_numbers`: one or more official document numbers, represented as an
  array and kept in visual reading order;
- `document_subject`: the subject transcribed from the source image.

Dataset classification, source labels, issuer information, image metadata,
and annotation status are retained for quality control and analysis; they are
not part of the current model target. See `docs/model_target_spec.md`.

## Dataset

The associated dataset is hosted at
[ZeynTheDev/docmeta-id](https://huggingface.co/datasets/ZeynTheDev/docmeta-id).
The GitHub repository is the canonical source for code, schema, taxonomy,
annotation guidelines, and dataset configuration. The Hugging Face repository
stores the document images and annotations, together with synchronized copies
of the dataset-facing documentation and build utilities.

The current collection plan is a 200-document pilot and a 500-document final
dataset. Exact pilot and final quotas are defined in `configs/dataset.yaml`.

## Repository structure

- `configs/`: dataset quotas and experiment configurations
- `docs/`: annotation, taxonomy, collection, model-target, and workflow documents
- `schemas/`: JSON Schema for one document record
- `scripts/`: dataset migration, validation, and build utilities
- `src/`: Python package implementation
- `tests/`: automated schema and dataset-builder tests
- `notebooks/`: exploratory notebooks

## Dataset preparation

See `docs/dataset_workflow.md` for the complete workflow. In brief, clone the
Hugging Face dataset locally, run the annotation migration in dry-run mode,
review and repair any source-data problems, then validate before building the
JSONL manifest.

```bash
# Validate only; does not modify the dataset
python scripts/build_dataset.py \
  --dataset-root ../docmeta-id-dataset \
  --phase pilot \
  --check

# Build only after validation passes
python scripts/build_dataset.py \
  --dataset-root ../docmeta-id-dataset \
  --phase pilot \
  --build
```

The default build includes only `human_verified` and `adjudicated` records.
Pending annotations remain in the source annotation files but are excluded
from the training manifest unless explicitly requested.

## Installation and tests

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -q
```

Python 3.10 or newer is required.

## Reproducibility

Every experiment should record:

- Dataset repository revision/commit
- Code commit
- Model checkpoint and pretrained encoder revision
- Random seed
- Image preprocessing configuration
- Target serialization format
- Training configuration and evaluation metrics

## License

The source code is distributed under the MIT License. Dataset images and
annotations are subject to the applicable source-document permissions and
terms; the code license does not grant rights to redistribute those materials.
