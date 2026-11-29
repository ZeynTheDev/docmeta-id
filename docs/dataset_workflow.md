# Dataset Build Workflow

This workflow keeps the GitHub code repository separate from the Hugging Face
dataset repository. The GitHub repository is the source of truth for scripts,
schema, taxonomy, and guidelines. The Hugging Face repository stores image
files and annotation JSON files, plus synchronized copies of the user-facing
dataset documentation and builder utility.

## 1. Install dependencies

From the GitHub code repository:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The dataset workflow uses `PyYAML`, `jsonschema`, and Python's standard
library. `pytest` is used for tests.

## 2. Clone the dataset repository locally

From a directory beside the code repository:

```bash
git clone https://huggingface.co/datasets/ZeynTheDev/docmeta-id ../docmeta-id-dataset
```

Use your authenticated Hugging Face Git access for the private dataset. Do not
commit private access tokens or credentials to either repository.

## 3. Migrate existing annotation JSON

First fix any invalid JSON syntax manually (for example, a trailing comma),
then run a dry run:

```bash
python scripts/normalize_annotations.py \
  --annotations-dir ../docmeta-id-dataset/annotations
```

Inspect the proposed changes. The migration:

- copies the old `subject_source_field` value into
  `subject_source_field_raw` when the raw field is not present;
- converts `subject_source_field` to the canonical category;
- updates `schema_version` to `1.1`;
- removes the retired `template_group_id` field.

Apply only after reviewing the dry-run report:

```bash
python scripts/normalize_annotations.py \
  --annotations-dir ../docmeta-id-dataset/annotations \
  --write
```

The migration does not repair incorrect image paths, duplicate IDs, missing
images, or questionable labels. Review those separately. A value copied into
`subject_source_field_raw` is the exact value retained by the old annotation;
it cannot recover source spelling/capitalization that was already lost before
migration.

## 4. Validate without writing

```bash
python scripts/build_dataset.py \
  --dataset-root ../docmeta-id-dataset \
  --phase pilot \
  --check
```

Check mode reads all annotation JSON recursively, validates each record
against the JSON Schema, checks family/type compatibility, detects duplicate
IDs, checks image paths and number-detail alignment, and reports quota
progress. It does not modify the dataset.

By default, only `human_verified` and `adjudicated` records are eligible for
the manifest. Pending records are reported as skipped. Use `--include-pending`
only for a deliberate non-training inspection.

## 5. Build the JSONL manifest

After validation passes:

```bash
python scripts/build_dataset.py \
  --dataset-root ../docmeta-id-dataset \
  --phase pilot \
  --build
```

The script atomically writes `data/metadata.jsonl`. If parsing or validation
fails, an existing manifest is left untouched. The script can build an
incomplete pilot manifest while showing the remaining quota; use
`--require-complete` when a complete quota is a hard release requirement.

For the final target:

```bash
python scripts/build_dataset.py \
  --dataset-root ../docmeta-id-dataset \
  --phase final \
  --check
```

## 6. Run tests

From the GitHub code repository:

```bash
pytest -q
```

## 7. Keep Hugging Face documentation synchronized

After changing the canonical files in GitHub, synchronize these files into the
Hugging Face dataset repository:

- `configs/dataset.yaml`
- `docs/annotation_guidelines.md`
- `docs/document_taxonomy.md`
- `docs/schema.json` (copy from GitHub's `schemas/document_record.schema.json`)
- `scripts/build_dataset.py`
- `scripts/normalize_annotations.py`
- `README.md` (dataset card)

Do not edit the GitHub and Hugging Face copies independently. The GitHub
versions are canonical. The dataset image and annotation files remain in the
Hugging Face repository.

A compatibility shortcut is also retained:

```bash
python scripts/validate_manifest.py --dataset-root ../docmeta-id-dataset --phase pilot
```

It is validation-only and is equivalent to `build_dataset.py --check`.
